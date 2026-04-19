import os
import asyncio
import aiohttp
import json
import logging
from datetime import datetime

import discord
from discord.ext import commands, tasks

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# ── Config dari Environment Variables ────────────────────────────────────────
DISCORD_TOKEN       = os.environ["DISCORD_TOKEN"]
DISCORD_CHANNEL_ID  = int(os.environ["DISCORD_CHANNEL_ID"])
TIKTOK_USERNAMES    = [u.strip() for u in os.environ.get("TIKTOK_USERNAMES", "").split(",") if u.strip()]
CHECK_INTERVAL      = int(os.environ.get("CHECK_INTERVAL_SECONDS", "60"))
ROLE_TO_PING        = os.environ.get("ROLE_TO_PING", "")   # opsional, misal "@everyone" atau "<@&ROLE_ID>"

# ── State: simpan siapa yang sedang live ─────────────────────────────────────
live_status: dict[str, bool] = {u: False for u in TIKTOK_USERNAMES}

# ── Discord Bot ───────────────────────────────────────────────────────────────
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


# ── Helper: cek live status TikTok ───────────────────────────────────────────
async def check_tiktok_live(session: aiohttp.ClientSession, username: str) -> dict | None:
    """
    Mengecek apakah user TikTok sedang live.
    Mengembalikan dict info jika live, None jika tidak live atau error.
    """
    url = f"https://www.tiktok.com/@{username}/live"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.tiktok.com/",
    }
    try:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            if resp.status != 200:
                log.warning(f"[{username}] HTTP {resp.status}")
                return None
            html = await resp.text()

            # Cari SIGI_STATE JSON di halaman
            marker = '"LiveRoom"'
            if marker not in html:
                return None  # tidak ada live room = tidak live

            # Cari status live
            is_live = '"liveRoomUserInfo"' in html and '"status":2' in html

            if not is_live:
                return None

            # Ambil info dasar dari halaman
            info = {"username": username, "url": f"https://www.tiktok.com/@{username}/live"}

            # Coba ambil title stream
            try:
                start = html.index('"title":"') + len('"title":"')
                end   = html.index('"', start)
                info["title"] = html[start:end]
            except ValueError:
                info["title"] = f"{username} sedang Live!"

            # Coba ambil jumlah viewer
            try:
                start = html.index('"liveRoomStats"') 
                chunk = html[start:start+300]
                vstart = chunk.index('"userCount":') + len('"userCount":')
                vend   = chunk.index(',', vstart)
                info["viewers"] = int(chunk[vstart:vend])
            except (ValueError, Exception):
                info["viewers"] = None

            return info

    except asyncio.TimeoutError:
        log.warning(f"[{username}] Timeout saat mengecek")
        return None
    except Exception as e:
        log.error(f"[{username}] Error: {e}")
        return None


# ── Helper: buat embed notifikasi ────────────────────────────────────────────
def build_embed(info: dict) -> discord.Embed:
    username = info["username"]
    title    = info.get("title", f"{username} sedang Live!")
    viewers  = info.get("viewers")
    url      = info["url"]

    embed = discord.Embed(
        title=f"🔴 {username} Sedang LIVE di TikTok!",
        description=f"**{title}**",
        url=url,
        color=0xFF0050,   # warna merah TikTok
        timestamp=datetime.utcnow(),
    )
    embed.set_author(
        name="TikTok Live Notification",
        icon_url="https://sf16-website-login.neutral.ttwstatic.com/obj/tiktok_web_login_static/tiktok/webapp/main/webapp-desktop/8152caf0c8e8bc67ae0d.png",
    )
    embed.add_field(name="👤 Streamer", value=f"[@{username}]({url})", inline=True)

    if viewers is not None:
        embed.add_field(name="👀 Viewers", value=f"{viewers:,}", inline=True)

    embed.add_field(name="🔗 Tonton Sekarang", value=f"[Klik di sini]({url})", inline=False)
    embed.set_footer(text="TikTok Live Bot • Dibuat dengan ❤️")
    embed.set_thumbnail(url="https://sf16-website-login.neutral.ttwstatic.com/obj/tiktok_web_login_static/tiktok/webapp/main/webapp-desktop/8152caf0c8e8bc67ae0d.png")

    return embed


# ── Task: polling loop ────────────────────────────────────────────────────────
@tasks.loop(seconds=CHECK_INTERVAL)
async def check_live_loop():
    channel = bot.get_channel(DISCORD_CHANNEL_ID)
    if channel is None:
        log.error(f"Channel {DISCORD_CHANNEL_ID} tidak ditemukan!")
        return

    async with aiohttp.ClientSession() as session:
        for username in TIKTOK_USERNAMES:
            info = await check_tiktok_live(session, username)
            was_live = live_status.get(username, False)
            is_live  = info is not None

            if is_live and not was_live:
                # Baru mulai live → kirim notifikasi
                log.info(f"[{username}] LIVE DETECTED! Mengirim notifikasi...")
                live_status[username] = True
                embed = build_embed(info)
                mention = f"{ROLE_TO_PING} " if ROLE_TO_PING else ""
                await channel.send(content=f"{mention}🔴 **{username}** sedang LIVE!", embed=embed)

            elif not is_live and was_live:
                # Live selesai
                log.info(f"[{username}] Live selesai.")
                live_status[username] = False
                await channel.send(
                    content=f"⚫ **{username}** sudah selesai live. Terima kasih yang sudah nonton!"
                )
            else:
                status_str = "LIVE" if is_live else "offline"
                log.info(f"[{username}] Status: {status_str} (tidak ada perubahan)")

            # Jeda antar user agar tidak kena rate limit
            await asyncio.sleep(3)


@check_live_loop.before_loop
async def before_check():
    await bot.wait_until_ready()
    log.info("Bot siap! Memulai polling TikTok Live...")
    log.info(f"Memantau: {TIKTOK_USERNAMES}")
    log.info(f"Interval: {CHECK_INTERVAL} detik")


# ── Events ────────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    log.info(f"Login sebagai {bot.user} (ID: {bot.user.id})")
    check_live_loop.start()


# ── Commands (opsional) ───────────────────────────────────────────────────────
@bot.command(name="ceklive")
@commands.has_permissions(manage_guild=True)
async def cek_live(ctx):
    """Cek status live semua TikTok yang dipantau sekarang."""
    await ctx.send("🔍 Mengecek status live, tunggu sebentar...")
    async with aiohttp.ClientSession() as session:
        lines = []
        for username in TIKTOK_USERNAMES:
            info = await check_tiktok_live(session, username)
            if info:
                lines.append(f"🔴 **{username}** — LIVE sekarang!")
            else:
                lines.append(f"⚫ **{username}** — Tidak live")
            await asyncio.sleep(2)
        await ctx.send("\n".join(lines) if lines else "Tidak ada akun yang dipantau.")


@bot.command(name="listtiktok")
async def list_tiktok(ctx):
    """Tampilkan daftar TikTok yang dipantau."""
    if not TIKTOK_USERNAMES:
        await ctx.send("❌ Belum ada akun TikTok yang dipantau.")
        return
    lines = [f"• @{u}" for u in TIKTOK_USERNAMES]
    await ctx.send("📋 **Akun TikTok yang dipantau:**\n" + "\n".join(lines))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not TIKTOK_USERNAMES:
        log.error("TIKTOK_USERNAMES kosong! Set environment variable terlebih dahulu.")
        exit(1)
    bot.run(DISCORD_TOKEN)
