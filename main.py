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
BOT_TOKEN = "8701282153:AAHsp0p8HuEMC68yK63DIxubIl-s460Dn2A"
ADMIN_ID = 6052580480

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- FSM (Holatlar) ---
class MenuForm(StatesGroup):
    button_name = State()
    message_text = State()
    inline_link = State()

class EditMenuForm(StatesGroup):
    select_button = State()
    new_message_text = State()
    new_inline_link = State()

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
        CREATE TABLE IF NOT EXISTS custom_menus (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            button_name TEXT UNIQUE,
            message_text TEXT,
            inline_title TEXT,
            inline_link TEXT
        )
    ''')
    conn.commit()
    conn.close()

# --- DINAMIK MENUNI YIG'ISH ---
def get_dynamic_menu():
    keyboard_rows = [
        [KeyboardButton(text="📱 Open the App", web_app=WebAppInfo(url="https://upmeta.uz"))],
        [KeyboardButton(text="🌐 Instagram"), KeyboardButton(text="🆓 Free server"), KeyboardButton(text="💎 Paid server")]
    ]
    
    try:
        conn = sqlite3.connect('upmeta.db')
        cursor = conn.cursor()
        cursor.execute("SELECT button_name FROM custom_menus")
        custom_buttons = cursor.fetchall()
        conn.close()
        
        for btn in custom_buttons:
            keyboard_rows.append([KeyboardButton(text=btn[0])])
    except:
        pass

    return ReplyKeyboardMarkup(keyboard=keyboard_rows, resize_keyboard=True)


# --- 1. ADMIN PANEL BUYRUQLARI (ENG BOSHIDA TURishi SHART) ---
@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Yangi Tugma Qo'shish", callback_data="add_menu_btn")],
        [InlineKeyboardButton(text="✏️ Mavjud Tugmani Tahrirlash", callback_data="edit_menu_btn")],
        [InlineKeyboardButton(text="🗑 Tugmani O'chirish", callback_data="del_menu_btn")]
    ])
    await message.answer("⚙️ <b>UpMeta Admin Panel (Konstruktor)</b>\n\nQuyidagi amallardan birini tanlang:", reply_markup=kb, parse_mode="HTML")


# --- FOYDALANUVCHI QISMI / START ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    lang_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")]
    ])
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
    await callback.message.answer(welcome_text, reply_markup=get_dynamic_menu())
    await callback.answer()


# --- ADMIN CALLBACK (TUGMALAR) QISMI ---
@dp.callback_query(F.data == "add_menu_btn")
async def add_menu_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.set_state(MenuForm.button_name)
    await callback.message.answer("Yangi tugma nomini yuboring (Masalan: 🚀 VIP Kanal):")
    await callback.answer()

@dp.message(MenuForm.button_name)
async def process_btn_name(message: Message, state: FSMContext):
    await state.update_data(button_name=message.text)
    await state.set_state(MenuForm.message_text)
    await message.answer("Tugma bosilganda chiqadigan **xabar matnini** kiriting:")

@dp.message(MenuForm.message_text)
async def process_btn_text(message: Message, state: FSMContext):
    await state.update_data(message_text=message.text)
    await state.set_state(MenuForm.inline_link)
    await message.answer("Ichiga chiqadigan inline tugma va havolani quyidagi formatda yuboring:\n\n`Kanalga o'tish | https://t.me/...`\n\nAgar kerak bo'lmasa, `yo'q` deb yuboring.")

@dp.message(MenuForm.inline_link)
async def process_btn_link(message: Message, state: FSMContext):
    data = await state.get_data()
    b_name = data['button_name']
    m_text = data['message_text']
    
    input_data = message.text
    title, link = "", ""
    if "|" in input_data:
        parts = input_data.split("|")
        title = parts[0].strip()
        link = parts[1].strip()

    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO custom_menus (button_name, message_text, inline_title, inline_link) VALUES (?, ?, ?, ?)",
                       (b_name, m_text, title, link))
        conn.commit()
        success = True
    except:
        success = False
    conn.close()

    await state.clear()
    
    if success:
        await message.answer(f"✅ <b>{b_name}</b> tugmasi qo'shildi!", parse_mode="HTML", reply_markup=get_dynamic_menu())
    else:
        await message.answer("❌ Xatolik: Bunday nomdagi tugma mavjud.")


# TAHRIRLASH
@dp.callback_query(F.data == "edit_menu_btn")
async def edit_menu_start(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("SELECT button_name FROM custom_menus")
    buttons = cursor.fetchall()
    conn.close()

    if not buttons:
        await callback.message.answer("Hozircha tahrirlash uchun maxsus tugmalar yo'q.")
        await callback.answer()
        return

    kb_list = []
    for btn in buttons:
        kb_list.append([InlineKeyboardButton(text=btn[0], callback_data=f"editbtn_{btn[0]}")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=kb_list)
    await callback.message.answer("Qaysi tugmani tahrirlamoqchisiz? Tanlang:", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("editbtn_"))
async def edit_selected_button(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    b_name = callback.data.replace("editbtn_", "")
    await state.update_data(button_name=b_name)
    await state.set_state(EditMenuForm.new_message_text)
    
    await callback.message.answer(f"<b>{b_name}</b> tugmasi uchun **yangi xabar matnini** kiriting:", parse_mode="HTML")
    await callback.answer()

@dp.message(EditMenuForm.new_message_text)
async def process_edit_text(message: Message, state: FSMContext):
    await state.update_data(new_message_text=message.text)
    await state.set_state(EditMenuForm.new_inline_link)
    await message.answer("Yangi inline tugma va havolani kiriting (Format: `Nomi | https://...` yoki `yo'q`):")

@dp.message(EditMenuForm.new_inline_link)
async def process_edit_link(message: Message, state: FSMContext):
    data = await state.get_data()
    b_name = data['button_name']
    new_text = data['new_message_text']
    
    input_data = message.text
    title, link = "", ""
    if "|" in input_data:
        parts = input_data.split("|")
        title = parts[0].strip()
        link = parts[1].strip()

    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE custom_menus SET message_text=?, inline_title=?, inline_link=? WHERE button_name=?",
                   (new_text, title, link, b_name))
    conn.commit()
    conn.close()

    await state.clear()
    await message.answer(f"✅ <b>{b_name}</b> tugmasi muvaffaqiyatli tahrirlandi!", parse_mode="HTML", reply_markup=get_dynamic_menu())


# O'CHIRISH
@dp.callback_query(F.data == "del_menu_btn")
async def delete_menu_start(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("SELECT button_name FROM custom_menus")
    buttons = cursor.fetchall()
    conn.close()

    if not buttons:
        await callback.message.answer("O'chirish uchun tugmalar mavjud emas.")
        await callback.answer()
        return

    kb_list = []
    for btn in buttons:
        kb_list.append([InlineKeyboardButton(text=f"❌ {btn[0]}", callback_data=f"delbtn_{btn[0]}")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=kb_list)
    await callback.message.answer("Qaysi tugmani o'chirib tashlamoqchisiz? Tanlang:", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("delbtn_"))
async def delete_button_process(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    
    b_name = callback.data.replace("delbtn_", "")
    
    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM custom_menus WHERE button_name=?", (b_name,))
    conn.commit()
    conn.close()

    await callback.message.edit_text(f"🗑 <b>{b_name}</b> tugmasi muvaffaqiyatli o'chirildi!", parse_mode="HTML")
    await callback.message.answer("Menyu yangilandi:", reply_markup=get_dynamic_menu())
    await callback.answer()


# --- 2. UMUMIY XABARLAR (ENG OXIRIDA TURishi SHART) ---
@dp.message(~F.text.startswith("/"))
async def handle_all_messages(message: Message):
    text = message.text
    
    if text == "🌐 Instagram":
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📸 Instagram sahifamiz", url="https://instagram.com/")]
        ])
        await message.answer("Bizning rasmiy Instagram sahifamizga xush kelibsiz! 🌐", reply_markup=kb)
        return

    if text in ["🆓 Free server", "💎 Paid server"]:
        await message.answer(f"Siz <b>{text}</b> bo'limidasiz. Admin panel orqali ma'lumotlarni tahrirlashingiz mumkin.", parse_mode="HTML")
        return

    conn = sqlite3.connect('upmeta.db')
    cursor = conn.cursor()
    cursor.execute("SELECT message_text, inline_title, inline_link FROM custom_menus WHERE button_name=?", (text,))
    row = cursor.fetchone()
    conn.close()

    if row:
        msg_text, title, link = row
        kb = None
        if title and link:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=title, url=link)]
            ])
        await message.answer(msg_text, reply_markup=kb, parse_mode="HTML")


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
    
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except:
        pass
    
    asyncio.create_task(web_server())
    print("Bot va To'liq Admin Konstruktori ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
