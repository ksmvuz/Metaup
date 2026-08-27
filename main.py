import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
)

# DIQQAT: O'z botingiz tokenini shu yerga qo'ying
BOT_TOKEN = "BU_YERGA_BOTFATHER_BERGAN_TOKENNI_QOYING"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    # Foydalanuvchilar jadvalini yaratish
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            lang TEXT
        )
    ''')
    conn.commit()
    conn.close()

# --- KLAVIATURALAR (TUGMALAR) ---
# Til tanlash tugmalari
lang_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz")],
    [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    [InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")]
])

# Asosiy menyu (Web App va pastki tugmalar)
def get_main_menu():
    # Web App uchun silka (o'zingizning saytingizni qo'yasiz)
    web_app_url = "https://upmeta.uz" 
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Open the App", web_app=WebAppInfo(url=web_app_url))],
            [KeyboardButton(text="🌐 Instagram")],
            [KeyboardButton(text="🆓 Free server"), KeyboardButton(text="💎 Paid server")]
        ],
        resize_keyboard=True
    )
    return keyboard

# --- XABARLAR YUBORISH (HANDLERLAR) ---
# /start komandasi
@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Welcome to UpMeta! 🚀\nIltimos, tilni tanlang / Пожалуйста, выберите язык / Please select a language:",
        reply_markup=lang_keyboard
    )

# Til tanlanganda ishlaydigan kod
@dp.callback_query(F.data.startswith("lang_"))
async def language_selected(callback: CallbackQuery):
    lang_code = callback.data.split("_")[1] # 'uz', 'ru', yoki 'en' ni ajratib olamiz
    user_id = callback.from_user.id
    
    # Bazaga saqlash
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO users (user_id, lang) VALUES (?, ?)", (user_id, lang_code))
    conn.commit()
    conn.close()
    
    # Tilga qarab javob qaytarish (Hozircha faqat O'zbekcha misol)
    welcome_text = "UpMeta botiga xush kelibsiz! 🚀\nQuyidagi menyudan kerakli bo'limni tanlang:"
    if lang_code == "ru":
        welcome_text = "Добро пожаловать в UpMeta! 🚀\nВыберите нужный раздел из меню ниже:"
    elif lang_code == "en":
        welcome_text = "Welcome to UpMeta! 🚀\nSelect the required section from the menu below:"

    await callback.message.delete() # Til tanlash xabarini o'chirib tashlaymiz
    await callback.message.answer(welcome_text, reply_markup=get_main_menu())
    await callback.answer()

# --- BOTNI ISHGA TUSHIRISH ---
async def main():
    init_db()
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
  
