import asyncio
import sqlite3
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
)

# --- SIZNING SOZLAMALARINGIZ ---
BOT_TOKEN = "8701282153:AAERJCAICa3PCcKdzaSwVpkm0Nq1BmtwBLc"
ADMIN_ID = 6052580480

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- FSM (Admin uchun holatlar) ---
class ServerForm(StatesGroup):
    server_type = State()
    name = State()
    details = State()
    link = State()

# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            lang TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            name TEXT,
            details TEXT,
            link TEXT
        )
    ''')
    conn.commit()
    conn.close()

# --- KLAVIATURALAR ---
lang_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz")],
    [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    [InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")]
])

def get_main_menu():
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

# --- FOYDALANUVCHI QISMI ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Welcome to UpMeta! 🚀\nIltimos, tilni tanlang / Пожалуйста, выберите язык / Please select a language:",
        reply_markup=lang_keyboard
    )

@dp.callback_query(F.data.startswith("lang_"))
async def language_selected(callback: CallbackQuery):
    lang_code = callback.data.split("_")[1]
    user_id = callback.from_user.id
    
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO users (user_id, lang) VALUES (?, ?)", (user_id, lang_code))
    conn.commit()
    conn.close()
    
    welcome_text = "UpMeta botiga xush kelibsiz! 🚀\nQuyidagi menyudan kerakli bo'limni tanlang:"
    if lang_code == "ru":
        welcome_text = "Добро пожаловать в UpMeta! 🚀\nВыберите нужный раздел из меню ниже:"
    elif lang_code == "en":
        welcome_text = "Welcome to UpMeta! 🚀\nSelect the required section from the menu below:"

    await callback.message.delete()
    await callback.message.answer(welcome_text, reply_markup=get_main_menu())
    await callback.answer()

@dp.message(F.text.in_(["🆓 Free server", "💎 Paid server"]))
async def show_servers(message: Message):
    s_type = "free" if "Free" in message.text else "paid"
    
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name, details, link FROM servers WHERE type=?", (s_type,))
    servers = cursor.fetchall()
    conn.close()

    if not servers:
        await message.answer("Hozircha bu bo'limda serverlar yo'q. / Пока нет серверов.")
        return

    for server in servers:
        name, details, link = server
        text = f"🔹 <b>{name}</b>\n📝 {details}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Ulanish / Подключиться", url=link)]
        ])
        await message.answer(text, reply_markup=kb, parse_mode="HTML")

# --- ADMIN PANEL QISMI ---
@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Free Server qo'shish", callback_data="add_free")],
        [InlineKeyboardButton(text="➕ Paid Server qo'shish", callback_data="add_paid")]
    ])
    await message.answer("⚙️ Admin panelga xush kelibsiz! Nima qilamiz?", reply_markup=kb)

@dp.callback_query(F.data.in_(["add_free", "add_paid"]))
async def add_server_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    s_type = "free" if callback.data == "add_free" else "paid"
    await state.update_data(server_type=s_type)
    await state.set_state(ServerForm.name)
    
    await callback.message.answer(f"Yangi <b>{s_type.upper()}</b> server nomini kiriting:", parse_mode="HTML")
    await callback.answer()

@dp.message(ServerForm.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(ServerForm.details)
    await message.answer("Server haqida ma'lumot (yoki narxini) kiriting:\n(Masalan: Oylik 5$ yoki Tezligi 100mb/s)")

@dp.message(ServerForm.details)
async def process_details(message: Message, state: FSMContext):
    await state.update_data(details=message.text)
    await state.set_state(ServerForm.link)
    await message.answer("Server havolasini (URL) kiriting:\n(Masalan: https://t.me/...)")

@dp.message(ServerForm.link)
async def process_link(message: Message, state: FSMContext):
    data = await state.get_data()
    s_type = data['server_type']
    name = data['name']
    details = data['details']
    link = message.text

    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO servers (type, name, details, link) VALUES (?, ?, ?, ?)", 
                   (s_type, name, details, link))
    conn.commit()
    conn.close()

    await state.clear()
    await message.answer(f"✅ Yangi server muvaffaqiyatli saqlandi!\n\n🔹 Nomi: {name}\n📝 Ma'lumot: {details}")

# --- RENDER UCHUN SOXTA WEB-SERVER ---
async def handle(request):
    return web.Response(text="UpMeta bot is running!")

async def web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

# --- BOTNI ISHGA TUSHIRISH ---
async def main():
    init_db()
    
    # Eski webhook to'qnashuvini oldini olish uchun o'chiramiz
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        print("Webhook tozalandi!")
    except Exception as e:
        print(f"Webhook tozalashda xatolik: {e}")
    
    # Render port talabini qondirish uchun veb-server
    asyncio.create_task(web_server())
    print("Soxta veb-server ishga tushdi...")
    
    print("Bot ishlashni boshladi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
