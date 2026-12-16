import asyncio
import os
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
DB_PATH = os.getenv("DB_PATH", "bot_data.sqlite3")

PACKAGES = [
    (1, 3000), (10, 30000), (20, 60000), (30, 90000),
    (50, 150000), (75, 225000), (100, 300000)
]

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS settings
                    (key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS orders
                    (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                     username TEXT, first_name TEXT, volume INTEGER NOT NULL,
                     amount INTEGER NOT NULL, receipt_file_id TEXT,
                     status TEXT NOT NULL DEFAULT 'pending',
                     connection_link TEXT, created_at TEXT NOT NULL)""")
    conn.commit()
    return conn

def get_setting(key, default=""):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

def set_setting(key, value):
    with db() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, value))
        c.commit()

def is_admin(user_id):
    return user_id in ADMIN_IDS

class UserFlow(StatesGroup):
    waiting_receipt = State()

class AdminFlow(StatesGroup):
    waiting_card = State()
    waiting_link = State()

main_kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="🛒 خرید سرویس حجمی"), KeyboardButton(text="💰 کیف پول")],
    [KeyboardButton(text="👤 حساب کاربری"), KeyboardButton(text="📋 مدیریت اشتراک‌ها")],
    [KeyboardButton(text="💡 آموزش‌ها"), KeyboardButton(text="👨‍💻 پشتیبانی")]
], resize_keyboard=True)

def packages_kb():
    rows = []
    row = []
    for volume, price in PACKAGES:
        row.append(InlineKeyboardButton(text=f"{volume} گیگ | {price:,} تومان", callback_data=f"buy:{volume}"))
        if len(row) == 2:
            rows.append(row); row = []
    if row: rows.append(row)
    rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_order_kb(order_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 ارسال لینک اتصال", callback_data=f"link:{order_id}")]
    ])

async def start(message: Message):
    await message.answer(
        "به ربات <b>Arnik Vpn</b> خوش آمدید.\n\nاز منوی زیر سرویس موردنظرتان را انتخاب کنید.",
        reply_markup=main_kb
    )

async def buy_menu(message: Message):
    lines = ["📦 تعرفه سرویس حجمی", "اعتبار زمانی: نامحدود", ""]
    lines += [f"• {v} گیگابایت: {p:,} تومان" for v, p in PACKAGES]
    await message.answer("\n".join(lines), reply_markup=packages_kb())

async def choose_package(call: CallbackQuery, state: FSMContext, bot: Bot):
    volume = int(call.data.split(":")[1])
    price = dict(PACKAGES)[volume]
    card = get_setting("bank_details", "")
    if not card:
        await call.message.answer("اطلاعات پرداخت هنوز توسط مدیر تنظیم نشده است. لطفاً بعداً مراجعه کنید.")
        await call.answer()
        return
    await state.update_data(volume=volume, amount=price)
    await state.set_state(UserFlow.waiting_receipt)
    await call.message.answer(
        f"🧾 <b>پیش‌فاکتور سفارش</b>\n"
        f"حجم: {volume} گیگابایت\nمبلغ: {price:,} تومان\n"
        f"اعتبار زمانی: نامحدود\n\n"
        f"💳 اطلاعات واریز:\n<code>{card}</code>\n\n"
        "پس از واریز، لطفاً عکس رسید پرداخت را همین‌جا ارسال کنید."
    )
    await call.answer()

async def receive_receipt(message: Message, state: FSMContext, bot: Bot):
    if not message.photo:
        await message.answer("لطفاً تصویر رسید واریز را به‌صورت عکس ارسال کنید.")
        return
    data = await state.get_data()
    volume, amount = data["volume"], data["amount"]
    user = message.from_user
    with db() as c:
        cur = c.execute(
            "INSERT INTO orders(user_id,username,first_name,volume,amount,receipt_file_id,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (user.id, user.username or "", user.first_name or "", volume, amount,
             message.photo[-1].file_id, "pending", datetime.utcnow().isoformat())
        )
        order_id = cur.lastrowid
        c.commit()
    await state.clear()
    await message.answer("✅ رسید شما دریافت شد. پس از بررسی پرداخت، لینک اتصال برایتان ارسال می‌شود.", reply_markup=main_kb)
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_photo(
                admin_id, message.photo[-1].file_id,
                caption=(f"🛒 <b>سفارش جدید #{order_id}</b>\n"
                         f"کاربر: {user.full_name}\nشناسه: <code>{user.id}</code>\n"
                         f"نام کاربری: @{user.username or 'ندارد'}\n"
                         f"حجم: {volume} گیگابایت\nمبلغ: {amount:,} تومان\n"
                         f"وضعیت: در انتظار بررسی"),
                reply_markup=admin_order_kb(order_id)
            )
        except Exception:
            pass

async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("شما دسترسی مدیر ندارید.")
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 تغییر شماره کارت/حساب", callback_data="setcard")],
        [InlineKeyboardButton(text="📋 سفارش‌های اخیر", callback_data="orders")]
    ])
    await message.answer("پنل مدیریت Arnik Vpn", reply_markup=kb)

async def admin_callback(call: CallbackQuery, state: FSMContext, bot: Bot):
    if not is_admin(call.from_user.id):
        await call.answer("دسترسی ندارید.", show_alert=True); return
    if call.data == "setcard":
        await state.set_state(AdminFlow.waiting_card)
        await call.message.answer("شماره کارت یا اطلاعات حساب جدید را در یک پیام ارسال کنید.")
    elif call.data == "orders":
        with db() as c:
            rows = c.execute("SELECT id,user_id,volume,amount,status FROM orders ORDER BY id DESC LIMIT 10").fetchall()
        if not rows:
            await call.message.answer("هنوز سفارشی ثبت نشده است.")
        else:
            for oid, uid, vol, amt, status in rows:
                await call.message.answer(
                    f"سفارش #{oid}\nکاربر: {uid}\nحجم: {vol} گیگ\nمبلغ: {amt:,} تومان\nوضعیت: {status}",
                    reply_markup=admin_order_kb(oid)
                )
    elif call.data.startswith("link:"):
        order_id = int(call.data.split(":")[1])
        with db() as c:
            row = c.execute("SELECT user_id,status FROM orders WHERE id=?", (order_id,)).fetchone()
        if not row:
            await call.message.answer("سفارش پیدا نشد.")
        else:
            await state.update_data(order_id=order_id, customer_id=row[0])
            await state.set_state(AdminFlow.waiting_link)
            await call.message.answer(f"لینک اتصال سفارش #{order_id} را در پیام بعدی ارسال کنید.")
    await call.answer()

async def save_card(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    set_setting("bank_details", message.text.strip())
    await state.clear()
    await message.answer("✅ اطلاعات حساب با موفقیت تغییر کرد.")

async def send_link(message: Message, state: FSMContext, bot: Bot):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    link = (message.text or "").strip()
    if not link:
        await message.answer("لطفاً لینک را به‌صورت متن ارسال کنید.")
        return
    customer_id, order_id = data["customer_id"], data["order_id"]
    try:
        await bot.send_message(customer_id, f"✅ پرداخت شما بررسی و تأیید شد.\n\n🔗 لینک اتصال شما:\n{link}")
        with db() as c:
            c.execute("UPDATE orders SET status='delivered', connection_link=? WHERE id=?", (link, order_id))
            c.commit()
        await message.answer(f"✅ لینک سفارش #{order_id} برای مشتری ارسال شد.")
        await state.clear()
    except Exception as e:
        await message.answer(f"ارسال لینک انجام نشد. خطا: {e}")

async def generic_menu(message: Message):
    if message.text == "💰 کیف پول":
        await message.answer("کیف پول فعلاً فعال نیست. خرید سرویس از بخش خرید انجام می‌شود.")
    elif message.text == "👤 حساب کاربری":
        await message.answer(f"شناسه تلگرام شما: {message.from_user.id}")
    elif message.text == "📋 مدیریت اشتراک‌ها":
        await message.answer("برای مشاهده اشتراک‌ها، پس از تحویل سرویس از پشتیبانی پیگیری کنید.")
    elif message.text == "💡 آموزش‌ها":
        await message.answer("آموزش‌ها به‌زودی اضافه می‌شوند.")
    elif message.text == "👨‍💻 پشتیبانی":
        await message.answer("برای پشتیبانی با مدیر ربات در ارتباط باشید.")

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")
    if not ADMIN_IDS:
        raise RuntimeError("ADMIN_IDS تنظیم نشده است. شناسه عددی مدیر را وارد کنید.")
    db()
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.message.register(start, CommandStart())
    dp.message.register(admin_panel, Command("admin"))
    dp.callback_query.register(choose_package, F.data.startswith("buy:"))
    dp.callback_query.register(admin_callback, F.data.in_({"setcard", "orders"}) | F.data.startswith("link:"))
    dp.callback_query.register(lambda c: c.answer(), F.data == "back")
    dp.message.register(save_card, AdminFlow.waiting_card)
    dp.message.register(send_link, AdminFlow.waiting_link)
    dp.message.register(receive_receipt, UserFlow.waiting_receipt)
    dp.message.register(buy_menu, F.text == "🛒 خرید سرویس حجمی")
    dp.message.register(generic_menu, F.text.in_({"💰 کیف پول","👤 حساب کاربری","📋 مدیریت اشتراک‌ها","💡 آموزش‌ها","👨‍💻 پشتیبانی"}))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
