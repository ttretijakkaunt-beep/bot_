from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
import datetime
import os

# ---------- НАСТРОЙКИ ----------
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ADMIN_ID = 8655364185  # Твой Telegram ID

# ---------- ДАННЫЕ СТРАН ----------
countries = {
    "india": {"name": "🇮🇳 Индия", "code": "+91", "price": 100},
    "usa": {"name": "🇺🇸 США", "code": "+1", "price": 100},
    "myanmar": {"name": "🇲🇲 Мьянма", "code": "+95", "price": 100},
    "pakistan": {"name": "🇵🇰 Пакистан", "code": "+92", "price": 120},
    "bangladesh": {"name": "🇧🇩 Бангладеш", "code": "+880", "price": 150},
    "uk": {"name": "🇬🇧 Великобритания", "code": "+44", "price": 120},
    "kazakhstan": {"name": "🇰🇿 Казахстан", "code": "+7", "price": 150},
    "nigeria": {"name": "🇳🇬 Нигерия", "code": "+234", "price": 150},
    "colombia": {"name": "🇨🇴 Колумбия", "code": "+57", "price": 110},
    "egypt": {"name": "🇪🇬 Египет", "code": "+20", "price": 120},
    "germany": {"name": "🇩🇪 Германия", "code": "+49", "price": 150},
    "algeria": {"name": "🇩🇿 Алжир", "code": "+213", "price": 150},
    "indonesia": {"name": "🇮🇩 Индонезия", "code": "+62", "price": 120},
    "vietnam": {"name": "🇻🇳 Вьетнам", "code": "+84", "price": 130},
    "iraq": {"name": "🇮🇶 Ирак", "code": "+964", "price": 140},
    "uzbekistan": {"name": "🇺🇿 Узбекистан", "code": "+998", "price": 150},
    "ukraine": {"name": "🇺🇦 Украина", "code": "+380", "price": 180},
    "poland": {"name": "🇵🇱 Польша", "code": "+48", "price": 170},
    "belarus": {"name": "🇧🇾 Беларусь", "code": "+375", "price": 150},
    "russia": {"name": "🇷🇺 Россия", "code": "+7", "price": 200},
    "iran": {"name": "🇮🇷 Иран", "code": "+98", "price": 120},
    "turkey": {"name": "🇹🇷 Турция", "code": "+90", "price": 200},
    "brazil": {"name": "🇧🇷 Бразилия", "code": "+55", "price": 130},
    "argentina": {"name": "🇦🇷 Аргентина", "code": "+54", "price": 150},
    "korea": {"name": "🇰🇷 Корея", "code": "+82", "price": 150},
    "mauritania": {"name": "🇲🇷 Мавритания", "code": "+222", "price": 250},
}

# Пагинация: по 8 стран на страницу
ITEMS_PER_PAGE = 8
country_list = list(countries.items())
total_pages = (len(country_list) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE

# ---------- ХРАНИЛИЩЕ ЗАЯВОК ----------
orders = {}
user_orders = {}
order_counter = 0


def get_next_order_id():
    global order_counter
    order_counter += 1
    return f"ORD-{order_counter:03d}"


def get_main_menu_keyboard():
    """Главное меню с кнопками."""
    keyboard = [
        [InlineKeyboardButton("🌍 Выбрать страну", callback_data="page_1")],
        [InlineKeyboardButton("👤 Личный кабинет", callback_data="profile")],
        [InlineKeyboardButton("📋 Мои заявки", callback_data="my_orders")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_country_page(page: int):
    """Возвращает клавиатуру с 8 странами + кнопки пагинации."""
    start = (page - 1) * ITEMS_PER_PAGE
    end = start + ITEMS_PER_PAGE
    chunk = country_list[start:end]

    buttons = []
    row = []
    for code, data in chunk:
        btn = InlineKeyboardButton(
            f"{data['name']} — {data['price']}₽",
            callback_data=f"buy_{code}",
        )
        row.append(btn)
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    # Навигация
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("⬅️ Назад", callback_data=f"page_{page-1}"))
    nav.append(InlineKeyboardButton(f"📄 {page}/{total_pages}", callback_data="none"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("Вперёд ➡️", callback_data=f"page_{page+1}"))
    buttons.append(nav)

    # Кнопка "Назад в меню"
    buttons.append([InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветствие и главное меню."""
    await update.message.reply_text(
        "🌍 *Покупка виртуальных номеров*\n\n"
        "Выбери действие:\n"
        "— Выбрать страну и оставить заявку\n"
        "— Личный кабинет (статистика)\n"
        "— Мои заявки (история)\n\n"
        "📌 _Все номера выдаются вручную._",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="Markdown",
    )


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Возвращает в главное меню."""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🌍 *Покупка виртуальных номеров*\n\nВыбери действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="Markdown",
    )


async def change_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Листает страницы."""
    query = update.callback_query
    await query.answer()
    page = int(query.data.replace("page_", ""))
    await query.edit_message_text(
        "🌍 *Выбери страну:*",
        reply_markup=get_country_page(page),
        parse_mode="Markdown",
    )


async def buy_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает подтверждение покупки."""
    query = update.callback_query
    await query.answer()
    code = query.data.replace("buy_", "")
    country = countries[code]

    keyboard = [
        [InlineKeyboardButton("✅ Подтвердить заявку", callback_data=f"confirm_{code}")],
        [InlineKeyboardButton("🔙 Назад к списку", callback_data="page_1")],
    ]
    await query.edit_message_text(
        f"*{country['name']} ({country['code']})*\n\n"
        f"💰 Цена: *{country['price']} ₽*\n\n"
        f"После подтверждения заявки продавец\nсвяжется с тобой в Telegram.\n\n"
        f"📌 _Все номера выдаются вручную._",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Создаёт заявку и уведомляет админа."""
    query = update.callback_query
    await query.answer()
    code = query.data.replace("confirm_", "")
    country = countries[code]
    user = query.from_user
    username = user.username or f"id{user.id}"
    order_id = get_next_order_id()
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")

    orders[order_id] = {
        "user_id": user.id,
        "username": f"@{username}",
        "country": country["name"],
        "code": country["code"],
        "price": country["price"],
        "status": "ожидает связи",
        "time": now,
    }
    if user.id not in user_orders:
        user_orders[user.id] = []
    user_orders[user.id].append(order_id)

    await query.edit_message_text(
        f"✅ *Заявка #{order_id} создана!*\n\n"
        f"Страна: {country['name']}\n"
        f"Цена: *{country['price']} ₽*\n\n"
        f"Продавец свяжется с тобой в ближайшее время.\n\n"
        f"👤 Личный кабинет: /profile",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]),
        parse_mode="Markdown",
    )

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"🔔 *Новая заявка #{order_id}*\n\n"
            f"🌍 {country['name']} ({country['code']})\n"
            f"💰 {country['price']} ₽\n"
            f"👤 @{username}\n"
            f"🕒 {now}"
        ),
        parse_mode="Markdown",
    )


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Личный кабинет пользователя."""
    user = update.effective_user

    # Если это callback_query (кнопка), отвечаем на неё
    query = update.callback_query
    if query:
        await query.answer()

    if user.id not in user_orders or not user_orders[user.id]:
        text = (
            "👤 *Личный кабинет*\n\n"
            "У тебя пока нет заявок.\n\n"
            "Нажми кнопку ниже, чтобы сделать первый заказ."
        )
        keyboard = [[InlineKeyboardButton("🌍 Выбрать страну", callback_data="page_1")]]
    else:
        total = len(user_orders[user.id])
        total_spent = sum(orders[oid]["price"] for oid in user_orders[user.id])
        last_orders = user_orders[user.id][-5:]

        text = (
            "👤 *Личный кабинет*\n\n"
            f"📦 Всего заявок: *{total}*\n"
            f"💰 Потрачено: *{total_spent} ₽*\n\n"
            "*Последние заявки:*\n"
        )
        for oid in reversed(last_orders):
            o = orders[oid]
            text += f"• {oid} — {o['country']} ({o['price']}₽) — {o['status']}\n"

        keyboard = [
            [InlineKeyboardButton("📋 Все заявки", callback_data="my_orders")],
            [InlineKeyboardButton("🌍 Новый заказ", callback_data="page_1")],
        ]

    keyboard.append([InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    if query:
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")


async def my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает историю заявок пользователя."""
    user = update.effective_user
    query = update.callback_query
    if query:
        await query.answer()

    if user.id not in user_orders or not user_orders[user.id]:
        text = "📋 У тебя пока нет заявок."
    else:
        text = "*📋 Твои заявки:*\n\n"
        for oid in user_orders[user.id][-10:]:
            o = orders[oid]
            text += (
                f"*{oid}* — {o['country']} ({o['code']})\n"
                f"💰 {o['price']} ₽ | 📌 {o['status']}\n"
                f"🕒 {o['time']}\n\n"
            )

    keyboard = [[InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if query:
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Расширенная статистика для админа."""
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("⛔ У тебя нет доступа к этой команде.")
        return

    total = len(orders)
    total_sum = sum(o["price"] for o in orders.values())
    today = datetime.datetime.now().strftime("%d.%m.%Y")
    today_orders = [o for o in orders.values() if o["time"].startswith(today)]
    today_sum = sum(o["price"] for o in today_orders)

    # Топ стран
    country_stats = {}
    for o in orders.values():
        cname = o["country"]
        if cname not in country_stats:
            country_stats[cname] = 0
        country_stats[cname] += 1
    top_countries = sorted(country_stats.items(), key=lambda x: x[1], reverse=True)[:5]

    text = (
        "*📊 Статистика*\n\n"
        f"📦 Заявок всего: *{total}*\n"
        f"💰 На сумму: *{total_sum} ₽*\n\n"
        f"📅 Сегодня ({today}):\n"
        f"📦 Заявок: *{len(today_orders)}*\n"
        f"💰 На сумму: *{today_sum} ₽*\n\n"
        "*Топ-5 стран:*\n"
    )
    for cname, count in top_countries:
        text += f"• {cname}: *{count}* заявок\n"

    await update.message.reply_text(text, parse_mode="Markdown")


# ---------- ЗАПУСК ----------
def main():
    if not BOT_TOKEN:
        raise SystemExit("Задай переменную окружения TELEGRAM_BOT_TOKEN перед запуском бота.")
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("my_orders", my_orders))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    app.add_handler(CallbackQueryHandler(my_orders, pattern="^my_orders$"))
    app.add_handler(CallbackQueryHandler(change_page, pattern="^page_"))
    app.add_handler(CallbackQueryHandler(buy_country, pattern="^buy_"))
    app.add_handler(CallbackQueryHandler(confirm_order, pattern="^confirm_"))
    app.add_handler(CallbackQueryHandler(lambda u, c: u.callback_query.answer(), pattern="^none$"))

    print("Бот запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()