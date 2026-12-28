import os
import asyncio
import html
import logging

from keep_alive import keep_alive

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

# ---------- CONFIG ----------
BOT_TOKEN = os.environ.get("BOT_TOKEN")
OWNER_ID = int(os.environ.get("OWNER_ID", "8925654877"))
OWNER_USERNAME = "@DoctorRu1"
CHANNEL_URL = "https://t.me/Guts_and_BlackpowderDR"
# ----------------------------

logging.basicConfig(level=logging.INFO)
router = Router()


# ---------- FSM ----------
class QuestionState(StatesGroup):
    waiting_text = State()


class TakeState(StatesGroup):
    choose_anonymous = State()
    choose_description = State()
    waiting_description = State()
    waiting_content = State()


class AdState(StatesGroup):
    waiting_info = State()


# ---------- KEYBOARDS ----------
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask_question")],
        [InlineKeyboardButton(text="🎨 Предложить тейк / искусство", callback_data="submit_take")],
        [InlineKeyboardButton(text="⭐ Пожертвовать звёзды", callback_data="donate")],
        [InlineKeyboardButton(text="📢 Запросить рекламу", callback_data="request_ad")],
        [InlineKeyboardButton(text="📢 Наш канал", url=CHANNEL_URL)],
    ])


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")]
    ])


# ---------- START / NAVIGATION ----------
@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"👋 <b>Добро пожаловать!</b>\n\n"
        f"📢 Канал: {CHANNEL_URL}\n"
        f"👤 Владелец: {OWNER_USERNAME}\n\n"
        f"Выберите действие:",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Выберите действие:", reply_markup=main_menu())
    await callback.answer()


# ---------- QUESTION (не анонимно) ----------
@router.callback_query(F.data == "ask_question")
async def ask_question(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "❓ <b>Задать вопрос</b>\n\n"
        "Напишите вопрос следующим сообщением.\n"
        "❗ <i>Вопрос НЕ анонимный — владелец увидит ваш аккаунт.</i>",
        reply_markup=back_menu(),
    )
    await state.set_state(QuestionState.waiting_text)
    await callback.answer()


@router.message(QuestionState.waiting_text)
async def question_text(message: Message, state: FSMContext, bot: Bot):
    text = (
        "❓ <b>Новый вопрос</b>\n\n"
        f"👤 От: {html.escape(message.from_user.full_name)} "
        f"(@{message.from_user.username or 'нет username'})\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n\n"
        f"💬 <b>Вопрос:</b>\n{html.escape(message.text or '(без текста)')}"
    )
    try:
        await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.exception("Failed to send question to owner: %s", e)

    await message.answer("✅ Ваш вопрос отправлен!")
    await state.clear()
    await message.answer("Что дальше?", reply_markup=main_menu())


# ---------- TAKE / ART ----------
@router.callback_query(F.data == "submit_take")
async def take_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🎨 <b>Предложить тейк / искусство</b>\n\n"
        "Шаг 1/3. Отправить анонимно?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="👤 Не анонимно", callback_data="take_anon_no")],
            [InlineKeyboardButton(text="🎭 Анонимно", callback_data="take_anon_yes")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
        ]),
    )
    await state.set_state(TakeState.choose_anonymous)
    await callback.answer()


@router.callback_query(F.data.in_({"take_anon_no", "take_anon_yes"}), TakeState.choose_anonymous)
async def take_anon(callback: CallbackQuery, state: FSMContext):
    anon = callback.data == "take_anon_yes"
    await state.update_data(anonymous=anon)
    await callback.message.edit_text(
        "Шаг 2/3. Будет описание?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да", callback_data="take_desc_yes")],
            [InlineKeyboardButton(text="❌ Нет", callback_data="take_desc_no")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
        ]),
    )
    await state.set_state(TakeState.choose_description)
    await callback.answer()


@router.callback_query(F.data == "take_desc_yes", TakeState.choose_description)
async def take_desc_yes(callback: CallbackQuery, state: FSMContext):
    await state.update_data(has_description=True)
    await callback.message.edit_text("Шаг 3/3. Отправьте описание следующим сообщением:")
    await state.set_state(TakeState.waiting_description)
    await callback.answer()


@router.callback_query(F.data == "take_desc_no", TakeState.choose_description)
async def take_desc_no(callback: CallbackQuery, state: FSMContext):
    await state.update_data(has_description=False, description=None)
    await callback.message.edit_text(
        "Шаг 3/3. Отправьте сам тейк / искусство (текст, фото, видео, документ, стикер)."
    )
    await state.set_state(TakeState.waiting_content)
    await callback.answer()


@router.message(TakeState.waiting_description)
async def take_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text or message.caption or "(без текста)")
    await message.answer("Теперь отправьте сам тейк / искусство (текст, фото, видео, документ).")
    await state.set_state(TakeState.waiting_content)


@router.message(TakeState.waiting_content)
async def take_content(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    anon = data.get("anonymous", False)
    description = data.get("description")

    header = (
        "🎨 <b>Новый тейк / искусство</b>\n\n"
        f"👤 От: {html.escape(message.from_user.full_name)} "
        f"(@{message.from_user.username or 'нет username'})\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"🎭 Анонимно для публикации: {'Да' if anon else 'Нет'}\n"
        f"📝 Описание: {html.escape(description) if description else 'нет'}"
    )

    try:
        await bot.send_message(OWNER_ID, header)
        await message.forward(OWNER_ID)
    except Exception as e:
        logging.exception("Failed to forward take to owner: %s", e)
        await message.answer("⚠️ Не удалось отправить владельцу. Попробуйте позже.")
        await state.clear()
        return

    await message.answer("✅ Тейк отправлен!")
    await state.clear()
    await message.answer("Что дальше?", reply_markup=main_menu())


# ---------- DONATE (Stars) ----------
@router.callback_query(F.data == "donate")
async def donate(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
      "⭐ <b>Пожертвование</b>\n\nВыберите сумму:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="5 ⭐", callback_data="donate_5"),
                InlineKeyboardButton(text="10 ⭐", callback_data="donate_10"),
                InlineKeyboardButton(text="50 ⭐", callback_data="donate_50"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("donate_"))
async def donate_amount(callback: CallbackQuery, bot: Bot):
    try:
        amount = int(callback.data.split("_", 1)[1])
    except ValueError:
        await callback.answer("Ошибка суммы", show_alert=True)
        return

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title=f"Пожертвование {amount} ⭐",
        description=f"Поддержка проекта на {amount} звёзд. Спасибо!",
        payload=f"donate_{amount}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"Донат {amount} ⭐", amount=amount)],
    )
    await callback.answer()


# ---------- AD REQUEST (бесплатно) ----------
@router.callback_query(F.data == "request_ad")
async def ad_request(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📢 <b>Запрос рекламы на канале</b>\n\n"
        f"Канал: {CHANNEL_URL}\n\n"
        "Опишите, что вы хотите разместить (текст, ссылка, требования).\n"
        "Заявка будет передана владельцу, он свяжется с вами.",
        reply_markup=back_menu(),
    )
    await state.set_state(AdState.waiting_info)
    await callback.answer()


@router.message(AdState.waiting_info)
async def ad_info(message: Message, state: FSMContext, bot: Bot):
    info = message.text or "(без текста)"
    text = (
        "📢 <b>Запрос рекламы на канале</b>\n\n"
        f"👤 От: {html.escape(message.from_user.full_name)} "
        f"(@{message.from_user.username or 'нет username'})\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n\n"
        f"📝 Запрос:\n{html.escape(info)}"
    )
    try:
        await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.exception("Failed to notify owner: %s", e)
        await message.answer("⚠️ Не удалось отправить заявку. Попробуйте позже.")
        await state.clear()
        return

    await message.answer("✅ Заявка отправлена! Владелец свяжется с вами.")
    await state.clear()
    await message.answer("Что дальше?", reply_markup=main_menu())


# ---------- PAYMENTS ----------
@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(query.id, ok=True)


@router.message(F.successful_payment)
async def payment_success(message: Message, state: FSMContext, bot: Bot):
    sp = message.successful_payment
    amount = sp.total_amount

    text = (
        "💝 <b>Пожертвование</b>\n"
        f"👤 От: {html.escape(message.from_user.full_name)} "
        f"(@{message.from_user.username or 'нет username'})\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"💰 Сумма: <b>{amount} ⭐</b>"
    )
    try:
        await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.exception("Failed to notify owner: %s", e)

    await message.answer(f"🙏 Спасибо за поддержку! ({amount} ⭐)")
    await state.clear()
    await message.answer("Что дальше?", reply_markup=main_menu())


# ---------- FALLBACK ----------
@router.message()
async def fallback(message: Message):
    await message.answer("Выберите действие из меню:", reply_markup=main_menu())


# ---------- MAIN ----------
async def main():
    keep_alive()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if name == "main":
    asyncio.run(main())
