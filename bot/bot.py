import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
)

import database as db

load_dotenv()
db.init_db()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://example.com")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class AddWorkFSM(StatesGroup):
    category = State()
    author = State()
    title = State()
    content = State()

class AdminCardFSM(StatesGroup):
    card = State()

class AdminAdFSM(StatesGroup):
    title = State()
    text = State()

def is_admin(uid: int) -> bool:
    return bool(ADMIN_ID and uid == ADMIN_ID)

def welcome_kb(uid: int) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="🌐 Ijodxona saytiga o‘tish", web_app=WebAppInfo(url=WEBAPP_URL))],
        [
            InlineKeyboardButton(text="✍️ Asar yuklash", callback_data="add_work"),
            InlineKeyboardButton(text="☕ Donat karta", callback_data="show_card"),
        ],
        [
            InlineKeyboardButton(text="📊 Statistika", callback_data="show_stats"),
            InlineKeyboardButton(text="📚 Oxirgi 5 ta", callback_data="last_works"),
        ],
    ]
    if is_admin(uid):
        rows.append([InlineKeyboardButton(text="🛠 Admin boshqaruv", callback_data="adm_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Kartani o‘zgartirish", callback_data="adm_card")],
        [InlineKeyboardButton(text="📢 Reklama/taklif qo‘shish", callback_data="adm_ad")],
        [InlineKeyboardButton(text="🗑 Asarni o‘chirish", callback_data="adm_del_list")],
        [InlineKeyboardButton(text="⬅️ Menyuga qaytish", callback_data="back_menu")],
    ])

@dp.message(CommandStart())
async def cmd_start(message: Message):
    name = message.from_user.first_name or "Ijodkor"
    text = (
        f"Assalomu alaykum, <b>{name}</b>! 👋\n\n"
        "<b>Ijodxonaga marhamat!</b> ✨\n"
        "Quyidagi tugma orqali saytga o‘ting yoki botdan boshqaring."
    )
    await message.answer(text, reply_markup=welcome_kb(message.from_user.id), parse_mode="HTML")

@dp.callback_query(F.data == "back_menu")
async def back_menu(cb: CallbackQuery):
    name = cb.from_user.first_name or "Ijodkor"
    await cb.message.edit_text(
        f"Assalomu alaykum, <b>{name}</b>! 👋\n\n<b>Ijodxonaga marhamat!</b> ✨",
        reply_markup=welcome_kb(cb.from_user.id),
        parse_mode="HTML"
    )
    await cb.answer()

@dp.callback_query(F.data == "show_card")
async def show_card(cb: CallbackQuery):
    card = db.get_setting("donate_card")
    holder = db.get_setting("donate_holder")
    await cb.message.answer(f"☕ <b>Donat karta</b>\nRaqam: <code>{card}</code>\nEga: {holder}", parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data == "show_stats")
async def show_stats(cb: CallbackQuery):
    conn = db.get_conn()
    works_cnt = conn.execute("SELECT COUNT(*) FROM works").fetchone()[0]
    authors_cnt = conn.execute("SELECT COUNT(*) FROM authors").fetchone()[0]
    likes_sum = conn.execute("SELECT COALESCE(SUM(likes), 0) FROM works").fetchone()[0]
    conn.close()
    await cb.message.answer(
        f"📊 <b>Statistika</b>\n• Asarlar: <b>{works_cnt}</b>\n• Mualliflar: <b>{authors_cnt}</b>\n• Jami like: <b>{likes_sum}</b>",
        parse_mode="HTML"
    )
    await cb.answer()

@dp.callback_query(F.data == "last_works")
async def last_works(cb: CallbackQuery):
    conn = db.get_conn()
    rows = conn.execute("""
        SELECT w.id, w.title, w.category, w.likes, a.name
        FROM works w JOIN authors a ON a.id = w.author_id
        ORDER BY w.id DESC LIMIT 5
    """).fetchall()
    conn.close()
    lines = ["📚 <b>Oxirgi asarlar:</b>\n"] + [
        f"#{r['id']} • <b>{r['title']}</b> ({'She’r' if r['category']=='sher' else 'Hikoya'}) — {r['name']} [❤️ {r['likes']}]"
        for r in rows
    ]
    await cb.message.answer("\n".join(lines), parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data == "add_work")
async def add_work_start(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="📖 Hikoya", callback_data="cat_hikoya"),
        InlineKeyboardButton(text="✒ She’r", callback_data="cat_sher"),
    ]])
    await cb.message.answer("Qanday asar yuklaysiz?", reply_markup=kb)
    await state.set_state(AddWorkFSM.category)
    await cb.answer()

@dp.callback_query(F.data.startswith("cat_"))
async def pick_cat(cb: CallbackQuery, state: FSMContext):
    await state.update_data(category=cb.data.split("_")[1])
    await cb.message.answer("Muallif ismini yozing (yoki <code>.</code> yuboring):", parse_mode="HTML")
    await state.set_state(AddWorkFSM.author)
    await cb.answer()

@dp.message(AddWorkFSM.author)
async def get_author(message: Message, state: FSMContext):
    name = (message.from_user.full_name or "Muallif") if message.text.strip() == "." else message.text.strip()
    await state.update_data(author=name)
    await message.answer("Sarlavhani yozing:")
    await state.set_state(AddWorkFSM.title)

@dp.message(AddWorkFSM.title)
async def get_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("Matnni yuboring:")
    await state.set_state(AddWorkFSM.content)

@dp.message(AddWorkFSM.content)
async def get_content(message: Message, state: FSMContext):
    data = await state.get_data()
    author_id = db.get_or_create_author(data["author"], tg_id=message.from_user.id)
    conn = db.get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("""
        INSERT INTO works (author_id, title, content, category, views, likes, created_at)
        VALUES (?, ?, ?, ?, 0, 0, ?)
    """, (author_id, data["title"], message.text.strip(), data["category"], now))
    conn.commit()
    conn.close()
    await state.clear()
    await message.answer("✅ Asaringiz <b>Ijodxona</b>ga saqlandi!", reply_markup=welcome_kb(message.from_user.id), parse_mode="HTML")

@dp.callback_query(F.data == "adm_menu")
async def adm_menu(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        return await cb.answer("Faqat admin uchun", show_alert=True)
    await cb.message.edit_text("🛠 <b>Admin boshqaruv</b>", reply_markup=admin_kb(), parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data == "adm_card")
async def adm_card(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        return
    await cb.message.answer("Yangi karta raqamini yuboring:")
    await state.set_state(AdminCardFSM.card)
    await cb.answer()

@dp.message(AdminCardFSM.card)
async def adm_card_save(message: Message, state: FSMContext):
    db.set_setting("donate_card", message.text.strip())
    await state.clear()
    await message.answer("✅ Karta raqami yangilandi.")

@dp.callback_query(F.data == "adm_ad")
async def adm_ad(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        return
    await cb.message.answer("Reklama/taklif sarlavhasini yozing:")
    await state.set_state(AdminAdFSM.title)
    await cb.answer()

@dp.message(AdminAdFSM.title)
async def adm_ad_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("Reklama/taklif matnini yozing:")
    await state.set_state(AdminAdFSM.text)

@dp.message(AdminAdFSM.text)
async def adm_ad_save(message: Message, state: FSMContext):
    data = await state.get_data()
    conn = db.get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO ads (title, text, link, active, created_at) VALUES (?, ?, '', 1, ?)",
                 (data["title"], message.text.strip(), now))
    conn.commit()
    conn.close()
    await state.clear()
    await message.answer("✅ Reklama/taklif qo‘shildi.")

@dp.callback_query(F.data == "adm_del_list")
async def adm_del_list(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        return
    conn = db.get_conn()
    rows = conn.execute("SELECT id, title FROM works ORDER BY id DESC LIMIT 6").fetchall()
    conn.close()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🗑 #{r['id']} {r['title'][:26]}", callback_data=f"delw_{r['id']}")]
        for r in rows
    ])
    await cb.message.answer("O‘chirish uchun asarni tanlang:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data.startswith("delw_"))
async def adm_del_work(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        return
    wid = int(cb.data.split("_")[1])
    conn = db.get_conn()
    conn.execute("DELETE FROM comments WHERE work_id = ?", (wid,))
    conn.execute("DELETE FROM likes WHERE work_id = ?", (wid,))
    conn.execute("DELETE FROM bookmarks WHERE work_id = ?", (wid,))
    conn.execute("DELETE FROM works WHERE id = ?", (wid,))
    conn.commit()
    conn.close()
    await cb.message.answer(f"🗑 #{wid} asar o‘chirildi.")
    await cb.answer()

async def main():
    if not BOT_TOKEN:
        print("BOT_TOKEN topilmadi!")
        return
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
