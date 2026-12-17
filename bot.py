import asyncio
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BufferedInputFile,
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ENV_ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
DB_PATH = os.getenv("DB_PATH", "bot_data.sqlite3")

DEFAULT_FEATURES = {
    "feat_buy": "1",
    "feat_wallet": "1",
    "feat_discount": "1",
    "feat_referral": "1",
    "feat_card_pay": "1",
}

FEATURE_LABELS = {
    "feat_buy": "خرید سرویس",
    "feat_wallet": "کیف پول",
    "feat_discount": "کد تخفیف",
    "feat_referral": "زیرمجموعه‌گیری",
    "feat_card_pay": "پرداخت کارت‌به‌کارت",
}

DEFAULT_BUTTONS = {
    "btn_buy": "🛒 خرید سرویس حجمی",
    "btn_wallet": "💰 کیف پول",
    "btn_account": "👤 حساب کاربری",
    "btn_orders": "📋 مدیریت اشتراک‌ها",
    "btn_referral": "🎁 دعوت دوستان",
    "btn_guide": "💡 آموزش‌ها",
    "btn_support": "👨‍💻 پشتیبانی",
}

BUTTON_LABELS = {
    "btn_buy": "کلید اصلی: خرید سرویس حجمی",
    "btn_wallet": "کلید اصلی: کیف پول",
    "btn_account": "کلید اصلی: حساب کاربری",
    "btn_orders": "کلید اصلی: مدیریت اشتراک‌ها",
    "btn_referral": "کلید اصلی: دعوت دوستان",
    "btn_guide": "کلید اصلی: آموزش‌ها",
    "btn_support": "کلید اصلی: پشتیبانی",
}

DEFAULT_SUB_BUTTONS = {
    "sub_dur_1": "🗓 یک ماهه",
    "sub_dur_3": "🗓 سه ماهه",
    "sub_dur_back": "↩️ تغییر مدت‌زمان",
    "sub_chk_disc": "🎁 وارد کردن کد تخفیف",
    "sub_chk_wallet": "💰 پرداخت از طریق کیف پول",
    "sub_chk_card": "💳 پرداخت کارت‌به‌کارت و ارسال رسید",
    "sub_wallet_topup": "➕ درخواست شارژ کیف پول",
}

SUB_BUTTON_LABELS = {
    "sub_dur_1": "زیرمنوی خرید: یک ماهه",
    "sub_dur_3": "زیرمنوی خرید: سه ماهه",
    "sub_dur_back": "زیرمنوی سرویس‌ها: تغییر مدت‌زمان",
    "sub_chk_disc": "زیرمنوی پیش‌فاکتور: کد تخفیف",
    "sub_chk_wallet": "زیرمنوی پیش‌فاکتور: پرداخت کیف پول",
    "sub_chk_card": "زیرمنوی پیش‌فاکتور: پرداخت کارت‌به‌کارت",
    "sub_wallet_topup": "زیرمنوی کیف پول: درخواست شارژ",
}

DEFAULT_TEXTS = {
    "txt_start": "به ربات <b>Arnik Vpn</b> خوش آمدید.\n\nاز منوی زیر گزینه موردنظرتان را انتخاب کنید.",
    "txt_duration_prompt": "⏳ مدت‌زمان اشتراک موردنظر خود را انتخاب کنید:",
    "txt_buy_header": "📦 <b>تعرفه سرویس حجمی</b>\nسرویس موردنظر را انتخاب کنید:",
    "txt_invoice_header": "🧾 <b>پیش‌فاکتور سفارش</b>",
    "txt_wallet_header": "💰 <b>کیف پول شما</b>",
    "txt_account_header": "👤 <b>حساب کاربری</b>",
    "txt_orders_header": "📋 <b>سفارش‌ها و اشتراک‌های اخیر شما</b>",
    "txt_referral_header": "🎁 <b>زیرمجموعه‌گیری و دعوت دوستان</b>",
    "guide_text": "آموزش اتصال به‌زودی در این بخش قرار می‌گیرد.",
    "support_text": "پشتیبانی و فروش: @ArnikJet\nکانال رسمی: @ArnikVpn",
    "shutdown_message": "⛔️ ربات در حال حاضر به صورت موقت خاموش است. لطفاً کمی بعد دوباره تلاش کنید.",
}

TEXT_LABELS = {
    "txt_start": "متن خوش‌آمدگویی (/start)",
    "txt_duration_prompt": "متن انتخاب مدت‌زمان (یک ماهه / سه ماهه)",
    "txt_buy_header": "متن بالای لیست سرویس‌ها",
    "txt_invoice_header": "عنوان پیش‌فاکتور سفارش",
    "txt_wallet_header": "عنوان بخش کیف پول",
    "txt_account_header": "عنوان بخش حساب کاربری",
    "txt_orders_header": "عنوان بخش مدیریت اشتراک‌ها",
    "txt_referral_header": "عنوان بخش دعوت دوستان",
    "guide_text": "متن بخش آموزش‌ها",
    "support_text": "متن بخش پشتیبانی",
    "shutdown_message": "پیغام خاموشی کامل ربات",
}

STATUS_LABELS = {
    "pending": "⏳ در انتظار بررسی",
    "delivered": "✅ تحویل‌شده",
    "rejected": "❌ ردشده",
}


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS packages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        volume INTEGER NOT NULL,
                        price INTEGER NOT NULL,
                        duration_months INTEGER NOT NULL DEFAULT 1,
                        is_active INTEGER NOT NULL DEFAULT 1
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        first_name TEXT,
                        balance INTEGER NOT NULL DEFAULT 0,
                        referrer_id INTEGER,
                        is_blocked INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS orders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        username TEXT,
                        first_name TEXT,
                        package_id INTEGER,
                        volume INTEGER NOT NULL,
                        duration_months INTEGER NOT NULL DEFAULT 1,
                        amount INTEGER NOT NULL,
                        discount_code TEXT,
                        discount_amount INTEGER NOT NULL DEFAULT 0,
                        pay_method TEXT NOT NULL DEFAULT 'card',
                        receipt_file_id TEXT,
                        status TEXT NOT NULL DEFAULT 'pending',
                        connection_link TEXT,
                        reject_reason TEXT,
                        created_at TEXT NOT NULL,
                        last_reminded_at TEXT
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        amount INTEGER NOT NULL,
                        tx_type TEXT NOT NULL,
                        description TEXT,
                        created_at TEXT NOT NULL
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS discounts (
                        code TEXT PRIMARY KEY,
                        discount_type TEXT NOT NULL,
                        value INTEGER NOT NULL,
                        is_active INTEGER NOT NULL DEFAULT 1
                    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS admins (
                        user_id INTEGER PRIMARY KEY,
                        added_at TEXT NOT NULL
                    )""")

    pkg_cols = {r[1] for r in conn.execute("PRAGMA table_info(packages)").fetchall()}
    if "duration_months" not in pkg_cols:
        conn.execute("ALTER TABLE packages ADD COLUMN duration_months INTEGER NOT NULL DEFAULT 1")

    order_cols = {r[1] for r in conn.execute("PRAGMA table_info(orders)").fetchall()}
    for col, ddl in [
        ("package_id", "INTEGER"),
        ("duration_months", "INTEGER NOT NULL DEFAULT 1"),
        ("discount_code", "TEXT"),
        ("discount_amount", "INTEGER NOT NULL DEFAULT 0"),
        ("pay_method", "TEXT NOT NULL DEFAULT 'card'"),
        ("reject_reason", "TEXT"),
        ("last_reminded_at", "TEXT"),
    ]:
        if col not in order_cols:
            conn.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl}")

    user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    for col, ddl in [
        ("balance", "INTEGER NOT NULL DEFAULT 0"),
        ("referrer_id", "INTEGER"),
        ("is_blocked", "INTEGER NOT NULL DEFAULT 0"),
    ]:
        if col not in user_cols:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")

    for k, v in DEFAULT_FEATURES.items():
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))

    for k, v in DEFAULT_BUTTONS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))

    for k, v in DEFAULT_SUB_BUTTONS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))

    for k, v in DEFAULT_TEXTS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))

    conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES('referral_percent', '10')")
    conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES('bot_shutdown', '0')")
    conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES('stats_reset_at', '')")
    conn.commit()
    return conn


def get_setting(key, default=""):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default


def set_setting(key, value):
    with db() as c:
        c.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
        c.commit()


def is_bot_shutdown() -> bool:
    return get_setting("bot_shutdown", "0") == "1"


def get_btn(key):
    return get_setting(key, DEFAULT_BUTTONS[key])


def get_sub_btn(key):
    return get_setting(key, DEFAULT_SUB_BUTTONS[key])


def build_duration_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=get_sub_btn("sub_dur_1"), callback_data="dur:1"),
                InlineKeyboardButton(text=get_sub_btn("sub_dur_3"), callback_data="dur:3"),
            ]
        ]
    )


def build_main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=get_btn("btn_buy")), KeyboardButton(text=get_btn("btn_wallet"))],
            [KeyboardButton(text=get_btn("btn_account")), KeyboardButton(text=get_btn("btn_orders"))],
            [KeyboardButton(text=get_btn("btn_referral")), KeyboardButton(text=get_btn("btn_guide"))],
            [KeyboardButton(text=get_btn("btn_support"))],
        ],
        resize_keyboard=True,
    )


def feature_enabled(key):
    return get_setting(key, "1") == "1"


def get_all_admin_ids():
    with db() as c:
        rows = c.execute("SELECT user_id FROM admins").fetchall()
    return set(ENV_ADMIN_IDS) | {r[0] for r in rows}


def is_admin(user_id):
    return user_id in get_all_admin_ids()


def ensure_user(user, referrer_id=None):
    with db() as c:
        existing = c.execute(
            "SELECT user_id, referrer_id FROM users WHERE user_id=?",
            (user.id,),
        ).fetchone()
        if not existing:
            valid_ref = referrer_id if (referrer_id and referrer_id != user.id) else None
            c.execute(
                "INSERT INTO users(user_id, username, first_name, balance, referrer_id, is_blocked, created_at) VALUES(?,?,?,0,?,0,?)",
                (
                    user.id,
                    user.username or "",
                    user.first_name or "",
                    valid_ref,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            c.commit()
        else:
            c.execute(
                "UPDATE users SET username=?, first_name=? WHERE user_id=?",
                (user.username or "", user.first_name or "", user.id),
            )
            c.commit()


def is_blocked(user_id):
    if is_admin(user_id):
        return False
    with db() as c:
        row = c.execute("SELECT is_blocked FROM users WHERE user_id=?", (user_id,)).fetchone()
        return bool(row and row[0] == 1)


def get_balance(user_id):
    with db() as c:
        row = c.execute("SELECT balance FROM users WHERE user_id=?", (user_id,)).fetchone()
        return int(row[0]) if row else 0


def add_balance(user_id, delta, tx_type, description):
    with db() as c:
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (delta, user_id))
        c.execute(
            "INSERT INTO transactions(user_id, amount, tx_type, description, created_at) VALUES(?,?,?,?,?)",
            (user_id, delta, tx_type, description, datetime.now(timezone.utc).isoformat()),
        )
        c.commit()


class UserFlow(StatesGroup):
    waiting_discount = State()
    waiting_receipt = State()
    waiting_topup_amount = State()
    waiting_topup_receipt = State()


class AdminFlow(StatesGroup):
    waiting_card = State()
    waiting_link = State()
    waiting_reject_reason = State()
    waiting_add_pkg = State()
    waiting_edit_pkg = State()
    waiting_discount_create = State()
    waiting_discount_edit = State()
    waiting_ref_percent = State()
    waiting_user_lookup = State()
    waiting_user_bal_delta = State()
    waiting_broadcast = State()
    waiting_custom_text = State()
    waiting_add_admin = State()


admin_main_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🛍 مدیریت سرویس‌ها و تعرفه‌ها", callback_data="adm:pkgs")],
        [InlineKeyboardButton(text="⚙️ روشن و خاموش کردن امکانات", callback_data="adm:features")],
        [InlineKeyboardButton(text="💳 مدیریت پرداخت‌ها و شماره کارت", callback_data="adm:payments")],
        [InlineKeyboardButton(text="📦 مدیریت سفارش‌ها و تحویل لینک", callback_data="adm:orders")],
        [InlineKeyboardButton(text="👥 مدیریت کاربران", callback_data="adm:users"), InlineKeyboardButton(text="📋 لیست اعضای ربات", callback_data="adm:members:0")],
        [InlineKeyboardButton(text="💰 کیف پول و تراکنش‌ها", callback_data="adm:wallet")],
        [InlineKeyboardButton(text="🎁 کد تخفیف و زیرمجموعه‌گیری", callback_data="adm:promo")],
        [InlineKeyboardButton(text="📊 گزارش فروش و آمار", callback_data="adm:stats:day")],
        [InlineKeyboardButton(text="📢 پیام همگانی", callback_data="adm:broadcast")],
        [InlineKeyboardButton(text="🛠 تنظیمات عمومی و پشتیبان‌گیری", callback_data="adm:settings")],
        [InlineKeyboardButton(text="🔌 خاموش/روشن کردن کل ربات", callback_data="adm:shutdown")],
        [InlineKeyboardButton(text="🔐 مدیریت مدیران و سطح دسترسی", callback_data="adm:admins")],
    ]
)


def back_to_admin_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="↩️ بازگشت به پنل مدیریت", callback_data="adm:home")]]
    )


def admin_order_kb(order_id, status="pending"):
    if status in {"delivered", "rejected"}:
        label = "🔗 ارسال مجدد لینک" if status == "delivered" else "🔗 ارسال لینک اتصال"
        return InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=label, callback_data=f"link:{order_id}")]]
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔗 ارسال لینک اتصال", callback_data=f"link:{order_id}"),
                InlineKeyboardButton(text="❌ رد سفارش", callback_data=f"reject:{order_id}"),
            ]
        ]
    )


def calc_discount(code_raw, amount):
    code = (code_raw or "").strip().upper()
    if not code:
        return None, 0, "کد تخفیف وارد نشده است."
    with db() as c:
        row = c.execute(
            "SELECT code, discount_type, value, is_active FROM discounts WHERE UPPER(code)=?",
            (code,),
        ).fetchone()
    if not row or row[3] != 1:
        return None, 0, "کد تخفیف معتبر یا فعال نیست."
    d_code, d_type, val, _ = row
    disc = int(amount * val / 100) if d_type == "percent" else int(val)
    disc = max(0, min(disc, amount))
    return d_code, disc, f"کد تخفیف {d_code} اعمال شد ({disc:,} تومان تخفیف)."


def build_stats_report(period: str = "day") -> tuple[str, dict]:
    now = datetime.now(timezone.utc)
    period_map = {
        "day": ("روزانه (۲۴ ساعت اخیر)", now - timedelta(days=1)),
        "week": ("هفتگی (۷ روز اخیر)", now - timedelta(days=7)),
        "month": ("ماهانه (۳۰ روز اخیر)", now - timedelta(days=30)),
    }
    period_label, period_start = period_map.get(period, period_map["day"])

    reset_raw = get_setting("stats_reset_at", "").strip()
    effective_start = period_start
    if reset_raw:
        try:
            reset_dt = datetime.fromisoformat(reset_raw)
            if reset_dt.tzinfo is None:
                reset_dt = reset_dt.replace(tzinfo=timezone.utc)
            if reset_dt > effective_start:
                effective_start = reset_dt
        except ValueError:
            pass

    start_iso = effective_start.isoformat()
    with db() as c:
        new_users = c.execute(
            "SELECT COUNT(*) FROM users WHERE created_at >= ?",
            (start_iso,),
        ).fetchone()[0]
        total_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        ord_cnt = c.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at >= ?",
            (start_iso,),
        ).fetchone()[0]
        del_cnt = c.execute(
            "SELECT COUNT(*) FROM orders WHERE status='delivered' AND created_at >= ?",
            (start_iso,),
        ).fetchone()[0]
        rev = c.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM orders WHERE status='delivered' AND created_at >= ?",
            (start_iso,),
        ).fetchone()[0]
        tot_bal = c.execute("SELECT COALESCE(SUM(balance), 0) FROM users").fetchone()[0]

    info = {
        "period": period,
        "period_label": period_label,
        "since": effective_start.strftime("%Y-%m-%d %H:%M UTC"),
        "new_users": new_users,
        "total_users": total_users,
        "ord_cnt": ord_cnt,
        "del_cnt": del_cnt,
        "rev": rev,
        "tot_bal": tot_bal,
    }

    text = (
        f"📊 <b>گزارش فروش و آمار — {period_label}</b>\n"
        f"🕒 مبدا محاسبه: <code>{info['since']}</code>\n\n"
        f"• کاربران جدید در بازه: <b>{new_users:,}</b> (کل: {total_users:,})\n"
        f"• سفارش‌های ثبت‌شده در بازه: <b>{ord_cnt:,}</b>\n"
        f"• سفارش‌های تحویل‌شده: <b>{del_cnt:,}</b>\n"
        f"• مجموع فروش تحویل‌شده: <b>{rev:,} تومان</b>\n"
        f"• مجموع موجودی کیف پول کاربران: <b>{tot_bal:,} تومان</b>"
    )
    return text, info


def build_stats_kb(period: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=("• روزانه •" if period == "day" else "روزانه"), callback_data="adm:stats:day"),
                InlineKeyboardButton(text=("• هفتگی •" if period == "week" else "هفتگی"), callback_data="adm:stats:week"),
                InlineKeyboardButton(text=("• ماهانه •" if period == "month" else "ماهانه"), callback_data="adm:stats:month"),
            ],
            [
                InlineKeyboardButton(text="💾 ذخیره گزارش", callback_data=f"stats:save:{period}"),
                InlineKeyboardButton(text="🔄 صفر کردن آمار", callback_data="stats:reset_ask"),
            ],
            [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
        ]
    )


async def order_alarm_watcher(bot: Bot):
    while True:
        try:
            await asyncio.sleep(60)
            if is_bot_shutdown():
                continue
            now = datetime.now(timezone.utc)
            with db() as c:
                pending_orders = c.execute(
                    "SELECT id, user_id, username, first_name, volume, duration_months, amount, created_at, last_reminded_at "
                    "FROM orders WHERE status='pending'"
                ).fetchall()

            for oid, uid, uname, fname, vol, dur, amt, created_str, reminded_str in pending_orders:
                try:
                    created_dt = datetime.fromisoformat(created_str)
                    if created_dt.tzinfo is None:
                        created_dt = created_dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    continue

                if (now - created_dt) < timedelta(minutes=15):
                    continue

                should_remind = False
                if not reminded_str:
                    should_remind = True
                else:
                    try:
                        rem_dt = datetime.fromisoformat(reminded_str)
                        if rem_dt.tzinfo is None:
                            rem_dt = rem_dt.replace(tzinfo=timezone.utc)
                        if (now - rem_dt) >= timedelta(minutes=5):
                            should_remind = True
                    except ValueError:
                        should_remind = True

                if should_remind:
                    elapsed_mins = int((now - created_dt).total_seconds() // 60)
                    dur_label = "یک ماهه" if dur == 1 else "سه ماهه"
                    alarm_text = (
                        f"🚨 <b>آلارم سفارش پاسخ‌داده‌نشده #{oid}</b>\n"
                        f"مدت انتظار: <b>{elapsed_mins} دقیقه</b> است و هنوز تعیین تکلیف نشده!\n"
                        f"کاربر: {fname or '-'} (@{uname or 'ندارد'} | <code>{uid}</code>)\n"
                        f"سرویس: {vol} گیگ ({dur_label}) — {amt:,} تومان"
                    )
                    for aid in get_all_admin_ids():
                        try:
                            await bot.send_message(aid, alarm_text, reply_markup=admin_order_kb(oid, "pending"))
                        except Exception:
                            pass
                    with db() as c:
                        c.execute(
                            "UPDATE orders SET last_reminded_at=? WHERE id=?",
                            (now.isoformat(), oid),
                        )
                        c.commit()
        except asyncio.CancelledError:
            break
        except Exception:
            pass


async def start(message: Message, state: FSMContext):
    await state.clear()
    ref_id = None
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_") and parts[1][4:].isdigit():
        ref_id = int(parts[1][4:])

    ensure_user(message.from_user, referrer_id=ref_id)
    if is_bot_shutdown() and not is_admin(message.from_user.id):
        await message.answer(get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"]))
        return

    if is_blocked(message.from_user.id):
        await message.answer("حساب شما در ربات مسدود شده است.")
        return

    await message.answer(
        get_setting("txt_start", DEFAULT_TEXTS["txt_start"]),
        reply_markup=build_main_kb(),
    )


async def cancel_cmd(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("عملیات جاری لغو شد.", reply_markup=build_main_kb())


async def buy_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    ensure_user(message.from_user)
    if not feature_enabled("feat_buy"):
        await message.answer("امکان خرید سرویس در حال حاضر غیرفعال است.")
        return

    prompt = get_setting("txt_duration_prompt", DEFAULT_TEXTS["txt_duration_prompt"])
    await message.answer(prompt, reply_markup=build_duration_kb())


async def choose_duration(call: CallbackQuery, state: FSMContext):
    if is_blocked(call.from_user.id):
        await call.answer("حساب مسدود است.", show_alert=True)
        return
    if not feature_enabled("feat_buy"):
        await call.answer("خرید سرویس غیرفعال است.", show_alert=True)
        return

    months = int(call.data.split(":")[1])
    with db() as c:
        pkgs = c.execute(
            "SELECT id, volume, price FROM packages WHERE is_active=1 AND duration_months=? ORDER BY volume ASC",
            (months,),
        ).fetchall()

    if not pkgs:
        await call.answer("برای این مدت‌زمان سرویسی ثبت نشده است.", show_alert=True)
        return

    rows = []
    row = []
    for pid, vol, price in pkgs:
        row.append(
            InlineKeyboardButton(
                text=f"{vol} گیگ | {price:,} تومان",
                callback_data=f"pkg:{pid}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text=get_sub_btn("sub_dur_back"), callback_data="dur:back")])

    header = get_setting("txt_buy_header", DEFAULT_TEXTS["txt_buy_header"])
    dur_label = "یک ماهه" if months == 1 else "سه ماهه"
    await call.message.edit_text(
        f"{header}\nمدت‌زمان انتخابی: <b>{dur_label}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await call.answer()


async def duration_back(call: CallbackQuery):
    prompt = get_setting("txt_duration_prompt", DEFAULT_TEXTS["txt_duration_prompt"])
    await call.message.edit_text(prompt, reply_markup=build_duration_kb())
    await call.answer()


async def choose_package(call: CallbackQuery, state: FSMContext):
    if is_blocked(call.from_user.id):
        await call.answer("حساب مسدود است.", show_alert=True)
        return
    if not feature_enabled("feat_buy"):
        await call.answer("خرید سرویس غیرفعال است.", show_alert=True)
        return

    raw_id = call.data.split(":")[1]
    if not raw_id.isdigit():
        await call.answer()
        return

    pid = int(raw_id)
    with db() as c:
        pkg = c.execute(
            "SELECT id, volume, price, duration_months, is_active FROM packages WHERE id=?",
            (pid,),
        ).fetchone()
    if not pkg or pkg[4] != 1:
        await call.answer("این سرویس دیگر موجود نیست.", show_alert=True)
        return

    await state.update_data(
        pkg_id=pkg[0],
        volume=pkg[1],
        orig_amount=pkg[2],
        duration_months=pkg[3],
        final_amount=pkg[2],
        discount_code=None,
        discount_amount=0,
    )
    await show_checkout_summary(call.message, state, user_id=call.from_user.id)
    await call.answer()


async def show_checkout_summary(msg: Message, state: FSMContext, user_id: int | None = None):
    data = await state.get_data()
    vol = data["volume"]
    dur = data.get("duration_months", 1)
    dur_label = "یک ماهه" if dur == 1 else "سه ماهه"
    orig = data["orig_amount"]
    disc_amt = data.get("discount_amount", 0)
    final = max(0, orig - disc_amt)
    d_code = data.get("discount_code")
    target_uid = user_id or msg.chat.id
    bal = get_balance(target_uid)

    inv_header = get_setting("txt_invoice_header", DEFAULT_TEXTS["txt_invoice_header"])
    lines = [
        inv_header,
        f"حجم: {vol} گیگابایت",
        f"مدت‌زمان: {dur_label}",
        f"مبلغ اصلی: {orig:,} تومان",
    ]
    if d_code:
        lines.append(f"کد تخفیف ({d_code}): -{disc_amt:,} تومان")
    lines += [
        f"مبلغ قابل پرداخت: <b>{final:,} تومان</b>",
        f"موجودی کیف پول شما: {bal:,} تومان",
        "",
        "روش پرداخت را انتخاب کنید:",
    ]

    btns = []
    if feature_enabled("feat_discount") and not d_code:
        btns.append([InlineKeyboardButton(text=get_sub_btn("sub_chk_disc"), callback_data="checkout:disc")])
    if feature_enabled("feat_wallet"):
        btns.append([InlineKeyboardButton(text=get_sub_btn("sub_chk_wallet"), callback_data="checkout:wallet")])
    if feature_enabled("feat_card_pay"):
        btns.append([InlineKeyboardButton(text=get_sub_btn("sub_chk_card"), callback_data="checkout:card")])

    if not btns:
        await msg.answer("در حال حاضر هیچ روش پرداخت فعالی برای این سفارش در دسترس نیست.")
        return

    await msg.answer("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))


async def checkout_callback(call: CallbackQuery, state: FSMContext, bot: Bot):
    action = call.data.split(":")[1]
    data = await state.get_data()
    if not data or "volume" not in data:
        await call.answer("اطلاعات سفارش منقضی شده؛ دوباره سرویس را انتخاب کنید.", show_alert=True)
        return

    if action == "disc":
        if not feature_enabled("feat_discount"):
            await call.answer("کد تخفیف غیرفعال است.", show_alert=True)
            return
        await state.set_state(UserFlow.waiting_discount)
        await call.message.answer("کد تخفیف خود را ارسال کنید (یا /cancel برای لغو):")
        await call.answer()
        return

    final = max(0, data["orig_amount"] - data.get("discount_amount", 0))
    user = call.from_user
    ensure_user(user)

    if action == "wallet":
        if not feature_enabled("feat_wallet"):
            await call.answer("کیف پول غیرفعال است.", show_alert=True)
            return
        bal = get_balance(user.id)
        if bal < final:
            await call.answer(
                f"موجودی کیف پول شما ({bal:,} تومان) برای پرداخت {final:,} تومان کافی نیست.",
                show_alert=True,
            )
            return

        with db() as c:
            cur = c.execute(
                """INSERT INTO orders(user_id, username, first_name, package_id, volume, duration_months, amount,
                                   discount_code, discount_amount, pay_method, status, created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,'pending',?)""",
                (
                    user.id,
                    user.username or "",
                    user.first_name or "",
                    data["pkg_id"],
                    data["volume"],
                    data.get("duration_months", 1),
                    final,
                    data.get("discount_code"),
                    data.get("discount_amount", 0),
                    "wallet",
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            order_id = cur.lastrowid
            c.commit()

        add_balance(user.id, -final, "order_pay", f"پرداخت سفارش #{order_id}")
        rem_bal = get_balance(user.id)
        await state.clear()
        await call.message.answer(
            f"✅ پرداخت از طریق کیف پول با موفقیت انجام شد و مبلغ <b>{final:,} تومان</b> از شارژ شما کسر گردید.\n"
            f"شماره سفارش: <b>#{order_id}</b>\n"
            f"موجودی باقیمانده کیف پول: <b>{rem_bal:,} تومان</b>\n\n"
            "لینک اتصال پس از بررسی و تایید مدیر برای شما ارسال می‌شود.",
            reply_markup=build_main_kb(),
        )
        await notify_admins_order(
            bot,
            user,
            order_id,
            data["volume"],
            data.get("duration_months", 1),
            final,
            "کیف پول (کسر خودکار)",
            None,
        )
        await call.answer()
        return

    if action == "card":
        if not feature_enabled("feat_card_pay"):
            await call.answer("پرداخت کارت‌به‌کارت غیرفعال است.", show_alert=True)
            return
        card = get_setting("bank_details", "")
        if not card:
            await call.message.answer("اطلاعات کارت هنوز توسط مدیر تنظیم نشده است.")
            await call.answer()
            return
        await state.set_state(UserFlow.waiting_receipt)
        await call.message.answer(
            f"💳 اطلاعات واریز برای سفارش ({final:,} تومان):\n<code>{card}</code>\n\n"
            "لطفاً عکس رسید پرداخت را همین‌جا ارسال کنید (یا /cancel برای لغو):"
        )
        await call.answer()


async def apply_discount_msg(message: Message, state: FSMContext):
    data = await state.get_data()
    orig = data.get("orig_amount", 0)
    d_code, disc_amt, msg_text = calc_discount(message.text, orig)
    if not d_code:
        await message.answer(f"{msg_text}\nکد دیگری وارد کنید یا /cancel بزنید.")
        return
    await state.update_data(discount_code=d_code, discount_amount=disc_amt)
    await state.set_state(None)
    await message.answer(f"✅ {msg_text}")
    await show_checkout_summary(message, state, user_id=message.from_user.id)


async def receive_receipt(message: Message, state: FSMContext, bot: Bot):
    if not message.photo:
        await message.answer("لطفاً تصویر رسید را به‌صورت عکس ارسال کنید یا /cancel بزنید.")
        return
    data = await state.get_data()
    final = max(0, data["orig_amount"] - data.get("discount_amount", 0))
    user = message.from_user
    file_id = message.photo[-1].file_id

    with db() as c:
        cur = c.execute(
            """INSERT INTO orders(user_id, username, first_name, package_id, volume, duration_months, amount,
                               discount_code, discount_amount, pay_method, receipt_file_id, status, created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,'pending',?)""",
            (
                user.id,
                user.username or "",
                user.first_name or "",
                data["pkg_id"],
                data["volume"],
                data.get("duration_months", 1),
                final,
                data.get("discount_code"),
                data.get("discount_amount", 0),
                "card",
                file_id,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        order_id = cur.lastrowid
        c.commit()

    await state.clear()
    await message.answer(
        f"✅ رسید سفارش <b>#{order_id}</b> ثبت شد. پس از بررسی پرداخت، لینک اتصال ارسال می‌شود.",
        reply_markup=build_main_kb(),
    )
    await notify_admins_order(bot, user, order_id, data["volume"], data.get("duration_months", 1), final, "کارت‌به‌کارت", file_id)


async def notify_admins_order(bot: Bot, user, order_id, volume, duration_months, amount, pay_label, photo_id):
    dur_label = "یک ماهه" if duration_months == 1 else "سه ماهه"
    caption = (
        f"🛒 <b>سفارش جدید #{order_id}</b>\n"
        f"کاربر: {user.full_name} (<code>{user.id}</code>)\n"
        f"نام کاربری: @{user.username or 'ندارد'}\n"
        f"حجم: {volume} گیگابایت ({dur_label})\n"
        f"مبلغ: {amount:,} تومان\n"
        f"روش پرداخت: {pay_label}\n"
        f"وضعیت: {STATUS_LABELS['pending']}\n\n"
        "برای تحویل سرویس، روی «🔗 ارسال لینک اتصال» بزنید و لینک را بفرستید."
    )
    for aid in get_all_admin_ids():
        try:
            if photo_id:
                await bot.send_photo(aid, photo_id, caption=caption, reply_markup=admin_order_kb(order_id, "pending"))
            else:
                await bot.send_message(aid, caption, reply_markup=admin_order_kb(order_id, "pending"))
        except Exception:
            pass


async def wallet_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    ensure_user(message.from_user)
    if not feature_enabled("feat_wallet"):
        await message.answer("کیف پول در حال حاضر غیرفعال است.")
        return

    bal = get_balance(message.from_user.id)
    with db() as c:
        txs = c.execute(
            "SELECT amount, tx_type, description, created_at FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 5",
            (message.from_user.id,),
        ).fetchall()

    header = get_setting("txt_wallet_header", DEFAULT_TEXTS["txt_wallet_header"])
    lines = [
        header,
        f"موجودی فعلی: <b>{bal:,} تومان</b>",
        "",
        "آخرین تراکنش‌ها:",
    ]
    if not txs:
        lines.append("• تراکنشی ثبت نشده است.")
    else:
        for amt, _, desc, _ in txs:
            sign = "+" if amt >= 0 else ""
            lines.append(f"• {sign}{amt:,} تومان — {desc or 'تراکنش'}")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=get_sub_btn("sub_wallet_topup"), callback_data="wallet:topup")]]
    )
    await message.answer("\n".join(lines), reply_markup=kb)


async def wallet_topup_start(call: CallbackQuery, state: FSMContext):
    if not feature_enabled("feat_wallet") or not feature_enabled("feat_card_pay"):
        await call.answer("امکان شارژ در حال حاضر غیرفعال است.", show_alert=True)
        return
    card = get_setting("bank_details", "")
    if not card:
        await call.answer("اطلاعات کارت تنظیم نشده است.", show_alert=True)
        return
    await state.set_state(UserFlow.waiting_topup_amount)
    await call.message.answer("مبلغ شارژ موردنظر را به تومان (فقط عدد) وارد کنید یا /cancel بزنید:")
    await call.answer()


async def wallet_topup_amount(message: Message, state: FSMContext):
    raw = (message.text or "").replace(",", "").strip()
    if not raw.isdigit() or int(raw) < 1000:
        await message.answer("لطفاً مبلغ معتبر به تومان (حداقل ۱۰۰۰) وارد کنید:")
        return
    amount = int(raw)
    await state.update_data(topup_amount=amount)
    await state.set_state(UserFlow.waiting_topup_receipt)
    card = get_setting("bank_details", "")
    await message.answer(
        f"مبلغ <b>{amount:,} تومان</b> را به حساب زیر واریز و عکس رسید را ارسال کنید:\n\n<code>{card}</code>"
    )


async def wallet_topup_receipt(message: Message, state: FSMContext, bot: Bot):
    if not message.photo:
        await message.answer("لطفاً عکس رسید را ارسال کنید یا /cancel بزنید.")
        return
    data = await state.get_data()
    amount = data["topup_amount"]
    user = message.from_user
    await state.clear()
    await message.answer("✅ درخواست شارژ و رسید شما برای مدیر ارسال شد.", reply_markup=build_main_kb())

    for aid in get_all_admin_ids():
        try:
            await bot.send_photo(
                aid,
                message.photo[-1].file_id,
                caption=(
                    f"💳 <b>درخواست شارژ کیف پول</b>\n"
                    f"کاربر: {user.full_name} (<code>{user.id}</code>)\n"
                    f"مبلغ: <b>{amount:,} تومان</b>\n"
                    f"برای شارژ از پنل مدیریت -> کیف پول و تراکنش‌ها اقدام کنید."
                ),
            )
        except Exception:
            pass


async def user_orders_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    ensure_user(message.from_user)
    with db() as c:
        rows = c.execute(
            """SELECT id, volume, duration_months, amount, status, connection_link, reject_reason
               FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10""",
            (message.from_user.id,),
        ).fetchall()

    if not rows:
        await message.answer("هنوز سفارشی ثبت نکرده‌اید.")
        return

    header = get_setting("txt_orders_header", DEFAULT_TEXTS["txt_orders_header"])
    blocks = [f"{header}\n"]
    for oid, vol, dur, amt, status, link, reason in rows:
        dur_label = "۱ ماهه" if dur == 1 else "۳ ماهه"
        line = f"• سفارش <b>#{oid}</b> — {vol} گیگ ({dur_label}) | {amt:,} تومان\n  وضعیت: {STATUS_LABELS.get(status, status)}"
        if status == "delivered" and link:
            line += f"\n  🔗 لینک اتصال: <code>{link}</code>"
        elif status == "rejected" and reason:
            line += f"\n  📝 دلیل: {reason}"
        blocks.append(line)

    await message.answer("\n\n".join(blocks))


async def referral_menu(message: Message, state: FSMContext, bot: Bot):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    ensure_user(message.from_user)
    if not feature_enabled("feat_referral"):
        await message.answer("سیستم زیرمجموعه‌گیری در حال حاضر غیرفعال است.")
        return

    me = await bot.get_me()
    ref_pct = get_setting("referral_percent", "10")
    with db() as c:
        ref_count = c.execute(
            "SELECT COUNT(*) FROM users WHERE referrer_id=?",
            (message.from_user.id,),
        ).fetchone()[0]

    header = get_setting("txt_referral_header", DEFAULT_TEXTS["txt_referral_header"])
    link = f"https://t.me/{me.username}?start=ref_{message.from_user.id}"
    await message.answer(
        f"{header}\n\n"
        f"درصد پورسانت کیف پول از خرید دوستان: <b>{ref_pct}%</b>\n"
        f"تعداد دعوت‌شده‌ها: <b>{ref_count}</b>\n\n"
        f"لینک دعوت شما:\n<code>{link}</code>"
    )


async def account_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    ensure_user(message.from_user)
    bal = get_balance(message.from_user.id)
    header = get_setting("txt_account_header", DEFAULT_TEXTS["txt_account_header"])
    await message.answer(
        f"{header}\n"
        f"نام: {message.from_user.full_name}\n"
        f"شناسه عددی: <code>{message.from_user.id}</code>\n"
        f"موجودی کیف پول: <b>{bal:,} تومان</b>"
    )


async def guide_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    await message.answer(get_setting("guide_text", DEFAULT_TEXTS["guide_text"]))


async def support_menu(message: Message, state: FSMContext):
    if is_blocked(message.from_user.id):
        return
    await state.clear()
    await message.answer(get_setting("support_text", DEFAULT_TEXTS["support_text"]))


async def dynamic_main_menu_router(message: Message, state: FSMContext, bot: Bot):
    txt = (message.text or "").strip()
    if txt == get_btn("btn_buy"):
        await buy_menu(message, state)
    elif txt == get_btn("btn_wallet"):
        await wallet_menu(message, state)
    elif txt == get_btn("btn_account"):
        await account_menu(message, state)
    elif txt == get_btn("btn_orders"):
        await user_orders_menu(message, state)
    elif txt == get_btn("btn_referral"):
        await referral_menu(message, state, bot)
    elif txt == get_btn("btn_guide"):
        await guide_menu(message, state)
    elif txt == get_btn("btn_support"):
        await support_menu(message, state)


# ------------------ پنل مدیریت ------------------ #

async def render_admin_packages(message: Message, edit: bool = True):
    with db() as c:
        pkgs = c.execute(
            "SELECT id, volume, price, duration_months, is_active FROM packages ORDER BY duration_months ASC, volume ASC"
        ).fetchall()
    lines = ["🛍 <b>مدیریت سرویس‌ها و تعرفه‌ها</b>\n"]
    kb_rows = []
    if not pkgs:
        lines.append("هنوز سرویسی ثبت نشده است. با دکمه زیر سرویس اضافه کنید.")
    for pid, vol, price, dur, active in pkgs:
        st = "فعال" if active else "غیرفعال"
        dur_label = "۱ ماهه" if dur == 1 else "۳ ماهه"
        lines.append(f"• #{pid} — {vol} گیگ ({dur_label}) | {price:,} تومان ({st})")
        kb_rows.append([
            InlineKeyboardButton(text=f"✏️ ویرایش #{pid}", callback_data=f"apkg:edit:{pid}"),
            InlineKeyboardButton(text=f"🗑 حذف #{pid}", callback_data=f"apkg:del:{pid}"),
        ])
    kb_rows.append([InlineKeyboardButton(text="➕ افزودن سرویس جدید", callback_data="apkg:add")])
    kb_rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")])
    kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
    text = "\n".join(lines)
    if edit:
        await message.edit_text(text, reply_markup=kb)
    else:
        await message.answer(text, reply_markup=kb)


async def render_promo_menu(message: Message, edit: bool = True):
    ref_pct = get_setting("referral_percent", "10")
    with db() as c:
        codes = c.execute("SELECT code, discount_type, value, is_active FROM discounts ORDER BY code ASC").fetchall()
    lines = [
        "🎁 <b>کد تخفیف و زیرمجموعه‌گیری</b>",
        f"پورسانت زیرمجموعه: <b>{ref_pct}%</b>",
        "",
        "کدهای تخفیف:",
    ]
    kb_rows = []
    if not codes:
        lines.append("• کدی ثبت نشده است.")
    else:
        for code, dtype, val, act in codes:
            unit = "%" if dtype == "percent" else " تومان"
            st = "فعال" if act else "غیرفعال"
            lines.append(f"• <code>{code}</code>: {val}{unit} ({st})")
            kb_rows.append([
                InlineKeyboardButton(text=f"✏️ ویرایش {code}", callback_data=f"disc:edit:{code}"),
                InlineKeyboardButton(text=f"🗑 حذف {code}", callback_data=f"disc:del:{code}"),
            ])
    kb_rows.append([InlineKeyboardButton(text="➕ افزودن کد تخفیف", callback_data="promo:add_disc")])
    kb_rows.append([InlineKeyboardButton(text="⚙️ تنظیم درصد زیرمجموعه", callback_data="promo:set_ref")])
    kb_rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")])
    text = "\n".join(lines)
    kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
    if edit:
        await message.edit_text(text, reply_markup=kb)
    else:
        await message.answer(text, reply_markup=kb)


async def render_members_page(message: Message, page: int = 0, edit: bool = True):
    page = max(0, page)
    per_page = 12
    offset = page * per_page
    with db() as c:
        total = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        rows = c.execute(
            "SELECT user_id, first_name, username, balance, is_blocked FROM users ORDER BY user_id DESC LIMIT ? OFFSET ?",
            (per_page, offset),
        ).fetchall()

    total_pages = max(1, (total + per_page - 1) // per_page)
    lines = [
        f"📋 <b>لیست اعضای ربات</b> (کل: <b>{total:,}</b> | صفحه {page + 1} از {total_pages})\n"
    ]
    if not rows:
        lines.append("هیچ عضوی یافت نشد.")
    else:
        for uid, fname, uname, bal, blocked in rows:
            st = "⛔️ مسدود" if blocked else "✅ آزاد"
            u_str = f"@{uname}" if uname else "بدون یوزرنیم"
            lines.append(f"• <code>{uid}</code> | {fname or '-'} ({u_str}) | {bal:,} ت | {st}")

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ قبلی", callback_data=f"adm:members:{page - 1}"))
    if (offset + per_page) < total:
        nav_row.append(InlineKeyboardButton(text="بعدی ➡️", callback_data=f"adm:members:{page + 1}"))

    kb_rows = []
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append([InlineKeyboardButton(text="↩️ بازگشت به پنل مدیریت", callback_data="adm:home")])
    kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
    text = "\n".join(lines)
    if edit:
        await message.edit_text(text, reply_markup=kb)
    else:
        await message.answer(text, reply_markup=kb)


async def render_shutdown_menu(message: Message, edit: bool = True):
    shutdown = is_bot_shutdown()
    status_txt = "⛔️ خاموش (مسدود برای کاربران عادی)" if shutdown else "✅ روشن (فعال برای همه)"
    msg_txt = get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"])
    toggle_label = "✅ روشن کردن کل ربات" if shutdown else "⛔️ خاموش کردن کل ربات"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=toggle_label, callback_data="shutdown:toggle")],
            [InlineKeyboardButton(text="✏️ ویرایش پیغام خاموشی", callback_data="edittxt:shutdown_message")],
            [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
        ]
    )
    text = (
        f"🔌 <b>مدیریت خاموش/روشن کردن کامل ربات</b>\n\n"
        f"وضعیت فعلی: <b>{status_txt}</b>\n\n"
        f"پیغام خاموشی فعلی:\n<code>{msg_txt}</code>"
    )
    if edit:
        await message.edit_text(text, reply_markup=kb)
    else:
        await message.answer(text, reply_markup=kb)


async def admin_panel(message: Message, state: FSMContext):
    await state.clear()
    if not is_admin(message.from_user.id):
        await message.answer("شما دسترسی مدیر ندارید.")
        return
    await message.answer("🛠 <b>پنل مدیریت Arnik Vpn</b>\nیک بخش را انتخاب کنید:", reply_markup=admin_main_kb)


async def admin_callback(call: CallbackQuery, state: FSMContext, bot: Bot):
    if not is_admin(call.from_user.id):
        await call.answer("دسترسی ندارید.", show_alert=True)
        return

    data = call.data

    if data == "adm:home":
        await state.clear()
        await call.message.edit_text("🛠 <b>پنل مدیریت Arnik Vpn</b>\nیک بخش را انتخاب کنید:", reply_markup=admin_main_kb)
        await call.answer()
        return

    if data == "adm:pkgs":
        await render_admin_packages(call.message, edit=True)
        await call.answer()
        return

    if data == "apkg:add":
        await state.set_state(AdminFlow.waiting_add_pkg)
        await call.message.answer(
            "حجم، قیمت و مدت (<code>1</code> برای یک ماهه یا <code>3</code> برای سه ماهه) را با فاصله وارد کنید:\n"
            "مثال یک ماهه: <code>30 140000 1</code>\n"
            "مثال سه ماهه: <code>100 390000 3</code>\n"
            "یا /cancel بزنید:"
        )
        await call.answer()
        return

    if data.startswith("apkg:edit:"):
        pid = int(data.split(":")[2])
        await state.update_data(edit_pkg_id=pid)
        await state.set_state(AdminFlow.waiting_edit_pkg)
        await call.message.answer(
            f"حجم جدید، قیمت جدید و مدت (<code>1</code> یا <code>3</code>) سرویس #{pid} را با فاصله وارد کنید:\n"
            f"مثال: <code>50 230000 1</code> یا /cancel بزنید:"
        )
        await call.answer()
        return

    if data.startswith("apkg:del:"):
        pid = int(data.split(":")[2])
        with db() as c:
            c.execute("DELETE FROM packages WHERE id=?", (pid,))
            c.commit()
        await render_admin_packages(call.message, edit=True)
        await call.answer("سرویس حذف شد.")
        return

    if data == "adm:features":
        rows = []
        for key, label in FEATURE_LABELS.items():
            enabled = feature_enabled(key)
            icon = "✅ روشن" if enabled else "⛔️ خاموش"
            rows.append([InlineKeyboardButton(text=f"{label}: {icon}", callback_data=f"feat:toggle:{key}")])
        rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")])
        await call.message.edit_text("⚙️ <b>روشن و خاموش کردن امکانات</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await call.answer()
        return

    if data.startswith("feat:toggle:"):
        key = data.split(":")[2]
        cur_val = "0" if feature_enabled(key) else "1"
        set_setting(key, cur_val)
        rows = []
        for k, label in FEATURE_LABELS.items():
            enabled = feature_enabled(k)
            icon = "✅ روشن" if enabled else "⛔️ خاموش"
            rows.append([InlineKeyboardButton(text=f"{label}: {icon}", callback_data=f"feat:toggle:{k}")])
        rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")])
        await call.message.edit_text("⚙️ <b>روشن و خاموش کردن امکانات</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await call.answer("وضعیت تغییر کرد.")
        return

    if data == "adm:shutdown":
        await render_shutdown_menu(call.message, edit=True)
        await call.answer()
        return

    if data == "shutdown:toggle":
        new_val = "0" if is_bot_shutdown() else "1"
        set_setting("bot_shutdown", new_val)
        await render_shutdown_menu(call.message, edit=True)
        await call.answer("ربات خاموش شد." if new_val == "1" else "ربات روشن شد.")
        return

    if data == "adm:payments":
        card = get_setting("bank_details", "تنظیم نشده")
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✏️ تنظیم/تغییر شماره کارت", callback_data="setcard")],
                [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
            ]
        )
        await call.message.edit_text(
            f"💳 <b>مدیریت پرداخت‌ها و شماره کارت</b>\n\nاطلاعات فعلی:\n<code>{card}</code>",
            reply_markup=kb,
        )
        await call.answer()
        return

    if data == "setcard":
        await state.set_state(AdminFlow.waiting_card)
        await call.message.answer("اطلاعات کارت یا حساب جدید را در یک پیام ارسال کنید یا /cancel بزنید:")
        await call.answer()
        return

    if data == "adm:orders":
        with db() as c:
            rows = c.execute(
                "SELECT id, user_id, volume, duration_months, amount, pay_method, status FROM orders ORDER BY id DESC LIMIT 10"
            ).fetchall()
        if not rows:
            await call.message.answer("سفارشی ثبت نشده است.", reply_markup=back_to_admin_kb())
        else:
            for oid, uid, vol, dur, amt, pm, status in rows:
                dur_label = "۱ ماهه" if dur == 1 else "۳ ماهه"
                await call.message.answer(
                    f"📦 سفارش <b>#{oid}</b> | کاربر: <code>{uid}</code>\n"
                    f"حجم: {vol} گیگ ({dur_label}) | مبلغ: {amt:,} تومان | روش: {pm}\n"
                    f"وضعیت: {STATUS_LABELS.get(status, status)}",
                    reply_markup=admin_order_kb(oid, status),
                )
            await call.message.answer("بازگشت به منو:", reply_markup=back_to_admin_kb())
        await call.answer()
        return

    if data.startswith("link:"):
        order_id = int(data.split(":")[1])
        with db() as c:
            row = c.execute("SELECT user_id FROM orders WHERE id=?", (order_id,)).fetchone()
        if not row:
            await call.message.answer("سفارش یافت نشد.")
        else:
            await state.update_data(order_id=order_id, customer_id=row[0])
            await state.set_state(AdminFlow.waiting_link)
            await call.message.answer(f"لینک اتصال سفارش #{order_id} را ارسال کنید یا /cancel بزنید:")
        await call.answer()
        return

    if data.startswith("reject:"):
        order_id = int(data.split(":")[1])
        with db() as c:
            row = c.execute("SELECT user_id FROM orders WHERE id=?", (order_id,)).fetchone()
        if not row:
            await call.message.answer("سفارش یافت نشد.")
        else:
            await state.update_data(order_id=order_id, customer_id=row[0])
            await state.set_state(AdminFlow.waiting_reject_reason)
            await call.message.answer(f"دلیل رد سفارش #{order_id} را بنویسید (یا کلمه <code>بدون توضیح</code> را بفرستید):")
        await call.answer()
        return

    if data == "adm:users":
        await state.set_state(AdminFlow.waiting_user_lookup)
        await call.message.answer("شناسه عددی کاربر تلگرام را ارسال کنید یا /cancel بزنید:", reply_markup=back_to_admin_kb())
        await call.answer()
        return

    if data.startswith("adm:members:"):
        page = int(data.split(":")[2])
        await render_members_page(call.message, page=page, edit=True)
        await call.answer()
        return

    if data.startswith("usr:block:"):
        uid = int(data.split(":")[2])
        with db() as c:
            cur = c.execute("SELECT is_blocked FROM users WHERE user_id=?", (uid,)).fetchone()
            new_val = 0 if (cur and cur[0] == 1) else 1
            c.execute("UPDATE users SET is_blocked=? WHERE user_id=?", (new_val, uid))
            c.commit()
        await call.answer("وضعیت مسدودی کاربر تغییر کرد.")
        await show_user_card(call.message, uid)
        return

    if data.startswith("usr:bal:"):
        uid = int(data.split(":")[2])
        await state.update_data(target_user_id=uid)
        await state.set_state(AdminFlow.waiting_user_bal_delta)
        await call.message.answer(
            f"مقدار تغییر موجودی برای کاربر <code>{uid}</code> را به تومان وارد کنید (مثلاً <code>50000</code> یا <code>-20000</code>):"
        )
        await call.answer()
        return

    if data == "adm:wallet":
        with db() as c:
            txs = c.execute(
                "SELECT id, user_id, amount, tx_type, description FROM transactions ORDER BY id DESC LIMIT 10"
            ).fetchall()
        lines = ["💰 <b>تراکنش‌های اخیر کیف پول</b>\n"]
        if not txs:
            lines.append("تراکنشی ثبت نشده است.")
        else:
            for tid, uid, amt, _, desc in txs:
                sign = "+" if amt >= 0 else ""
                lines.append(f"• #{tid} | کاربر <code>{uid}</code> | {sign}{amt:,} تومان ({desc or '-'})")
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="💳 شارژ/کسر موجودی کاربر", callback_data="adm:users")],
                [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
            ]
        )
        await call.message.edit_text("\n".join(lines), reply_markup=kb)
        await call.answer()
        return

    if data == "adm:promo":
        await render_promo_menu(call.message, edit=True)
        await call.answer()
        return

    if data == "promo:add_disc":
        await state.set_state(AdminFlow.waiting_discount_create)
        await call.message.answer(
            "کد، نوع (<code>percent</code> یا <code>fixed</code>) و مقدار را با فاصله وارد کنید:\n"
            "مثال درصدی: <code>OFF20 percent 20</code>\nمثال مبلغی: <code>SAVE10 fixed 10000</code>"
        )
        await call.answer()
        return

    if data.startswith("disc:edit:"):
        code = data.split(":", 2)[2].upper()
        await state.update_data(edit_discount_code=code)
        await state.set_state(AdminFlow.waiting_discount_edit)
        await call.message.answer(
            f"نوع جدید (<code>percent</code> یا <code>fixed</code>) و مقدار جدید کد <code>{code}</code> را با فاصله وارد کنید:\n"
            f"مثال: <code>percent 25</code> یا <code>fixed 15000</code>\nیا /cancel بزنید:"
        )
        await call.answer()
        return

    if data.startswith("disc:del:"):
        code = data.split(":", 2)[2].upper()
        with db() as c:
            c.execute("DELETE FROM discounts WHERE UPPER(code)=?", (code,))
            c.commit()
        await render_promo_menu(call.message, edit=True)
        await call.answer(f"کد {code} حذف شد.")
        return

    if data == "promo:set_ref":
        await state.set_state(AdminFlow.waiting_ref_percent)
        await call.message.answer("درصد پورسانت زیرمجموعه را وارد کنید (مثال: <code>10</code>):")
        await call.answer()
        return

    if data.startswith("adm:stats:"):
        period = data.split(":")[2]
        text, _ = build_stats_report(period)
        await call.message.edit_text(text, reply_markup=build_stats_kb(period))
        await call.answer()
        return

    if data.startswith("stats:save:"):
        period = data.split(":")[2]
        _, info = build_stats_report(period)
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        content = (
            f"گزارش فروش و آمار ({info['period_label']})\n"
            f"زمان ثبت گزارش: {now_str}\n"
            f"مبدا محاسبه: {info['since']}\n"
            f"کاربران جدید در بازه: {info['new_users']}\n"
            f"کل کاربران: {info['total_users']}\n"
            f"تعداد سفارش‌ها در بازه: {info['ord_cnt']}\n"
            f"سفارش‌های تحویل‌شده: {info['del_cnt']}\n"
            f"مجموع فروش تحویل‌شده: {info['rev']} تومان\n"
            f"مجموع موجودی کیف پول کاربران: {info['tot_bal']} تومان\n"
        )
        fname = f"sales_report_{period}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.txt"
        await call.message.answer_document(
            BufferedInputFile(content.encode("utf-8"), filename=fname),
            caption=f"💾 گزارش {info['period_label']} ذخیره و ارسال شد.",
        )
        await call.answer("گزارش ذخیره شد.")
        return

    if data == "stats:reset_ask":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ بله، ذخیره و صفر کن", callback_data="stats:reset_confirm"),
                    InlineKeyboardButton(text="❌ انصراف", callback_data="adm:stats:day"),
                ]
            ]
        )
        await call.message.edit_text(
            "⚠️ با صفر کردن آمار، ابتدا یک فایل پشتیبان از آمار فعلی ارسال می‌شود و سپس شمارش گزارش‌ها از لحظه فعلی صفر خواهد شد. ادامه می‌دهید؟",
            reply_markup=kb,
        )
        await call.answer()
        return

    if data == "stats:reset_confirm":
        _, info = build_stats_report("month")
        now = datetime.now(timezone.utc)
        content = (
            f"بکاپ آمار پیش از صفر شدن\n"
            f"زمان صفر شدن: {now.strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
            f"مبدا قبلی: {info['since']}\n"
            f"کاربران جدید ثبت‌شده از مبدا: {info['new_users']}\n"
            f"کل کاربران: {info['total_users']}\n"
            f"کل سفارش‌ها از مبدا: {info['ord_cnt']}\n"
            f"سفارش‌های تحویل‌شده: {info['del_cnt']}\n"
            f"مجموع فروش تحویل‌شده: {info['rev']} تومان\n"
            f"مجموع موجودی کیف پول کاربران: {info['tot_bal']} تومان\n"
        )
        fname = f"stats_backup_before_reset_{now.strftime('%Y%m%d_%H%M')}.txt"
        await call.message.answer_document(
            BufferedInputFile(content.encode("utf-8"), filename=fname),
            caption="💾 بکاپ آمار پیش از صفر شدن",
        )
        set_setting("stats_reset_at", now.isoformat())
        text, _ = build_stats_report("day")
        await call.message.answer(f"🔄 آمار با موفقیت صفر شد.\n\n{text}", reply_markup=build_stats_kb("day"))
        await call.answer("آمار صفر شد.")
        return

    if data == "adm:broadcast":
        await state.set_state(AdminFlow.waiting_broadcast)
        await call.message.answer("متن پیام همگانی را ارسال کنید تا برای کاربران فرستاده شود یا /cancel بزنید:")
        await call.answer()
        return

    if data == "adm:settings":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📝 ویرایش متن‌ها و عنوان‌ها", callback_data="set:texts")],
                [InlineKeyboardButton(text="🎛 ویرایش متن کلیدهای منو", callback_data="set:btns")],
                [InlineKeyboardButton(text="🔘 ویرایش عنوان دکمه‌های زیرمنو", callback_data="set:subbtns")],
                [InlineKeyboardButton(text="💾 دریافت بکاپ دیتابیس", callback_data="set:backup")],
                [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
            ]
        )
        await call.message.edit_text("🛠 <b>تنظیمات عمومی و پشتیبان‌گیری</b>", reply_markup=kb)
        await call.answer()
        return

    if data == "set:texts":
        rows = [[InlineKeyboardButton(text=label, callback_data=f"edittxt:{key}")] for key, label in TEXT_LABELS.items()]
        rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:settings")])
        await call.message.edit_text(
            "📝 <b>ویرایش متن‌ها و عنوان‌های ربات</b>\nکدام بخش را می‌خواهید تغییر دهید؟",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()
        return

    if data == "set:btns":
        rows = [[InlineKeyboardButton(text=label, callback_data=f"edittxt:{key}")] for key, label in BUTTON_LABELS.items()]
        rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:settings")])
        await call.message.edit_text(
            "🎛 <b>ویرایش متن کلیدهای منو</b>\nعنوان کدام کلید را می‌خواهید تغییر دهید؟",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()
        return

    if data == "set:subbtns":
        rows = [[InlineKeyboardButton(text=label, callback_data=f"edittxt:{key}")] for key, label in SUB_BUTTON_LABELS.items()]
        rows.append([InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:settings")])
        await call.message.edit_text(
            "🔘 <b>ویرایش عنوان دکمه‌های زیرمنو</b>\nعنوان کدام دکمه زیرمنو را می‌خواهید تغییر دهید؟",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()
        return

    if data.startswith("edittxt:"):
        key = data.split(":", 1)[1]
        label = TEXT_LABELS.get(key) or BUTTON_LABELS.get(key) or SUB_BUTTON_LABELS.get(key)
        if not label:
            await call.answer()
            return
        default_val = DEFAULT_TEXTS.get(key) or DEFAULT_BUTTONS.get(key) or DEFAULT_SUB_BUTTONS.get(key, "")
        cur_text = get_setting(key, default_val)
        await state.update_data(edit_text_key=key)
        await state.set_state(AdminFlow.waiting_custom_text)
        await call.message.answer(
            f"✏️ در حال ویرایش: <b>{label}</b>\n\n"
            f"مقدار فعلی:\n<code>{cur_text}</code>\n\n"
            "مقدار جدید را ارسال کنید یا /cancel بزنید:"
        )
        await call.answer()
        return

    if data == "set:backup":
        try:
            with open(DB_PATH, "rb") as f:
                raw_bytes = f.read()
            fname = f"backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.sqlite3"
            await call.message.answer_document(BufferedInputFile(raw_bytes, filename=fname), caption="💾 فایل پشتیبان دیتابیس")
        except Exception as e:
            await call.message.answer(f"خطا در تهیه بکاپ: {e}")
        await call.answer()
        return

    if data == "adm:admins":
        all_ids = sorted(get_all_admin_ids())
        id_lines = "\n".join(f"• <code>{aid}</code>" for aid in all_ids) or "هیچ مدیری ثبت نشده"
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="➕ افزودن مدیر جدید", callback_data="adm:add_admin")],
                [InlineKeyboardButton(text="↩️ بازگشت", callback_data="adm:home")],
            ]
        )
        await call.message.edit_text(f"🔐 <b>مدیریت مدیران و سطح دسترسی</b>\n\nمدیران فعلی:\n{id_lines}", reply_markup=kb)
        await call.answer()
        return

    if data == "adm:add_admin":
        await state.set_state(AdminFlow.waiting_add_admin)
        await call.message.answer("شناسه عددی تلگرام مدیر جدید را ارسال کنید:")
        await call.answer()
        return

    await call.answer()


async def show_user_card(message: Message, uid: int):
    with db() as c:
        row = c.execute(
            "SELECT user_id, username, first_name, balance, is_blocked FROM users WHERE user_id=?",
            (uid,),
        ).fetchone()
    if not row:
        await message.answer("کاربری با این شناسه یافت نشد.", reply_markup=back_to_admin_kb())
        return
    _, uname, fname, bal, blocked = row
    st_block = "مسدود" if blocked else "آزاد"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"🔄 تغییر وضعیت مسدودی ({st_block})", callback_data=f"usr:block:{uid}")],
            [InlineKeyboardButton(text="💰 شارژ / کسر موجودی", callback_data=f"usr:bal:{uid}")],
            [InlineKeyboardButton(text="↩️ بازگشت به پنل مدیریت", callback_data="adm:home")],
        ]
    )
    await message.answer(
        f"👤 <b>اطلاعات کاربر</b>\n"
        f"شناسه: <code>{uid}</code>\n"
        f"نام: {fname or '-'}\n"
        f"نام کاربری: @{uname or 'ندارد'}\n"
        f"موجودی کیف پول: <b>{bal:,} تومان</b>\n"
        f"وضعیت حساب: <b>{st_block}</b>",
        reply_markup=kb,
    )


async def admin_text_handler(message: Message, state: FSMContext, bot: Bot):
    if not is_admin(message.from_user.id):
        return
    cur_state = await state.get_state()
    txt = (message.text or "").strip()

    if cur_state == AdminFlow.waiting_card.state:
        set_setting("bank_details", txt)
        await state.clear()
        await message.answer("✅ اطلاعات حساب ذخیره شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_link.state:
        data = await state.get_data()
        oid, cid = data["order_id"], data["customer_id"]
        try:
            await bot.send_message(cid, f"✅ سفارش <b>#{oid}</b> تایید و تحویل شد.\n\n🔗 لینک اتصال:\n<code>{txt}</code>")
            with db() as c:
                ord_row = c.execute(
                    "SELECT user_id, amount, status FROM orders WHERE id=?",
                    (oid,),
                ).fetchone()
                c.execute(
                    "UPDATE orders SET status='delivered', connection_link=?, reject_reason=NULL, last_reminded_at=NULL WHERE id=?",
                    (txt, oid),
                )
                c.commit()

            if ord_row and ord_row[2] != "delivered" and feature_enabled("feat_referral"):
                pct = int(get_setting("referral_percent", "10") or "10")
                bonus = int(ord_row[1] * pct / 100)
                if bonus > 0:
                    with db() as c:
                        ref_row = c.execute("SELECT referrer_id FROM users WHERE user_id=?", (ord_row[0],)).fetchone()
                    if ref_row and ref_row[0]:
                        add_balance(ref_row[0], bonus, "referral", f"پورسانت زیرمجموعه سفارش #{oid}")

            await message.answer(f"✅ لینک سفارش #{oid} ارسال شد.", reply_markup=back_to_admin_kb())
            await state.clear()
        except Exception as e:
            await message.answer(f"خطا در ارسال لینک: {e}")
        return

    if cur_state == AdminFlow.waiting_reject_reason.state:
        data = await state.get_data()
        oid, cid = data["order_id"], data["customer_id"]
        reason = None if txt == "بدون توضیح" else txt
        with db() as c:
            c.execute(
                "UPDATE orders SET status='rejected', reject_reason=?, last_reminded_at=NULL WHERE id=?",
                (reason, oid),
            )
            c.commit()
        msg_u = f"❌ سفارش <b>#{oid}</b> رد شد." + (f"\nدلیل: {reason}" if reason else "")
        try:
            await bot.send_message(cid, msg_u)
        except Exception:
            pass
        await message.answer(f"❌ سفارش #{oid} رد شد.", reply_markup=back_to_admin_kb())
        await state.clear()
        return

    if cur_state == AdminFlow.waiting_add_pkg.state:
        parts = txt.split()
        if len(parts) not in {2, 3} or not parts[0].isdigit() or not parts[1].isdigit():
            await message.answer("فرمت صحیح: <code>حجم قیمت مدت(1 یا 3)</code> (مثال: <code>30 140000 1</code>)")
            return
        dur = int(parts[2]) if len(parts) == 3 and parts[2] in {"1", "3"} else 1
        with db() as c:
            c.execute(
                "INSERT INTO packages(volume, price, duration_months, is_active) VALUES(?, ?, ?, 1)",
                (int(parts[0]), int(parts[1]), dur),
            )
            c.commit()
        await state.clear()
        await message.answer("✅ سرویس جدید اضافه شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_edit_pkg.state:
        parts = txt.split()
        if len(parts) not in {2, 3} or not parts[0].isdigit() or not parts[1].isdigit():
            await message.answer("فرمت صحیح: <code>حجم قیمت مدت(1 یا 3)</code>")
            return
        dur = int(parts[2]) if len(parts) == 3 and parts[2] in {"1", "3"} else 1
        pid = (await state.get_data())["edit_pkg_id"]
        with db() as c:
            c.execute(
                "UPDATE packages SET volume=?, price=?, duration_months=? WHERE id=?",
                (int(parts[0]), int(parts[1]), dur, pid),
            )
            c.commit()
        await state.clear()
        await message.answer(f"✅ سرویس #{pid} ویرایش شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_discount_create.state:
        parts = txt.split()
        if len(parts) != 3 or parts[1] not in {"percent", "fixed"} or not parts[2].isdigit():
            await message.answer("فرمت نامعتبر است. مثال: <code>OFF15 percent 15</code>")
            return
        code = parts[0].upper()
        with db() as c:
            c.execute(
                "INSERT INTO discounts(code, discount_type, value, is_active) VALUES(?,?,?,1) "
                "ON CONFLICT(code) DO UPDATE SET discount_type=excluded.discount_type, value=excluded.value, is_active=1",
                (code, parts[1], int(parts[2])),
            )
            c.commit()
        await state.clear()
        await message.answer(f"✅ کد تخفیف <code>{code}</code> ذخیره شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_discount_edit.state:
        parts = txt.split()
        if len(parts) != 2 or parts[0] not in {"percent", "fixed"} or not parts[1].isdigit():
            await message.answer("فرمت نامعتبر است. مثال: <code>percent 25</code> یا <code>fixed 15000</code>")
            return
        code = (await state.get_data())["edit_discount_code"].upper()
        with db() as c:
            c.execute(
                "UPDATE discounts SET discount_type=?, value=?, is_active=1 WHERE UPPER(code)=?",
                (parts[0], int(parts[1]), code),
            )
            c.commit()
        await state.clear()
        await message.answer(f"✅ کد تخفیف <code>{code}</code> ویرایش شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_ref_percent.state:
        if not txt.isdigit() or int(txt) < 0 or int(txt) > 100:
            await message.answer("عدد بین ۰ تا ۱۰۰ وارد کنید:")
            return
        set_setting("referral_percent", txt)
        await state.clear()
        await message.answer(f"✅ درصد زیرمجموعه‌گیری روی {txt}% تنظیم شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_user_lookup.state:
        if not txt.isdigit():
            await message.answer("شناسه عددی وارد کنید:")
            return
        await state.clear()
        await show_user_card(message, int(txt))
        return

    if cur_state == AdminFlow.waiting_user_bal_delta.state:
        clean_num = txt.lstrip("-")
        if not txt or not clean_num.isdigit():
            await message.answer("عدد صحیح (مثبت یا منفی) وارد کنید:")
            return
        delta = int(txt)
        uid = (await state.get_data())["target_user_id"]
        add_balance(uid, delta, "admin_adjust", "تنظیم موجودی توسط مدیر")
        await state.clear()
        await message.answer("✅ موجودی کاربر به‌روزرسانی شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_broadcast.state:
        await state.clear()
        with db() as c:
            uids = [r[0] for r in c.execute("SELECT user_id FROM users WHERE is_blocked=0").fetchall()]
        sent = 0
        for uid in uids:
            try:
                await bot.send_message(uid, txt)
                sent += 1
            except Exception:
                pass
        await message.answer(f"📢 پیام همگانی برای {sent} کاربر ارسال شد.", reply_markup=back_to_admin_kb())
        return

    if cur_state == AdminFlow.waiting_custom_text.state:
        key = (await state.get_data()).get("edit_text_key")
        if key:
            set_setting(key, txt)
        await state.clear()
        if key == "shutdown_message":
            await render_shutdown_menu(message, edit=False)
            return
        kb = build_main_kb() if key in DEFAULT_BUTTONS else back_to_admin_kb()
        await message.answer("✅ متن جدید با موفقیت ذخیره شد.", reply_markup=kb)
        return

    if cur_state == AdminFlow.waiting_add_admin.state:
        if not txt.isdigit():
            await message.answer("شناسه عددی معتبر وارد کنید:")
            return
        with db() as c:
            c.execute("INSERT OR IGNORE INTO admins(user_id, added_at) VALUES(?,?)", (int(txt), datetime.now(timezone.utc).isoformat()))
            c.commit()
        await state.clear()
        await message.answer(f"✅ مدیر <code>{txt}</code> اضافه شد.", reply_markup=back_to_admin_kb())
        return


async def shutdown_guard_message(message: Message, state: FSMContext):
    if is_bot_shutdown() and not is_admin(message.from_user.id):
        await message.answer(get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"]))
        return True
    return False


async def shutdown_guard_callback(call: CallbackQuery):
    if is_bot_shutdown() and not is_admin(call.from_user.id):
        await call.answer(get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"]), show_alert=True)
        return True
    return False


async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")
    if not ENV_ADMIN_IDS:
        raise RuntimeError("ADMIN_IDS تنظیم نشده است.")
    db()

    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    @dp.message.outer_middleware()
    async def msg_shutdown_mw(handler, event: Message, data: dict):
        if event.from_user and is_bot_shutdown() and not is_admin(event.from_user.id):
            await event.answer(get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"]))
            return None
        return await handler(event, data)

    @dp.callback_query.outer_middleware()
    async def cb_shutdown_mw(handler, event: CallbackQuery, data: dict):
        if event.from_user and is_bot_shutdown() and not is_admin(event.from_user.id):
            await event.answer(get_setting("shutdown_message", DEFAULT_TEXTS["shutdown_message"]), show_alert=True)
            return None
        return await handler(event, data)

    dp.message.register(start, CommandStart())
    dp.message.register(cancel_cmd, Command("cancel"))
    dp.message.register(admin_panel, Command("admin"))

    dp.callback_query.register(
        admin_callback,
        F.data.startswith("adm:")
        | F.data.startswith("apkg:")
        | F.data.startswith("feat:")
        | F.data.startswith("usr:")
        | F.data.startswith("promo:")
        | F.data.startswith("disc:")
        | F.data.startswith("stats:")
        | F.data.startswith("shutdown:")
        | F.data.startswith("set:")
        | F.data.startswith("edittxt:")
        | F.data.startswith("link:")
        | F.data.startswith("reject:")
        | (F.data == "setcard"),
    )

    dp.callback_query.register(duration_back, F.data == "dur:back")
    dp.callback_query.register(choose_duration, F.data.startswith("dur:"))
    dp.callback_query.register(choose_package, F.data.startswith("pkg:"))
    dp.callback_query.register(checkout_callback, F.data.startswith("checkout:"))
    dp.callback_query.register(wallet_topup_start, F.data == "wallet:topup")

    dp.message.register(apply_discount_msg, UserFlow.waiting_discount)
    dp.message.register(wallet_topup_amount, UserFlow.waiting_topup_amount)
    dp.message.register(wallet_topup_receipt, UserFlow.waiting_topup_receipt)
    dp.message.register(receive_receipt, UserFlow.waiting_receipt)

    dp.message.register(
        admin_text_handler,
        StateFilter(
            AdminFlow.waiting_card,
            AdminFlow.waiting_link,
            AdminFlow.waiting_reject_reason,
            AdminFlow.waiting_add_pkg,
            AdminFlow.waiting_edit_pkg,
            AdminFlow.waiting_discount_create,
            AdminFlow.waiting_discount_edit,
            AdminFlow.waiting_ref_percent,
            AdminFlow.waiting_user_lookup,
            AdminFlow.waiting_user_bal_delta,
            AdminFlow.waiting_broadcast,
            AdminFlow.waiting_custom_text,
            AdminFlow.waiting_add_admin,
        ),
    )

    dp.message.register(dynamic_main_menu_router, F.text)

    alarm_task = asyncio.create_task(order_alarm_watcher(bot))
    try:
        await dp.start_polling(bot)
    finally:
        alarm_task.cancel()
        await asyncio.gather(alarm_task, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())