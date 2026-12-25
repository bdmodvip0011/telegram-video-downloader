import os
import asyncio
import logging
import tempfile
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
import yt_dlp

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "48"))
DOWNLOAD_DIR = Path(tempfile.gettempdir()) / "tg_downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

WELCOME = (
    "🎬 <b>ভিডিও ডাউনলোডার বটে স্বাগতম!</b>\\n\\n"
    "YouTube, TikTok, Facebook, Instagramসহ yt-dlp সমর্থিত সাইটের "
    "ভিডিও লিংক পাঠান।\\n\\n"
    "⚠️ শুধু নিজের বা ডাউনলোডের অনুমতি থাকা ভিডিও ব্যবহার করুন। "
    "প্রাইভেট/লগইন-সুরক্ষিত ভিডিও ও সাইটের বিধিনিষেধ এড়ানো হবে না।"
)

def quality_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📱 সাধারণ (360p)", callback_data="q:360"),
         InlineKeyboardButton("📺 ভালো (720p)", callback_data="q:720")],
        [InlineKeyboardButton("🌟 সর্বোচ্চ উপলভ্য", callback_data="q:best")],
        [InlineKeyboardButton("🎵 শুধু অডিও (MP3)", callback_data="q:audio")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("url", None)
    await update.message.reply_text(WELCOME, parse_mode="HTML")
    await update.message.reply_text("ভিডিও লিংক পাঠানোর পর কোয়ালিটি বেছে নিন।")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ব্যবহার: /start → ভিডিও লিংক পাঠান → কোয়ালিটি বাছুন।\\n"
        "/help — সাহায্য\\n/stats — (অ্যাডমিন) বটের ব্যবহার পরিসংখ্যান"
    )

async def receive_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = (update.message.text or "").strip()
    if not url.startswith(("https://", "http://")) or " " in url:
        await update.message.reply_text("দয়া করে সঠিক ভিডিও লিংক পাঠান (https://...)।")
        return
    context.user_data["url"] = url
    await update.message.reply_text("কোন কোয়ালিটিতে ডাউনলোড করবেন?", reply_markup=quality_keyboard())

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in ADMIN_IDS:
        await update.message.reply_text("⛔ এই কমান্ড শুধু অ্যাডমিনের জন্য।")
        return
    users = context.application.bot_data.get("users", set())
    count = context.application.bot_data.get("downloads", 0)
    await update.message.reply_text(f"👥 ব্যবহারকারী: {len(users)}\\n📥 সফল ডাউনলোড: {count}")

async def download_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    url = context.user_data.get("url")
    if not url:
        await query.edit_message_text("লিংক হারিয়ে গেছে। আবার /start দিয়ে শুরু করুন।")
        return

    choice = query.data.split(":", 1)[1]
    if choice == "audio":
        fmt = "bestaudio/best"
        postprocessors = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
        ext = "mp3"
    elif choice == "best":
        fmt = "bestvideo*+bestaudio/best"
        postprocessors = []
        ext = "mp4"
    else:
        h = int(choice)
        fmt = f"best[height<={h}][ext=mp4]/best[height<={h}]/best"
        postprocessors = []
        ext = "mp4"

    status = await query.edit_message_text("⏳ ভিডিও খোঁজা হচ্ছে…")
    context.application.bot_data.setdefault("users", set()).add(query.from_user.id)

    loop = asyncio.get_running_loop()
    try:
        with tempfile.TemporaryDirectory(dir=DOWNLOAD_DIR) as td:
            opts = {
                "format": fmt,
                "outtmpl": os.path.join(td, "%(title).80s.%(ext)s"),
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "restrictfilenames": True,
                "merge_output_format": "mp4",
                "postprocessors": postprocessors,
                "socket_timeout": 25,
                "retries": 2,
            }
            def work():
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    return ydl.prepare_filename(info)
            filepath = await loop.run_in_executor(None, work)
            # yt-dlp may merge/change extension or create MP3 after postprocessing
            candidates = list(Path(td).glob("*"))
            if not candidates:
                raise RuntimeError("ডাউনলোড করা ফাইল পাওয়া যায়নি।")
            file_path = max(candidates, key=lambda p: p.stat().st_size)
            size_mb = file_path.stat().st_size / (1024 * 1024)
            if size_mb > MAX_UPLOAD_MB:
                await status.edit_text(
                    f"ফাইলটি {size_mb:.1f} MB—এই বটের আপলোড সীমা {MAX_UPLOAD_MB} MB। "
                    "কম কোয়ালিটি বেছে আবার চেষ্টা করুন।"
                )
                return
            caption = "✅ ডাউনলোড সম্পন্ন।\\nসাইটের নিয়ম ও কপিরাইট মেনে ব্যবহার করুন।"
            with file_path.open("rb") as f:
                if ext == "mp3" or file_path.suffix.lower() in (".mp3", ".m4a", ".opus"):
                    await context.bot.send_audio(chat_id=query.message.chat_id, audio=f, caption=caption)
                else:
                    await context.bot.send_video(
                        chat_id=query.message.chat_id, video=f, caption=caption,
                        supports_streaming=True, read_timeout=120, write_timeout=120
                    )
            context.application.bot_data["downloads"] = context.application.bot_data.get("downloads", 0) + 1
            await status.delete()
    except Exception as e:
        log.exception("Download failed")
        msg = str(e)
        if len(msg) > 350:
            msg = msg[:350] + "…"
        await status.edit_text(
            "❌ ডাউনলোড করা যায়নি। লিংকটি পাবলিক/সমর্থিত কি না দেখুন, "
            "অথবা কম কোয়ালিটি বেছে নিন।\\n\\nকারণ: " + msg
        )

async def post_init(app: Application):
    app.bot_data["users"] = set()
    app.bot_data["downloads"] = 0

def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN পরিবেশ ভেরিয়েবলে সেট করুন।")
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(download_callback, pattern=r"^q:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_url))
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
