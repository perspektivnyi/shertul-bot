import os, csv, logging
from aiohttp import web
from datetime import datetime
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (Message, CallbackQuery, InlineKeyboardMarkup,
                           InlineKeyboardButton, ReplyKeyboardMarkup,
                           KeyboardButton, ReplyKeyboardRemove)

# Render передаёт эти данные автоматически из настроек
TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

PHONE = "+7 (950) 166-11-44"
ADDRESS = "д. Каменное, ул. Новая, 27"
ORDERS = "orders.csv"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()
dp.include_router(router)

# ... (Здесь тот же самый код каталога CATS и TOP_TOOLS, что и раньше, он работает отлично) ...
CATS = {
    "electro": ("⚡ Электроинструмент", "от 500 ₽/сут", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/62b5f5d9e-5fda-495d-862f-a1e8054890f99474.png", ["Перфоратор Makita HR2470 — 600 ₽", "Шуруповерт DeWalt DCD791 — 500 ₽"]),
    "garden": ("🌱 Садовая техника", "от 600 ₽/сут", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/22b5f5d9e-5fda-495d-862f-a1e8054890f98196.png", ["Бензопила Stihl MS 180 — 700 ₽", "Мотобуксировщик Бурлак-М2 — 2500 ₽"]),
    "build": ("🧱 Строительное оборудование", "от 500 ₽/сут", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/42b5f5d9e-5fda-495d-862f-a1e8054890f95276.png", ["Бетономешалка 180 л — 600 ₽", "Виброплита 90 кг — 1800 ₽"]),
    "special": ("📏 Измерительные и спец.", "от 500 ₽/сут", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/12b5f5d9e-5fda-495d-862f-a1e8054890f98345.png", ["Лазерный уровень 3D — 600 ₽", "Отбойный молоток HM1203C — 1200 ₽"]),
    "consum": ("🧰 Аксессуары", "от 500 ₽/сут", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/12b5f5d9e-5fda-495d-862f-a1e8054890f97082.png", ["Автомобильный прицеп — 1500 ₽", "Лестница 3 м — 500 ₽"]),
    "heavy": ("🚛 Спецтехника", "от 8000 ₽/час", "https://image.qwenlm.ai/public_source/768e727a-2e8a-4725-9c78-868b1b53ccb5/5dbf62c00-9b7d-4365-b649-a0709b969eef6904.png", ["Автокран-манипулятор 3 т (стрела 14 м) — 8000 ₽/час"]),
}

def init_csv():
    if not os.path.exists(ORDERS):
        with open(ORDERS, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["Дата", "Имя", "Телефон", "Инструмент", "Получение", "Telegram ID"])

def save_csv(d, u):
    with open(ORDERS, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.now().strftime("%d.%m.%Y %H:%M"), d.get("name", ""), d.get("phone", ""), d.get("tool", ""), d.get("delivery", ""), u.id])

class Form(StatesGroup):
    name = State()
    phone = State()
    tool = State()
    delivery = State()

def menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛠 Каталог", callback_data="catalog")],
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="order")],
        [InlineKeyboardButton(text="🚚 Доставка и контакты", callback_data="info")]])

async def show(m, text, kb):
    try: await m.edit_text(text, reply_markup=kb)
    except: await m.answer(text, reply_markup=kb)

@router.message(Command("start"))
async def start(m: Message, state: FSMContext):
    await state.clear()
    t = (f"👋 <b>ШерТул — аренда в Ижевске</b>\n\n✅ Без залога по паспорту РФ\n✅ Оформление за 5 минут\n✅ Доставка от 1000 ₽\n\n📍 {ADDRESS}\n📞 {PHONE}")
    await m.answer(t, reply_markup=menu())

@router.callback_query(F.data == "menu")
async def to_menu(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(c.message, "Выберите действие:", menu())
    await c.answer()

@router.callback_query(F.data == "catalog")
async def catalog(c: CallbackQuery):
    kb = [[InlineKeyboardButton(text=v[0], callback_data="cat_" + k)] for k, v in CATS.items()]
    kb.append([InlineKeyboardButton(text="« Назад", callback_data="menu")])
    await show(c.message, "🛠 <b>Каталог ШерТул</b>\n\nВыберите категорию:", InlineKeyboardMarkup(inline_keyboard=kb))
    await c.answer()

@router.callback_query(F.data.startswith("cat_"))
async def category(c: CallbackQuery):
    title, price, photo, items = CATS[c.data[4:]]
    text = f"<b>{title}</b>\n\n" + "\n".join("• " + i for i in items) + f"\n\n💰 Цены {price}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Забронировать", callback_data="order")],
        [InlineKeyboardButton(text="« Назад", callback_data="catalog")]])
    try:
        await c.message.delete()
        await c.message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    except:
        await c.message.answer(text, reply_markup=kb)
    await c.answer()

@router.callback_query(F.data == "info")
async def info(c: CallbackQuery):
    text = f"🚚 <b>Доставка по Ижевску</b> — от 1000 ₽\n\n📍 Самовывоз: {ADDRESS}\n📞 Телефон: <b>{PHONE}</b>"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📝 Оставить заявку", callback_data="order")], [InlineKeyboardButton(text="« Назад", callback_data="menu")]])
    await show(c.message, text, kb)
    await c.answer()

@router.callback_query(F.data == "order")
async def order(c: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await show(c.message, "📝 <b>Заявка</b>\n\nШаг 1 из 4. Как к вам обращаться?", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отменить", callback_data="menu")]]))
    await c.answer()

@router.message(Form.name)
async def f_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text.strip())
    await state.set_state(Form.phone)
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📱 Отправить мой номер", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True)
    await m.answer("Шаг 2 из 4. Номер телефона?", reply_markup=kb)

@router.message(Form.phone)
async def f_phone(m: Message, state: FSMContext):
    phone = m.contact.phone_number if m.contact else (m.text or "").strip()
    await state.update_data(phone=phone)
    await state.set_state(Form.tool)
    await m.answer("✅ Принял!", reply_markup=ReplyKeyboardRemove())
    await m.answer("Шаг 3 из 4. Какой инструмент нужен?")

@router.message(Form.tool)
async def f_tool(m: Message, state: FSMContext):
    await state.update_data(tool=m.text.strip())
    await state.set_state(Form.delivery)
    await m.answer("Шаг 4 из 4. Как получите инструмент?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚗 Самовывоз", callback_data="d_self")],
        [InlineKeyboardButton(text="🚚 Доставка от 1000 ₽", callback_data="d_yes")]]))

@router.callback_query(StateFilter(Form.delivery), F.data.in_({"d_self", "d_yes"}))
async def finish(c: CallbackQuery, state: FSMContext):
    d = await state.get_data()
    d["delivery"] = "Доставка по Ижевску" if c.data == "d_yes" else f"Самовывоз ({ADDRESS})"
    save_csv(d, c.from_user)
    
    admin_msg = f"🔥 <b>НОВАЯ ЗАЯВКА</b>\n👤 {d['name']}\n📞 <code>{d['phone']}</code>\n🛠 {d['tool']}\n📦 {d['delivery']}\n🕒 {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    if ADMIN_ID:
        try: await bot.send_message(ADMIN_ID, admin_msg)
        except: pass
        
    await show(c.message, f"✅ <b>Заявка принята!</b>\n\nПерезвоним на {d['phone']} в течение 5–10 минут.\n\n📞 Срочно: {PHONE}", menu())
    await state.clear()
    await c.answer()

@router.message()
async def other(m: Message):
    if ADMIN_ID and m.text:
        try: await bot.send_message(ADMIN_ID, f"💬 Сообщение от @{m.from_user.username}:\n{m.text}")
        except: pass
    await m.answer(f"Передал менеджеру. Срочно — звоните: <b>{PHONE}</b>", reply_markup=menu())

async def handle(request):
    return web.Response(text="Бот ШерТул работает ✅")

async def main():
    init_csv()
    logging.info("Бот ШерТул запущен на Render!")
    # Запускаем мини-HTTP сервер для Render
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get('PORT', 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    logging.info(f"HTTP сервер запущен на порту {port}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    try: asyncio.run(main())
    except (KeyboardInterrupt, SystemExit): logging.info("Бот остановлен")
