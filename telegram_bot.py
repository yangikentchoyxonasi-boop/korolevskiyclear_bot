"""
Telegram Guruh Moderator Boti
==============================
Vazifalar:
  - Kirdi/chiqdi xabarlarini o'chiradi
  - Rus tilidagi xabarlarni o'chiradi (faqat o'zbek qoladi)
  - Reklama xabarlarini o'chiradi
  - 18+ rasm/video/stiker/GIF ni o'chiradi va foydalanuvchini warn qiladi
  - Faqat egasiga bo'ysunadi

O'rnatish:
  pip install pyTelegramBotAPI langdetect

Ishga tushirish:
  python telegram_bot.py
"""

import telebot
from telebot import types
import re
import os

# ===================== SOZLAMALAR =====================

BOT_TOKEN = "8993266534:AAG4MpixoDbma1iK91_W5W-QiUDyEoZIk9E"   # @BotFather dan olingan token
OWNER_ID   = 7821775466                             # Sizning Telegram ID ingiz (raqam)

# Reklama so'zlari (katta-kichik harfdan mustaqil)
SPAM_KEYWORDS = [
    "rabota", "работа", "заработок", "заработать",
    "доход", "бизнес", "вакансия", "подработка",
    "криптo", "crypto", "инвестиц", "invest",
    "казино", "casino", "ставк", "букмекер",
    "онлифанс", "onlyfans", "только для взрослых",
    "18+", "xxxх", "секс", "sex", "порно", "porno",
    "t.me/+", "t.me/joinchat",   # taklif havolalari
]

# Faqat bu content-typelar ruxsat etiladi (matnli xabarlar)
ALLOWED_CONTENT_TYPES = {"text"}

# ======================================================

bot = telebot.TeleBot(BOT_TOKEN)

# ---------- Yordamchi funksiyalar ----------

def is_owner(user_id: int) -> bool:
    return user_id == OWNER_ID

def is_russian(text: str) -> bool:
    """Kirill harflarining 40%+ bo'lsa — rus tili deb hisoblaymiz."""
    if not text:
        return False
    cyrillic_chars = sum(1 for c in text if '\u0400' <= c <= '\u04FF')
    # O'zbek kirill harflari ham bor, lekin rus so'zlari odatda ko'p kirill tutadi
    # Qo'shimcha tekshiruv: rus-spesifik harflar
    russian_specific = sum(1 for c in text if c in 'ыъёэЫЪЁЭ')
    if russian_specific >= 2:
        return True
    ratio = cyrillic_chars / max(len(text.strip()), 1)
    # Agar kirill ko'p VA o'zbek so'zlari yo'q bo'lsa
    uzbek_words = ['va', 'bu', 'men', 'sen', 'biz', 'siz', 'ham', 'kerak',
                   'bor', 'yo\'q', 'emas', 'lekin', 'chunki', 'qanday',
                   'nima', 'kim', 'qaysi', 'uchun', 'bilan', 'dan', 'ga',
                   'ni', 'da', 'ки', 'ва', 'бу', 'мен', 'сен', 'биз']
    text_lower = text.lower()
    has_uzbek = any(w in text_lower for w in uzbek_words)
    if ratio > 0.4 and not has_uzbek:
        return True
    return False

def has_spam(text: str) -> bool:
    if not text:
        return False
    text_lower = text.lower()
    return any(kw.lower() in text_lower for kw in SPAM_KEYWORDS)

def delete_msg(chat_id, message_id, reason=""):
    try:
        bot.delete_message(chat_id, message_id)
        if reason:
            print(f"[O'chirildi] chat={chat_id} msg={message_id} sabab={reason}")
    except Exception as e:
        print(f"[Xato] O'chirishda muammo: {e}")

def warn_user(chat_id, user, reason):
    try:
        name = f"@{user.username}" if user.username else user.first_name
        bot.send_message(
            chat_id,
            f"⚠️ {name}, xabaring o'chirildi.\nSabab: {reason}",
            parse_mode="HTML"
        )
    except Exception:
        pass

# ---------- Kirdi/chiqdi xabarlarini o'chirish ----------

@bot.message_handler(content_types=["new_chat_members", "left_chat_member"])
def handle_service_messages(message):
    delete_msg(message.chat.id, message.message_id, "xizmat xabari (kirdi/chiqdi)")

# ---------- Asosiy xabarlarni tekshirish ----------

@bot.message_handler(content_types=[
    "text", "photo", "video", "video_note",
    "sticker", "animation", "document", "audio", "voice"
])
def handle_message(message):
    chat_id = message.chat.id
    msg_id  = message.message_id
    user    = message.from_user

    # Bot egasi har doim ruxsat
    if is_owner(user.id):
        return

    # Faqat guruh/superguruhda ishlaydi
    if message.chat.type not in ("group", "supergroup"):
        return

    content_type = message.content_type

    # --- 18+ va media taqiq ---
    if content_type in ("photo", "video", "video_note",
                        "sticker", "animation", "audio",
                        "document", "voice"):
        delete_msg(chat_id, msg_id, "ruxsat etilmagan media")
        warn_user(chat_id, user,
                  "Guruhda rasm, video, stiker va boshqa media yuborish taqiqlanmagan.")
        return

    # --- Matn tekshiruvi ---
    if content_type == "text":
        text = message.text or ""

        # Spam/reklama
        if has_spam(text):
            delete_msg(chat_id, msg_id, "spam/reklama")
            warn_user(chat_id, user, "Reklama yoki spam xabar.")
            return

        # Rus tili
        if is_russian(text):
            delete_msg(chat_id, msg_id, "rus tili")
            warn_user(chat_id, user,
                      "Guruhda faqat o'zbek tilida yozish mumkin (lotin yoki kirill).")
            return

        # Havola/invite link
        if re.search(r"(https?://|t\.me/|@\w+\s)", text, re.IGNORECASE):
            # Faqat reklama ko'rinishidagi havolalar; oddiy mention emas
            if re.search(r"t\.me/[+\w]|https?://", text, re.IGNORECASE):
                delete_msg(chat_id, msg_id, "tashqi havola")
                warn_user(chat_id, user, "Tashqi havola va reklama taqiqlangan.")
                return

# ---------- Egaga maxsus buyruqlar ----------

@bot.message_handler(commands=["start", "help"])
def cmd_help(message):
    if not is_owner(message.from_user.id):
        return
    bot.reply_to(message,
        "✅ <b>Moderator Bot ishlamoqda</b>\n\n"
        "Buyruqlar (faqat egasi uchun):\n"
        "/status — botning holati\n"
        "/help   — ushbu yordam\n\n"
        "Bot quyidagilarni avtomatik o'chiradi:\n"
        "• Kirdi/chiqdi xabarlari\n"
        "• Rus tilidagi xabarlar\n"
        "• Reklama va spam\n"
        "• Rasm, video, stiker va boshqa media",
        parse_mode="HTML"
    )

@bot.message_handler(commands=["status"])
def cmd_status(message):
    if not is_owner(message.from_user.id):
        return
    bot.reply_to(message,
        "🟢 Bot faol va ishlayapti.\n"
        f"Guruh: {message.chat.title or 'shaxsiy'}\n"
        f"Chat ID: <code>{message.chat.id}</code>",
        parse_mode="HTML"
    )

# ---------- Botni ishga tushirish ----------

if __name__ == "__main__":
    print("✅ Moderator bot ishga tushdi...")
    print(f"   Egasi ID: {OWNER_ID}")
    bot.infinity_polling(timeout=30, long_polling_timeout=20)
