import os
import re
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Telegram Bot Token (muhit o'zgaruvchisidan olinadi)
BOT_TOKEN = os.getenv('BOT_TOKEN')

# Twitter/X havolasini tekshirish
def is_twitter_url(text):
    """Twitter/X havolasini aniqlash"""
    twitter_patterns = [
        r'https?://(?:www\.)?twitter\.com/\S+',
        r'https?://(?:www\.)?x\.com/\S+',
        r'https?://t\.co/\S+'
    ]
    for pattern in twitter_patterns:
        if re.search(pattern, text):
            return True
    return False

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Botni ishga tushirganda ko'rsatiladigan xabar"""
    welcome_message = """
🎬 Twitter/X Video Yuklovchi Bot

Salom! Men Twitter yoki X'dan videolarni yuklab beraman.

📝 Qanday foydalanish:
1. Twitter/X'dagi video havolasini yuboring
2. Men video yuklab olaman
3. Sizga yuboraman!

💡 Masalan:
- https://twitter.com/user/status/123...
- https://x.com/user/status/123...

Xavotir olmang, juda oson! 😊
    """
    await update.message.reply_text(welcome_message)

# /help komandasi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yordam komandasi"""
    help_text = """
❓ Yordam

Faqat Twitter yoki X'dan video havolasini yuboring.

Qo'llab-quvvatlanadigan formatlar:
✅ https://twitter.com/...
✅ https://x.com/...
✅ https://t.co/...

Muammo bo'lsa, havola to'g'riligini tekshiring!
    """
    await update.message.reply_text(help_text)

# Video yuklab olish
async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Twitter/X videosini yuklab olish va yuborish"""
    user_message = update.message.text
    
    # Havola tekshiruvi
    if not is_twitter_url(user_message):
        await update.message.reply_text(
            "❌ Bu Twitter/X havolasi emas. Iltimos, to'g'ri havola yuboring.\n\n"
            "Masalan: https://twitter.com/user/status/123..."
        )
        return
    
    # Yuklanayotganini bildirish
    status_message = await update.message.reply_text("⏳ Video yuklanmoqda, iltimos kuting...")
    
    try:
        # yt-dlp sozlamalari
        ydl_opts = {
            'format': 'best',
            'outtmpl': '/tmp/%(id)s.%(ext)s',
            'quiet': True,
            'no_warnings': True,
        }
        
        # Video yuklab olish
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(user_message, download=True)
            video_file = ydl.prepare_filename(info)
            video_title = info.get('title', 'Twitter Video')
        
        # Fayl hajmini tekshirish (Telegram 50MB limit)
        file_size = os.path.getsize(video_file)
        if file_size > 50 * 1024 * 1024:
            await status_message.edit_text(
                "❌ Video juda katta (50MB dan oshiq).\n"
                "Telegram orqali yuborish mumkin emas. 😔"
            )
            os.remove(video_file)
            return
        
        # Videoni yuborish
        await status_message.edit_text("📤 Video yuborilmoqda...")
        
        with open(video_file, 'rb') as video:
            await update.message.reply_video(
                video=video,
                caption=f"✅ {video_title}",
                supports_streaming=True
            )
        
        # Status xabarni o'chirish
        await status_message.delete()
        
        # Faylni o'chirish
        os.remove(video_file)
        
        logger.info(f"Video muvaffaqiyatli yuborildi: {video_title}")
        
    except Exception as e:
        error_message = f"❌ Xatolik yuz berdi:\n{str(e)}\n\n"
        error_message += "Iltimos:\n"
        error_message += "• Havola to'g'riligini tekshiring\n"
        error_message += "• Video ochiq (private emas) ekanligini tekshiring\n"
        error_message += "• Qayta urinib ko'ring"
        
        await status_message.edit_text(error_message)
        logger.error(f"Xatolik: {str(e)}")

# Boshqa xabarlar
async def handle_other_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Havola bo'lmagan xabarlarga javob"""
    await update.message.reply_text(
        "🔗 Iltimos, Twitter yoki X'dan video havolasini yuboring.\n\n"
        "Yordam kerakmi? /help ni yuboring."
    )

# Asosiy funksiya
def main():
    """Botni ishga tushirish"""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN topilmadi! Muhit o'zgaruvchisini sozlang.")
        return
    
    # Application yaratish
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Handler'larni qo'shish
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & filters.Regex(r'https?://'), download_video))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_other_messages))
    
    # Botni ishga tushirish
    logger.info("Bot ishga tushdi!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
