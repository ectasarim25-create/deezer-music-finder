# Deezer Music Finder — Telegram Botu

Deezer API'sinde şarkı arayıp Telegram grubuna/kanalına sonuç gönderen basit bir bot.

- Komut: `/sarki <şarkı adı>` → en fazla 5 sonuç, sanatçı, albüm, süre ve Deezer bağlantısı.
- `▶️ Önizleme (oynat)` tuşuna basınca bot 30 sn'lik parçayı **Telegram içinde oynatılabilir ses mesajı** olarak gönderir (tarayıcıda açmaz).
- Gruba/kanala yazılan komutlar botun yanıtını aynı sohbete gönderir.
- API anahtarı gerekmez (Deezer'ın herkese açık arama uç noktası kullanılır).

## Mevcut kurulum (ücretsiz bulut)

- Bot: **@DeezerMusicFinderBot**
- Hedef grup: **t.me/footbolbasketboolanalizpro** (bot üye; `/setprivacy` → DISABLED)
- GitHub repo: `ectasarim25-create/deezer-music-finder` — https://github.com/ectasarim25-create/deezer-music-finder
- Bot token'ı GitHub Actions secret olarak saklanıyor (`TELEGRAM_BOT_TOKEN`); koda/commit'e yazılmaz. Yerel `.env` sadece test içindir.
- `.github/workflows/bot.yml`: her 6 saatte bir (`0 */6 * * *`, UTC) botu yeniden başlatır; her çalıştırma ~5 sa 58 dk sürer. Geçişte ~2 dk boşluk olabilir.
- Ücretsiz kotayı korumak için GitHub Actions gerekiyor: repo 60 gün boyunca hiç aktivite olmazsa zamanlı iş akışları otomatik durur; ara sıra bir commit veya workflow dispatch yeterli.
- Yerel Windows görevi (`DeezerMusicFinderBot`) devre dışı bırakıldı — aynı token ile iki bot aynı anda çalışmasın.
- Botu durdurmak için GitHub → repo → Actions → workflow → **Disable workflow**. Manuel başlatmak için **Run workflow**.
- Eski mesajlardaki `▶️ Önizleme` (bağlantı) tuşları tarayıcıda açılır; yeni aramalardaki `▶️ Önizleme (oynat)` tuşlarını kullan.

---

## 1. Botu oluştur (BotFather)

1. Telegram'da [@BotFather](https://t.me/BotFather) ile sohbete gir.
2. `/newbot` yaz ve yönergeleri izle: önce görünen ad, sonra `...bot` ile biten kullanıcı adı.
3. BotFather sana bir **token** verir: `123456789:AA...` — bunu kimseyle paylaşma.
4. (Önerilen) `/setprivacy` → botunu seç → `Disabled` yaz. Bu, botun grup/kanal mesajlarını görebilmesini sağlar.

## 2. Kanalı hazırla

1. Telegram'da yeni bir kanal oluştur (veya mevcut kanalını kullan).
2. Kanal ayarları → **Yöneticiler** → **Yönetici ekle** → botunu seç.
3. Botun en azından **Mesaj gönder** yetkisi olsun (komutları okuyabilmesi için önerilen: tüm yetkiler).

> Kanalı komutla kullanacaksan botun kanala yönetici olması **zorunludur**; aksi halde kanal mesajlarını göremez.

## 3. Koddan yapılandır

Bu klasöre bir `.env` dosyası oluştur (`.env.example` dosyasını kopyalayıp doldurabilirsin):

```env
TELEGRAM_BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
CHANNEL_ID=@kanal_adin
```

`CHANNEL_ID` iki biçimde olabilir:

- Kanalın herkese açık kullanıcı adı: `@kanal_adin`
- Sayısal kanal ID'si: `-1001234567890`

Sayısal ID'yi öğrenmek için kanaldan bir mesajı [@userinfobot](https://t.me/userinfobot)'a **forward** et; `chat id` değerini gösterir. `CHANNEL_ID` boş bırakılırsa bot yalnızca komutu yazdığın sohbette yanıt verir.

## 4. Kurulum ve çalıştırma

PowerShell'de bu klasörde:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python check_setup.py
python bot.py
```

`check_setup.py` hem Telegram token'ını hem Deezer erişimini sınar. İkisi de `✓` ise kurulum doğru demektir.

Botu durdurmak için `Ctrl+C`.

## 5. Kullanım

- Botun özel sohbetine git: `/start` yardımı gösterir.
- `/sarki bohemian rhapsody` yaz → sonuçlar gelir.
- Kanalda yönetici olarak aynı komutu yaz → bot kanala yanıt verir.

Örnek çıktı:

```text
🎧 "bohemian rhapsody" için Deezer sonuçları:

1. 🎵 Bohemian Rhapsody
   👤 Queen  •  💿 A Night at the Opera  •  ⏱ 5:55
[Deezer'da aç] [▶️ Önizleme]
...
```

## 6. Sürekli çalıştırma (opsiyonel)

Bu betik senin bilgisayarında çalışır; kapatınca bot durur. 7/24 çalışması için bir VPS, Windows Görev Zamanlayıcı veya benzeri bir servis kullanabilirsin. `.env` dosyasını ve token'ı kimseyle paylaşma; `.env`'yi git'e ekleme.

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `TELEGRAM_BOT_TOKEN tanımlı değil` | `.env` dosyası bu klasörde mi? Adı tam olarak `.env` mi? |
| Token geçersiz | BotFather'dan yeni token alıp `.env`'i güncelle. |
| Kanalda komuta yanıt yok | Botu kanala yönetici yap; `/setprivacy` → `Disabled`; botu yeniden başlat. |
| Deezer'a ulaşılamadı | İnternet/VPN ayarını kontrol et; birazdan tekrar dene. |
