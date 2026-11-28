"""Telegram için Deezer müzik arama botu.

Komutlar:
    /start          Kısa yardım mesajı
    /sarki <ad>     Deezer'da şarkı arar ve sonuçları gönderir

Kanalda kullanım: botu kanala yönetici olarak ekleyin. Kanalda yönetici
olarak yazılan `/sarki <ad>` mesajları da aynı şekilde işlenir.
"""

from __future__ import annotations

import logging
import os
from io import BytesIO

import httpx
import keep_alive
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
DEEZER_SEARCH_URL = "https://api.deezer.com/search"
DEEZER_TRACK_URL = "https://api.deezer.com/track/"
MAX_RESULTS = 5

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot.log")

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("deezer-bot")


async def deezer_search(query: str, limit: int = MAX_RESULTS) -> list[dict]:
    """Deezer API'sinde şarkı arar ve parça listesi döndürür."""
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10.0),
        headers={"User-Agent": "DeezerMusicFinderBot/1.0"},
    ) as client:
        response = await client.get(
            DEEZER_SEARCH_URL,
            params={"q": query, "limit": limit},
        )
        response.raise_for_status()
        payload = response.json()

    if isinstance(payload, dict) and "error" in payload:
        raise RuntimeError(str(payload["error"]))
    return payload.get("data", [])


def format_duration(seconds: int | None) -> str:
    """Saniyeyi m:ss biçimine çevirir."""
    if not seconds:
        return "?"
    return f"{seconds // 60}:{seconds % 60:02d}"


def build_result(query: str, tracks: list[dict]) -> tuple[str, InlineKeyboardMarkup | None]:
    """Arama sonuçlarını Telegram mesajına ve tuşlarına dönüştürür."""
    if not tracks:
        return f'🔍 "{query}" için Deezer\'da sonuç bulunamadı.', None

    lines = [f'🎧 "{query}" için Deezer sonuçları:\n']
    keyboard_rows: list[list[InlineKeyboardButton]] = []

    for index, track in enumerate(tracks, start=1):
        artist = (track.get("artist") or {}).get("name", "?")
        album = (track.get("album") or {}).get("title", "?")
        title = track.get("title", "?")
        link = track.get("link", "")
        preview = track.get("preview", "")
        duration = format_duration(track.get("duration"))

        lines.append(f"{index}. 🎵 {title}")
        lines.append(f"   👤 {artist}  •  💿 {album}  •  ⏱ {duration}")

        track_id = track.get("id")
        row: list[InlineKeyboardButton] = []
        if link:
            row.append(InlineKeyboardButton("Deezer'da aç", url=link))
        if preview and track_id:
            row.append(
                InlineKeyboardButton(
                    "▶️ Önizleme (oynat)",
                    callback_data=f"prev:{track_id}",
                )
            )
        if row:
            keyboard_rows.append(row)

    markup = InlineKeyboardMarkup(keyboard_rows) if keyboard_rows else None
    return "\n".join(lines), markup


async def target_reply(update: Update, text: str, reply_markup=None) -> None:
    """Özel sohbet veya kanal gönderisine yanıt verir."""
    message = update.message or update.channel_post or update.effective_message
    if message is None:
        log.warning("Yanıtlanacak mesaj bulunamadı.")
        return
    try:
        await message.reply_text(
            text,
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest:
        # Eski/bağlantı dışı mesajlara yanıt verilemiyorsa sohbete normal mesaj gönder.
        chat = update.effective_chat
        if chat is not None:
            await chat.send_message(
                text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )


async def perform_search(update: Update, query: str) -> None:
    log.info("Deezer araması: %s", query)
    try:
        tracks = await deezer_search(query)
    except Exception as exc:
        log.exception("Deezer araması başarısız: %s", exc)
        await target_reply(update, "⚠️ Deezer'a ulaşılamadı. Lütfen birazdan tekrar deneyin.")
        return

    text, markup = build_result(query, tracks)
    await target_reply(update, text, markup)


async def preview_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Önizleme tuşuna basılınca MP3'ü Telegram'da oynatılabilir ses olarak gönderir."""
    query = update.callback_query
    await query.answer()

    try:
        track_id = query.data.split(":", 1)[1]
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15.0),
            headers={"User-Agent": "DeezerMusicFinderBot/1.0"},
        ) as client:
            response = await client.get(f"{DEEZER_TRACK_URL}{track_id}")
            response.raise_for_status()
            track = response.json()

            preview_url = track.get("preview")
            if not preview_url:
                await query.message.reply_text("Bu parçanın önizlemesi yok.")
                return

            audio_response = await client.get(preview_url)
            audio_response.raise_for_status()

        title = track.get("title", "Bilinmeyen şarkı")
        artist = (track.get("artist") or {}).get("name", "Bilinmeyen sanatçı")
        await query.message.reply_audio(
            audio=BytesIO(audio_response.content),
            filename="deezer_onizleme.mp3",
            title=title[:64],
            performer=artist[:64],
        )
    except Exception as exc:
        log.exception("Önizleme gönderilemedi: %s", exc)
        await query.message.reply_text("⚠️ Önizleme yüklenemedi. Lütfen tekrar deneyin.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await target_reply(
        update,
        "Merhaba! 🎵\n\n"
        "Deezer'da şarkı aramak için:\n"
        "  /sarki <şarkı adı>\n\n"
        "Örnek: /sarki bohemian rhapsody\n\n"
        "Kanalda da kullanabilirsin: botu kanala yönetici yapıp "
        "kanalda aynı komutu yazman yeterli.",
    )


async def sarki(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = " ".join(context.args or []).strip()
    if not query:
        await target_reply(update, "Kullanım: /sarki <şarkı adı>\nÖrnek: /sarki bohemian rhapsody")
        return
    await perform_search(update, query)


async def channel_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kanala yazılan `/sarki ...` mesajlarını işler."""
    message = update.channel_post
    if not message or not message.text:
        return

    text = message.text.strip()
    if not text.lower().startswith("/sarki"):
        return

    parts = text.split(maxsplit=1)
    query = parts[1].strip() if len(parts) > 1 else ""
    if not query:
        await target_reply(update, "Kullanım: /sarki <şarkı adı>")
        return

    await perform_search(update, query)


def main() -> None:
    if not TOKEN:
        raise SystemExit("HATA: TELEGRAM_BOT_TOKEN tanımlı değil. .env dosyasını oluşturun.")

    application = Application.builder().token(TOKEN).build()

    # Kanal gönderilerini önce yakala; böylece kanal komutları iki kez işlenmez.
    application.add_handler(
        MessageHandler(filters.ChatType.CHANNEL & filters.TEXT, channel_post)
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("sarki", sarki))
    application.add_handler(CallbackQueryHandler(preview_callback, pattern="^prev:"))

    if os.getenv("PORT"):
        keep_alive.start()
        log.info("Ping sunucusu başlatıldı (port %s)", os.getenv("PORT"))

    if CHANNEL_ID:
        log.info("Hedef kanal: %s", CHANNEL_ID)
    log.info("Bot başlatıldı. Durdurmak için Ctrl+C.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
