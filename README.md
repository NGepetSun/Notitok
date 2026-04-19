# 🔴 TikTok Live → Discord Notification Bot

Bot Python yang memantau status live TikTok dan mengirim notifikasi ke channel Discord secara otomatis.

---

## 📋 Fitur

- ✅ Deteksi live TikTok secara otomatis (polling setiap 60 detik)
- ✅ Kirim embed notifikasi ke channel Discord
- ✅ Ping role tertentu saat streamer live
- ✅ Notifikasi saat live selesai
- ✅ Pantau banyak akun TikTok sekaligus
- ✅ Command `!ceklive` dan `!listtiktok`

---

## 🚀 Cara Deploy ke Railway

### Langkah 1 — Buat Discord Bot
1. Buka https://discord.com/developers/applications
2. Klik **New Application** → beri nama
3. Masuk ke tab **Bot** → klik **Add Bot**
4. Klik **Reset Token** → copy token-nya
5. Di bagian **Privileged Gateway Intents**, aktifkan **Message Content Intent**
6. Masuk ke tab **OAuth2 → URL Generator**:
   - Centang `bot`
   - Di Bot Permissions centang: `Send Messages`, `Embed Links`, `View Channels`
7. Copy URL yang muncul → buka di browser → tambahkan bot ke server Discord kamu

### Langkah 2 — Dapatkan Channel ID Discord
1. Di Discord, buka **Settings → Advanced → aktifkan Developer Mode**
2. Klik kanan channel yang ingin dipakai → **Copy ID**

### Langkah 3 — Deploy ke Railway
1. Push folder ini ke GitHub repository baru
2. Buka https://railway.app → Login dengan GitHub
3. Klik **New Project → Deploy from GitHub repo** → pilih repo kamu
4. Setelah deploy, masuk ke tab **Variables** dan isi:

| Variable | Nilai |
|---|---|
| `DISCORD_TOKEN` | Token bot Discord kamu |
| `DISCORD_CHANNEL_ID` | ID channel Discord |
| `TIKTOK_USERNAMES` | username1,username2 |
| `CHECK_INTERVAL_SECONDS` | 60 |
| `ROLE_TO_PING` | @everyone *(opsional)* |

5. Railway akan otomatis restart bot setelah variabel disimpan ✅

---

## 💬 Commands Bot

| Command | Keterangan |
|---|---|
| `!ceklive` | Cek status live semua akun sekarang *(butuh permission Manage Server)* |
| `!listtiktok` | Lihat daftar akun TikTok yang dipantau |

---

## ⚠️ Catatan Penting

- Bot menggunakan web scraping halaman publik TikTok (tanpa API key)
- Jika TikTok mengubah struktur HTML, deteksi live mungkin perlu diupdate
- Jangan set interval terlalu kecil (< 30 detik) agar tidak kena rate limit
- Railway plan **Hobby ($5/bulan)** sudah cukup untuk menjalankan bot ini 24/7
