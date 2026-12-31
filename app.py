import asyncio
import logging
import os
import math
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message, FSInputFile

# ================= НАСТРОЙКИ =================
load_dotenv() 
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
CHANNEL_FURRY_ID = int(os.getenv("CHANNEL_FURRY_ID"))
CHANNEL_PREMIUM_ID = int(os.getenv("CHANNEL_PREMIUM_ID"))
CHANNEL_LILI_ID = int(os.getenv("CHANNEL_LILI_ID"))
DISCOUNT_PERCENT = int(os.getenv("DISCOUNT_PERCENT"))
# =============================================

PRICES = {
    "furry": {"week": math.ceil(250 - ((250/100)*DISCOUNT_PERCENT)), "month": math.ceil(370 - ((370/100)*DISCOUNT_PERCENT)), "forever": math.ceil(700 - ((700/100)*DISCOUNT_PERCENT)), "name": "FURRY 🐱"},
    "premium": {"week": math.ceil(300 - ((300/100)*DISCOUNT_PERCENT)), "month": math.ceil(500 - ((500/100)*DISCOUNT_PERCENT)), "forever": math.ceil(1000 - ((1000/100)*DISCOUNT_PERCENT)), "name": "🔥 PREMIUM 🔥"},
    "lili": {"week": math.ceil(350 - ((350/100)*DISCOUNT_PERCENT)), "month": math.ceil(500 - ((500/100)*DISCOUNT_PERCENT)), "forever": math.ceil(1200 - ((1200/100)*DISCOUNT_PERCENT)), "name": "L#LI 💎"},
    "all": {"forever": math.ceil(1600 - ((1600/100)*DISCOUNT_PERCENT)), "name": "👑 ВСЕ СРАЗУ 👑"}
}

# Используем MemoryStorage для экономии памяти
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer('По вопросам или проблемам напишите сюда: @feedbackPG_bot')

class UserState(StatesGroup):
    choosing_tariff = State()
    choosing_duration = State()
    waiting_for_receipt = State()

# --- КЛАВИАТУРЫ ---
def get_main_menu():
    kb = [
        [InlineKeyboardButton(text="FURRY 🐱", callback_data="tariff_furry")],
        [InlineKeyboardButton(text="🔥 PREMIUM 🔥", callback_data="tariff_premium")],
        [InlineKeyboardButton(text="L#LI 💎", callback_data="tariff_lili")],
        [InlineKeyboardButton(text="👑 ВСЕ СРАЗУ 👑", callback_data="tariff_all")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_duration_menu(tariff_id):
    kb = [
        [InlineKeyboardButton(text="Неделя", callback_data=f"dur_{tariff_id}_week")],
        [InlineKeyboardButton(text="МЕСЯЦ", callback_data=f"dur_{tariff_id}_month")],
        [InlineKeyboardButton(text="НАВСЕГДА", callback_data=f"dur_{tariff_id}_forever")],
        [InlineKeyboardButton(text="👉 НАЗАД", callback_data="back_to_main")]
    ]
    if tariff_id == "all":
        kb = [
            [InlineKeyboardButton(text="НАВСЕГДА", callback_data=f"dur_{tariff_id}_forever")],
            [InlineKeyboardButton(text="👉 НАЗАД", callback_data="back_to_main")]
        ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_pay_menu(tariff_id, duration_id):
    kb = [
        [InlineKeyboardButton(text="💵 ОПЛАТИТЬ", callback_data=f"pay_{tariff_id}_{duration_id}")],
        [InlineKeyboardButton(text="👉 НАЗАД", callback_data=f"tariff_{tariff_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_receipt_cancel_menu():
    kb = [[InlineKeyboardButton(text="⛔️ ОТМЕНА", callback_data="back_to_main")]]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_admin_keyboard(user_id, tariff_id, duration_id):
    kb = [
        [InlineKeyboardButton(text="✅ ВЫДАТЬ ССЫЛКИ", callback_data=f"approve_{user_id}_{tariff_id}_{duration_id}")],
        [InlineKeyboardButton(text="❌ ЗАПРОСИТЬ ДРУГОЕ", callback_data=f"decline_{user_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


# --- ХЕНДЛЕРЫ ---

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    # 1. Сообщение с фото и приветственным текстом
    photo_file = FSInputFile("image.png")
    await message.answer_photo(
        photo=photo_file,
        caption=(
            "🎉 Добро пожаловать в VIP!\n\n"
            "Мы очень рады видеть вас здесь! ✨\n\n"
            "В честь новогодних праздников с 1 по 7 января для вас действует скидка 42% на выбранный тариф. 🎁\n\n"
            "С Новым годом! 🎄 Пусть этот год принесёт вам много радости, удачи и приятных сюрпризов. 🥂"
        ),
        parse_mode="HTML"
    )

    # 2. Отдельное сообщение с кнопками
    await message.answer(
        text="Чтобы ознакомиться с тарифами, выберите подходящий вариант, нажав на соответствующую кнопку ниже. 👇",
        reply_markup=get_main_menu()
    )

@dp.callback_query(F.data.startswith("tariff_"))
async def choose_tariff(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserState.choosing_duration)
    tariff_id = callback.data.split("_")[1]
    
    tariff_name = PRICES[tariff_id]["name"]
    text = f"Вы выбрали: <b>{tariff_name}</b>\n\nТеперь выберите срок действия:"

    await callback.message.edit_text(text=text, reply_markup=get_duration_menu(tariff_id), parse_mode="HTML")

@dp.callback_query(F.data.startswith("dur_"))
async def choose_duration(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserState.choosing_tariff)

    _, tariff_id, duration_id = callback.data.split("_")

    tariff_name = PRICES[tariff_id]["name"]
    price = PRICES[tariff_id][duration_id]

    duration_text = ""
    if duration_id == "week":
        duration_text = "7 дней"
    elif duration_id == "month":
        duration_text = "30 дней"
    elif duration_id == "forever":
        duration_text = "Навсегда"

    text = (
        f"Тариф: <b>{tariff_name}</b>\n"
        f"Стоимость: <b>{price}.00 🇷🇺 RUB</b>\n"
        f"Срок действия: <b>{duration_text}</b>\n\n"
        f"Вы получите доступ к следующим ресурсам:\n"
        f"• Privat Furi (канал)"
    )
    
    if tariff_id == "all":
        text = (
            f"Тариф: <b>{tariff_name}</b>\n"
            f"Стоимость: <b>{price}.00 🇷🇺 RUB</b>\n"
            f"Срок действия: <b>{duration_text}</b>\n\n"
            f"Вы получите доступ к следующим ресурсам:\n"
            f"• Privat Furi\n• Privat Premium\n• Privat L#LI\n(3 канала)"
        )
    elif tariff_id == "furry":
        text = (
            f"Тариф: <b>{tariff_name}</b>\n"
            f"Стоимость: <b>{price}.00 🇷🇺 RUB</b>\n"
            f"Срок действия: <b>{duration_text}</b>\n\n"
            f"Вы получите доступ к следующим ресурсам:\n"
            f"• Privat Furry (канал)"
        )
    elif tariff_id == "premium":
        text = (
            f"Тариф: <b>{tariff_name}</b>\n"
            f"Стоимость: <b>{price}.00 🇷🇺 RUB</b>\n"
            f"Срок действия: <b>{duration_text}</b>\n\n"
            f"Вы получите доступ к следующим ресурсам:\n"
            f"• Privat Premium (канал)"
        )
    elif tariff_id == "lili":
        text = (
            f"Тариф: <b>{tariff_name}</b>\n"
            f"Стоимость: <b>{price}.00 🇷🇺 RUB</b>\n"
            f"Срок действия: <b>{duration_text}</b>\n\n"
            f"Вы получите доступ к следующим ресурсам:\n"
            f"• Privat L#li (канал)"
        )
    
    await callback.message.edit_text(
        text=text, 
        reply_markup=get_pay_menu(tariff_id, duration_id), 
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("pay_"))
async def show_payment_details(callback: CallbackQuery, state: FSMContext):
    _, tariff_id, duration_id = callback.data.split("_")
    await state.update_data(tariff_id=tariff_id, duration_id=duration_id)

    price = PRICES[tariff_id][duration_id]

    text = (
        "Способ оплаты: Sberbank\n"
        f"К оплате: <b>{price}.00 🇷🇺 RUB</b>\n"
        f"Ваш ID: <code>{callback.from_user.id}</code>\n"
        "Реквизиты для оплаты:\n\n"
        "<code>2202 2089 5519 8123</code>\n\n"
        "<i>Вы платите физическому лицу.</i>"
    )
    
    kb = [
        [InlineKeyboardButton(text="⏳ Я ОПЛАТИЛ", callback_data="i_paid")],
        [InlineKeyboardButton(text="👉 НАЗАД", callback_data=f"dur_{tariff_id}_{duration_id}")]
    ]
    await callback.message.edit_text(text=text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")

@dp.callback_query(F.data == "i_paid")
async def ask_for_receipt(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserState.waiting_for_receipt)
    text = (
        "👨‍💼 <b>Оплатили?</b>\n\n"
        "👉 Тогда отправьте сюда картинкой (не документом!) квитанцию платежа: скриншот или фото.\n\n"
        "На квитанции должны быть четко видны: <b>дата, время и сумма платежа.</b>\n\n"
        "___________\n"
        "За спам вы можете быть заблокированы!"
    )
    await callback.message.edit_text(text=text, reply_markup=get_receipt_cancel_menu(), parse_mode="HTML")

@dp.message(UserState.waiting_for_receipt, F.photo)
async def process_receipt(message: Message, state: FSMContext):
    data = await state.get_data()
    tariff_id = data.get("tariff_id", "furry")
    duration_id = data.get("duration_id", "week")
    
    await state.clear()
    await message.answer("✅ Ваша квитанция отправлена на проверку администратору. Ожидайте ответа!")
    
    await bot.send_photo(
        chat_id=ADMIN_ID,
        photo=message.photo[-1].file_id,
        caption=f"🧾 Новый чек на проверку!\nОт: @{message.from_user.username} | ID: {message.from_user.id}\n"
                f"Тариф: {PRICES[tariff_id]['name']} ({duration_id})",
        reply_markup=get_admin_keyboard(message.from_user.id, tariff_id, duration_id)
    )

@dp.message(UserState.waiting_for_receipt)
async def wrong_receipt_format(message: Message):
    await message.answer("⚠️ Пожалуйста, отправьте именно ФОТО квитанции (скриншот), а не текст или документ.")


# --- ДЕЙСТВИЯ АДМИНА ---

@dp.callback_query(F.data.startswith("approve_"))
async def admin_approve(callback: CallbackQuery):
    parts = callback.data.split("_")
    user_id = int(parts[1])
    tariff_id = parts[2]
    duration_id = parts[3]
    
    try:
        message_text = "🎉 Ваш платеж подтвержден!\n\n"
        
        if tariff_id == "all":
            link_furry = await bot.create_chat_invite_link(chat_id=CHANNEL_FURRY_ID, member_limit=1, name=f"Furry_{user_id}")
            link_premium = await bot.create_chat_invite_link(chat_id=CHANNEL_PREMIUM_ID, member_limit=1, name=f"Prem_{user_id}")
            link_lili = await bot.create_chat_invite_link(chat_id=CHANNEL_LILI_ID, member_limit=1, name=f"Lili_{user_id}")
            
            message_text += (
                "Вот ваши одноразовые ссылки на приватные каналы:\n\n"
                f"🐱 <b>FURRY:</b> {link_furry.invite_link}\n"
                f"🔥 <b>PREMIUM:</b> {link_premium.invite_link}\n"
                f"💎 <b>L#LI:</b> {link_lili.invite_link}\n\n"
            )
        elif tariff_id == "furry":
            link = await bot.create_chat_invite_link(chat_id=CHANNEL_FURRY_ID, member_limit=1, name=f"Furry_{user_id}")
            message_text += f"Вот ваша одноразовая ссылка на канал 🐱 <b>FURRY:</b>\n{link.invite_link}\n\n"
        elif tariff_id == "premium":
            link = await bot.create_chat_invite_link(chat_id=CHANNEL_PREMIUM_ID, member_limit=1, name=f"Prem_{user_id}")
            message_text += f"Вот ваша одноразовая ссылка на канал 🔥 <b>PREMIUM:</b>\n{link.invite_link}\n\n"
        elif tariff_id == "lili":
            link = await bot.create_chat_invite_link(chat_id=CHANNEL_LILI_ID, member_limit=1, name=f"Lili_{user_id}")
            message_text += f"Вот ваша одноразовая ссылка на канал 💎 <b>L#LI:</b>\n{link.invite_link}\n\n"
        
        message_text += "⚠️ <i>Ссылки одноразовые, не передавайте их никому!</i>"
        
        await bot.send_message(chat_id=user_id, text=message_text, parse_mode="HTML")
        
        await callback.message.edit_caption(
            caption=f"{callback.message.caption}\n\n✅ СТАТУС: Ссылки выданы!", 
            reply_markup=None
        )
        await callback.answer("Пользователю отправлены ссылки.")
        
    except Exception as e:
        await callback.answer(f"Ошибка: {e}", show_alert=True)

@dp.callback_query(F.data.startswith("decline_"))
async def admin_decline(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    try:
        await bot.send_message(
            chat_id=user_id,
            text="⚠️ Администратор отклонил вашу квитанцию.\n\nПожалуйста, отправьте четкий скриншот чека еще раз:",
            reply_markup=get_receipt_cancel_menu()
        )
        
        await callback.message.edit_caption(
            caption=f"{callback.message.caption}\n\n❌ СТАТУС: Запрошен другой чек.", 
            reply_markup=None
        )
        await callback.answer("Пользователю отправлен запрос на новое фото.")
    except Exception as e:
        await callback.answer(f"Ошибка: {e}", show_alert=True)

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        text="Приветствуем в VIP!\n\n"
             "Чтобы ознакомиться с тарифом, выберите необходимый, нажав на соответствующую кнопку",
        reply_markup=get_main_menu()
    )

async def main():
    # Отключаем спам логами в консоль (экономит память)
    logging.basicConfig(level=logging.WARNING)
    
    print("Бот запускается...", flush=True)
    
    # Ограничиваем количество одновременных задач (экономит память)
    await dp.start_polling(bot, tasks_concurrency_limit=10)

if __name__ == "__main__":
    asyncio.run(main())
