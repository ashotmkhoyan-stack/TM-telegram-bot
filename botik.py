from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import asyncio
import pandas as pd
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = "8068719940:AAEn-cCSxn7alVl-zH6JO83GtFDT_KuGF0M"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Функция расчёта цены
async def lprice(count, myprice_col):
    try:

        data = pd.read_csv('laserprintprice.csv')
        if myprice_col not in data.columns:
            return None

        myprice = data[myprice_col]
        ps = data['start']
        pe = data['end']

        for index in range(len(ps) - 1):  # -1 чтобы не выйти за границы
            if ps[index] <= count <= pe[index]:
                ganaktarb = pe[index] - ps[index]
                curtarb = pe[index] - count
                pricetarb = myprice[index] - myprice[index + 1]
                mihatgin = (pricetarb * curtarb) / ganaktarb + myprice[index + 1]
                return mihatgin

        # Если не нашли в диапазонах, возвращаем последнюю цену
        return myprice.iloc[-1] if len(myprice) > 0 else None

    except Exception as e:
        logging.error(f"Ошибка в lprice: {e}")
        return None


# Словарь для хранения состояния пользователя
user_data = {}


# /start
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer(
        "👋 Привет! Я помогу рассчитать цену лазерной печати.\n\n"
        "📋 Используйте /solve для расчёта цены\n"
        "ℹ️ Используйте /help для справки"
    )


# /help
@dp.message(Command("help"))
async def help_handler(message: types.Message):
    help_text = """
🤖 <b>Справка по боту</b>

<b>Команды:</b>
/start - Запуск бота
/solve - Расчёт цены печати
/help - Эта справка

<b>Как пользоваться:</b>
1. Отправьте /solve
2. Введите количество штук (от 1 до 1000)
3. Выберите формат бумаги (A4/A3)
4. Выберите количество сторон (1 или 2)
5. Выберите цветность каждой стороны
6. Получите расчёт цены

<b>Цветность:</b>
• 4 - цветная печать
• 1 - черная печать
• 0 - нет печати (только для оборота односторонней)
    """
    await message.answer(help_text, parse_mode="HTML")


# /solve — начало расчета
@dp.message(Command("solve"))
async def solve_handler(message: types.Message):
    user_id = message.from_user.id
    user_data[user_id] = {"step": "waiting_for_count"}

    await message.answer(
        "📊 <b>Расчёт цены печати</b>\n\n"
        "Введите количество штук для печати:\n"
        "• Минимум: 1 штука\n"
        "• Максимум: 1000 штук\n\n"
        "💡 Просто отправьте число:",
        parse_mode="HTML"
    )


# Обработка ввода количества
@dp.message(F.text)
async def handle_count(message: types.Message):
    user_id = message.from_user.id

    # Проверяем, ожидаем ли мы ввод количества от этого пользователя
    if user_id not in user_data or user_data[user_id].get("step") != "waiting_for_count":
        await message.answer("❓ Не понимаю. Используйте /solve для расчёта цены.")
        return

    try:
        count = int(message.text)

        if not (1 <= count <= 1000):
            await message.answer(
                "❌ Количество должно быть от 1 до 1000 штук.\n"
                "Попробуйте еще раз:"
            )
            return

        # Сохраняем количество и переходим к выбору формата
        user_data[user_id]["count"] = count
        user_data[user_id]["step"] = "waiting_for_format"

        # Создаем клавиатуру для выбора формата
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📄 A4", callback_data="format_A4"),
                InlineKeyboardButton(text="📄 A3", callback_data="format_A3")
            ],
            [
                InlineKeyboardButton(text="🔙 Отмена", callback_data="cancel")
            ]
        ])

        await message.answer(
            f"✅ Количество: <b>{count} штук</b>\n\n"
            "📋 Выберите формат бумаги:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите корректное число.\n"
            "Например: 50"
        )


# Обработка выбора формата
@dp.callback_query(F.data.startswith("format_"))
async def handle_format(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_data or user_data[user_id].get("step") != "waiting_for_format":
        await callback.answer("❌ Сессия истекла. Начните заново с /solve")
        return

    format_type = callback.data.replace("format_", "")
    user_data[user_id]["format"] = format_type
    user_data[user_id]["step"] = "waiting_for_sides"

    # Клавиатура для выбора количества сторон
    sides_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📑 1 сторона", callback_data="sides_1"),
            InlineKeyboardButton(text="📄 2 стороны", callback_data="sides_2")
        ],
        [
            InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_format"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ])

    await callback.message.edit_text(
        f"✅ Количество: <b>{user_data[user_id]['count']} штук</b>\n"
        f"✅ Формат: <b>{format_type}</b>\n\n"
        "📋 Выберите количество сторон:",
        reply_markup=sides_keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


# Обработка выбора количества сторон
@dp.callback_query(F.data.startswith("sides_"))
async def handle_sides(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_data or user_data[user_id].get("step") != "waiting_for_sides":
        await callback.answer("❌ Сессия истекла. Начните заново с /solve")
        return

    sides = callback.data.replace("sides_", "")
    sides_text = "1 сторона" if sides == "1" else "2 стороны"

    user_data[user_id]["sides"] = int(sides)
    user_data[user_id]["step"] = "waiting_for_front_color"

    # Если односторонняя печать, оборотная сторона автоматически 0
    if sides == "1":
        user_data[user_id]["back_color"] = 0

    # Клавиатура для выбора цветности лицевой стороны
    front_color_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚫ 1 (черная)", callback_data="front_1"),
            InlineKeyboardButton(text="🌈 4 (цветная)", callback_data="front_4")
        ],
        [
            InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_sides"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ])

    await callback.message.edit_text(
        f"✅ Количество: <b>{user_data[user_id]['count']} штук</b>\n"
        f"✅ Формат: <b>{user_data[user_id]['format']}</b>\n"
        f"✅ Стороны: <b>{sides_text}</b>\n\n"
        "🎨 Выберите цветность лицевой стороны:",
        reply_markup=front_color_keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


# Обработка выбора цветности лицевой стороны
@dp.callback_query(F.data.startswith("front_"))
async def handle_front_color(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_data or user_data[user_id].get("step") != "waiting_for_front_color":
        await callback.answer("❌ Сессия истекла. Начните заново с /solve")
        return

    front_color = int(callback.data.replace("front_", ""))
    front_color_text = "1 (черная)" if front_color == 1 else "4 (цветная)"

    user_data[user_id]["front_color"] = front_color

    # Если односторонняя печать, сразу показываем результат
    if user_data[user_id]["sides"] == 1:
        await show_result_and_calculate(callback, user_id)
    else:
        # Если двухсторонняя, переходим к выбору цветности оборотной стороны
        user_data[user_id]["step"] = "waiting_for_back_color"

        back_color_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="⚫ 1 (черная)", callback_data="back_1"),
                InlineKeyboardButton(text="🌈 4 (цветная)", callback_data="back_4")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_front_color"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
            ]
        ])

        await callback.message.edit_text(
            f"✅ Количество: <b>{user_data[user_id]['count']} штук</b>\n"
            f"✅ Формат: <b>{user_data[user_id]['format']}</b>\n"
            f"✅ Стороны: <b>2 стороны</b>\n"
            f"✅ Лицевая сторона: <b>{front_color_text}</b>\n\n"
            "🎨 Выберите цветность оборотной стороны:",
            reply_markup=back_color_keyboard,
            parse_mode="HTML"
        )
    await callback.answer()


# Обработка выбора цветности оборотной стороны
@dp.callback_query(F.data.startswith("back_"))
async def handle_back_color(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_data or user_data[user_id].get("step") != "waiting_for_back_color":
        await callback.answer("❌ Сессия истекла. Начните заново с /solve")
        return

    back_color = int(callback.data.replace("back_", ""))
    user_data[user_id]["back_color"] = back_color

    await show_result_and_calculate(callback, user_id)


# Показ результата и расчет
async def show_result_and_calculate(callback, user_id):
    data = user_data[user_id]

    # Формируем название колонки: "A4 1+0"

    column_name = f"{data['format']} {data['front_color']}+{data['back_color']}"

    # Текстовые описания
    front_text = "1 (черная)" if data['front_color'] == 1 else "4 (цветная)"
    sides_text = "1 сторона" if data['sides'] == 1 else "2 стороны"

    if data['sides'] == 1:
        back_text = "0 (нет печати)"
        summary = f"✅ <b>Выбранные параметры:</b>\n\n" \
                  f"📄 Формат: <b>{data['format']}</b>\n" \
                  f"📑 Стороны: <b>{sides_text}</b>\n" \
                  f"🎨 Лицевая: <b>{front_text}</b>\n" \
                  f"⚪ Оборотная: <b>{back_text}</b>\n\n" \
                  f"🏷️ Код: <b>{column_name}</b>"
    else:
        back_text = "1 (черная)" if data['back_color'] == 1 else "4 (цветная)"
        summary = f"✅ <b>Выбранные параметры:</b>\n\n" \
                  f"📄 Формат: <b>{data['format']}</b>\n" \
                  f"📑 Стороны: <b>{sides_text}</b>\n" \
                  f"🎨 Лицевая: <b>{front_text}</b>\n" \
                  f"🎨 Оборотная: <b>{back_text}</b>\n\n" \
                  f"🏷️ Код: <b>{column_name}</b>"

    # Клавиатура с кнопками
    result_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Изменить параметры", callback_data="change_params"),
            InlineKeyboardButton(text="💰 Рассчитать", callback_data="calculate")
        ]
    ])

    user_data[user_id]["column_name"] = column_name
    user_data[user_id]["step"] = "ready_to_calculate"

    await callback.message.edit_text(
        summary,
        reply_markup=result_keyboard,
        parse_mode="HTML"
    )


# Обработка кнопки "Рассчитать"
@dp.callback_query(F.data == "calculate")
async def handle_calculate(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_data or user_data[user_id].get("step") != "ready_to_calculate":
        await callback.answer("❌ Сессия истекла. Начните заново с /solve")
        return

    data = user_data[user_id]
    column_name = data["column_name"]
    count = data["count"]

    await callback.answer("⏳ Рассчитываю...")

    try:

        if column_name in ("A4 1+4", "A4 4+1"):
            column_name = "A4 4+4"

        if column_name in ("A3 1+4", "A3 4+1"):
            column_name = "A3 4+4"

        price = await lprice(count, column_name)

        if price is None:
            await callback.message.edit_text(
                "❌ <b>Ошибка расчёта</b>\n\n"
                f"Не удалось найти цену для колонки '<b>{column_name}</b>'.\n\n"
                "Возможные причины:\n"
                "• Колонка отсутствует в CSV файле\n"
                "• Количество вне допустимого диапазона\n\n"
                "Используйте /solve для нового расчёта.",
                parse_mode="HTML"
            )
        else:
            total_price = price * count

            result_text = f"""
🎉 <b>Расчёт завершён!</b>

📋 <b>Параметры заказа:</b>
• Код: <b>{column_name}</b>
• Количество: <b>{count} шт.</b>

💰 <b>Стоимость:</b>
• За 1 штуку: <b>{price:.2f} դրամ</b>
• <b>Общая сумма: {total_price:.2f} դրամ</b>

ℹ️ <i>Примечание: A4 4+1 = A4 1+4 = A4 4+4, A3 4+1 = A3 1+4 = A3 4+4 (одинаковая цена)</i>

📞 Для оформления заказа свяжитесь с нами!
            """

            final_keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="🔄 Новый расчёт", callback_data="new_calc"),
                    InlineKeyboardButton(text="📱 Контакты", callback_data="contacts")
                ]
            ])

            await callback.message.edit_text(
                result_text,
                reply_markup=final_keyboard,
                parse_mode="HTML"
            )

    except Exception as e:
        logging.error(f"Ошибка при расчете: {e}")
        await callback.message.edit_text(
            f"❌ <b>Произошла ошибка</b>\n\n"
            f"Техническая информация: '{column_name}'\n\n"
            "Используйте /solve для нового расчёта.",
            parse_mode="HTML"
        )

    # Сброс состояния пользователя
    user_data.pop(user_id, None)


# Обработчики кнопок "Назад"
@dp.callback_query(F.data == "back_to_format")
async def back_to_format(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in user_data:
        user_data[user_id]["step"] = "waiting_for_format"
        count = user_data[user_id]["count"]

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📄 A4", callback_data="format_A4"),
                InlineKeyboardButton(text="📄 A3", callback_data="format_A3")
            ],
            [
                InlineKeyboardButton(text="🔙 Отмена", callback_data="cancel")
            ]
        ])

        await callback.message.edit_text(
            f"✅ Количество: <b>{count} штук</b>\n\n"
            "📋 Выберите формат бумаги:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    await callback.answer()


@dp.callback_query(F.data == "back_to_sides")
async def back_to_sides(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in user_data:
        user_data[user_id]["step"] = "waiting_for_sides"

        sides_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📑 1 сторона", callback_data="sides_1"),
                InlineKeyboardButton(text="📄 2 стороны", callback_data="sides_2")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_format"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
            ]
        ])

        await callback.message.edit_text(
            f"✅ Количество: <b>{user_data[user_id]['count']} штук</b>\n"
            f"✅ Формат: <b>{user_data[user_id]['format']}</b>\n\n"
            "📋 Выберите количество сторон:",
            reply_markup=sides_keyboard,
            parse_mode="HTML"
        )
    await callback.answer()


@dp.callback_query(F.data == "back_to_front_color")
async def back_to_front_color(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in user_data:
        user_data[user_id]["step"] = "waiting_for_front_color"

        front_color_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="⚫ 1 (черная)", callback_data="front_1"),
                InlineKeyboardButton(text="🌈 4 (цветная)", callback_data="front_4")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_sides"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
            ]
        ])

        sides_text = "1 сторона" if user_data[user_id]["sides"] == 1 else "2 стороны"

        await callback.message.edit_text(
            f"✅ Количество: <b>{user_data[user_id]['count']} штук</b>\n"
            f"✅ Формат: <b>{user_data[user_id]['format']}</b>\n"
            f"✅ Стороны: <b>{sides_text}</b>\n\n"
            "🎨 Выберите цветность лицевой стороны:",
            reply_markup=front_color_keyboard,
            parse_mode="HTML"
        )
    await callback.answer()


# Обработка кнопки "Изменить параметры"
@dp.callback_query(F.data == "change_params")
async def change_params(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in user_data:
        # Возвращаемся к выбору формата
        await back_to_format(callback)


# Обработка отмены
@dp.callback_query(F.data == "cancel")
async def cancel_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_data.pop(user_id, None)
    await callback.message.edit_text("❌ Расчёт отменён. Используйте /solve для нового расчёта.")
    await callback.answer()


# Новый расчет
@dp.callback_query(F.data == "new_calc")
async def new_calc_callback(callback: types.CallbackQuery):
    await callback.answer()

    user_id = callback.from_user.id
    user_data[user_id] = {"step": "waiting_for_count"}

    await callback.message.edit_text(
        "📊 <b>Расчёт цены печати</b>\n\n"
        "Введите количество штук для печати:\n"
        "• Минимум: 1 штука\n"
        "• Максимум: 1000 штук\n\n"
        "💡 Просто отправьте число:",
        parse_mode="HTML"
    )


# Контакты
@dp.callback_query(F.data == "contacts")
async def contacts_callback(callback: types.CallbackQuery):
    await callback.answer()

    contacts_text = """
📞 <b>«Տիգրան Մեծ» – հրատարակչություն ՓԲԸ</b>

📧 Email: info@example.com
📱 Телефон: +374-XX-XXX-XXX
🌐 Сайт: www.example.com
📍 Адрес: г. Ереван, ул. Примерная, 123

⏰ <b>Режим работы:</b>
Пн-Пт: 9:00 - 18:00
Сб: 10:00 - 16:00
Вс: выходной
    """

    back_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Новый расчёт", callback_data="new_calc")]
    ])

    await callback.message.edit_text(
        contacts_text,
        reply_markup=back_keyboard,
        parse_mode="HTML"
    )


# Обработчик неизвестных сообщений
@dp.message()
async def unknown_message(message: types.Message):
    await message.answer(
        "🤔 Не понимаю это сообщение.\n\n"
        "📋 Доступные команды:\n"
        "/start - Главное меню\n"
        "/solve - Расчёт цены\n"
        "/help - Справка"
    )


# Запуск бота
async def main():
    try:
        print("🚀 Бот запускается...")
        await dp.start_polling(bot)
    except Exception as e:
        logging.error(f"Ошибка запуска бота: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())