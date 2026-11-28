"""Kurulum kontrolü: Telegram token'ını ve Deezer API erişimini sınar.

Kullanım: python check_setup.py
"""

from __future__ import annotations

import asyncio
import os

import httpx
from dotenv import load_dotenv

load_dotenv()


async def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    if not token:
        print("✗ TELEGRAM_BOT_TOKEN .env dosyasında tanımlı değil.")
        return

    async with httpx.AsyncClient(timeout=10.0) as client:
        telegram = await client.get(
            f"https://api.telegram.org/bot{token}/getMe"
        )
        if telegram.status_code == 200 and telegram.json().get("ok"):
            bot = telegram.json()["result"]
            print(f"✓ Telegram token geçerli: @{bot.get('username')}")
        else:
            print(f"✗ Telegram token geçersiz: {telegram.status_code} {telegram.text[:200]}")
            return

        deezer = await client.get(
            "https://api.deezer.com/search",
            params={"q": "queen", "limit": 1},
        )
        if deezer.status_code == 200 and deezer.json().get("data"):
            track = deezer.json()["data"][0]
            print(f"✓ Deezer API erişilebilir: {track['title']} - {track['artist']['name']}")
        else:
            print(f"✗ Deezer API erişilemedi: {deezer.status_code} {deezer.text[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
