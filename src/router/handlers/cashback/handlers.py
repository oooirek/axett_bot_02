from asyncio import Lock

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto, Message
from aiogram.types import ContentType as CT

from src.environ.settings import settings
from src.keyboards.cashback.keyboard import CashbackKeyboard
from src.keyboards.main_keyboards import go_back, go_to_menu
from src.states.cashback.state import CashbackStates
from src.texts import create_texts
from src.texts.cashback.text import CashbackTexts
from src.utils.guard import SubmitGuard
from src.utils.messages import delete_by_ids as _delete_by_ids, safe_edit_text

bot_router = Router()
lock = Lock()
submit_guard = SubmitGuard()


# ─── Шаг 1: Начало — заменяем меню инструкцией по отзыву ───────────────────
@bot_router.callback_query(F.data == "get_cashback")
async def get_cashback_handler(clbck: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(CashbackStates.waiting_review_confirm_state)
    await clbck.message.edit_text(
        text=CashbackTexts.review_instruction,
        reply_markup=CashbackKeyboard.review_left,
    )


# ─── Шаг 2: Отзыв оставлен — удаляем инструкцию, показываем примеры + шаг ──
@bot_router.callback_query(F.data == "review_left", CashbackStates.waiting_review_confirm_state)
async def review_left_handler(clbck: CallbackQuery, state: FSMContext):
    await state.set_state(CashbackStates.waiting_review_screenshot_state)
    await clbck.message.delete()
    media_msgs = await clbck.message.answer_media_group(media=[
        InputMediaPhoto(media=FSInputFile('images/img.jpg'), caption=CashbackTexts.photo_examples_caption),
        InputMediaPhoto(media=FSInputFile('images/img_1.jpg')),
    ])
    instruction_msg = await clbck.message.answer(
        text=CashbackTexts.review_screenshot_instruction,
        reply_markup=go_back,
    )
    await state.update_data(
        review_media_ids=[m.message_id for m in media_msgs],
        review_instruction_msg_id=instruction_msg.message_id,
    )


# ─── Шаг 3: Вспомогательная функция — показ примеров покупки, ждём фото ────
async def _show_purchase_screenshot_step(message: Message, state: FSMContext):
    await state.set_state(CashbackStates.waiting_purchase_screenshot_state)
    media_msgs = await message.answer_media_group(media=[
        InputMediaPhoto(media=FSInputFile('images/img_2.jpg'), caption=CashbackTexts.photo_examples_caption),
        InputMediaPhoto(media=FSInputFile('images/img_3.jpg')),
    ])
    instruction_msg = await message.answer(
        text=CashbackTexts.purchase_screenshot_instruction,
        reply_markup=go_back,
    )
    await state.update_data(
        purchase_media_ids=[m.message_id for m in media_msgs],
        purchase_instruction_msg_id=instruction_msg.message_id,
    )


# ─── Шаг 2.5: Получено фото скриншота отзыва — сразу шаг 3 ─────────────────
@bot_router.message(F.content_type.in_([CT.PHOTO]), CashbackStates.waiting_review_screenshot_state)
async def review_screenshot_photo_handler(msg: Message, state: FSMContext, album: list[Message] = None):
    photos = _extract_photos(msg, album)
    await state.update_data(review_screenshots=photos)
    await _show_purchase_screenshot_step(msg, state)


# ─── Шаг 3.5: Получено фото скриншота покупки — сразу шаг 4 ────────────────
@bot_router.message(F.content_type.in_([CT.PHOTO]), CashbackStates.waiting_purchase_screenshot_state)
async def purchase_screenshot_photo_handler(msg: Message, state: FSMContext, album: list[Message] = None):
    photos = _extract_photos(msg, album)
    await state.update_data(purchase_screenshots=photos)
    await state.set_state(CashbackStates.waiting_payment_data_state)
    instruction_msg = await msg.answer(text=CashbackTexts.payment_data_instruction, reply_markup=go_back)
    await state.update_data(payment_instruction_msg_id=instruction_msg.message_id)


# ─── Шаг 4.5: Получены реквизиты ────────────────────────────────────────────
@bot_router.message(F.text, CashbackStates.waiting_payment_data_state)
async def payment_data_handler(msg: Message, state: FSMContext):
    await state.update_data(payment_data=msg.text)
    await state.set_state(CashbackStates.waiting_confirmation_state)
    await msg.answer(text=CashbackTexts.payment_data_action, reply_markup=CashbackKeyboard.send_to_review)


# ─── Шаг 5: Отправка всего в канал ─────────────────────────────────────────
@bot_router.callback_query(F.data == "send_to_review", CashbackStates.waiting_confirmation_state)
async def send_to_review_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    if not submit_guard.acquire(user.id):
        await clbck.answer("Заявка уже отправляется, подождите")
        return

    try:
        data = await state.get_data()

        # сначала заявка в канал, только потом подтверждение пользователю:
        # при обратном порядке падение edit_text отменяло отправку заявки
        async with lock:
            header = await create_texts(user, CashbackTexts.photo_confirmation_for_support)
            await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=header)

            if data.get("review_screenshots"):
                media = [InputMediaPhoto(media=p) for p in data["review_screenshots"]]
                await clbck.bot.send_media_group(chat_id=settings.TELEGRAM.CHANNEL, media=media)

            if data.get("purchase_screenshots"):
                media = [InputMediaPhoto(media=p) for p in data["purchase_screenshots"]]
                await clbck.bot.send_media_group(chat_id=settings.TELEGRAM.CHANNEL, media=media)

            if data.get("payment_data"):
                await clbck.bot.send_message(
                    chat_id=settings.TELEGRAM.CHANNEL,
                    text=f"<b>Данные для перевода:</b>\n{data['payment_data']}",
                )

        await state.clear()

        message = await create_texts(user, CashbackTexts.photo_confirmation_for_user)
        await safe_edit_text(clbck.message, message, reply_markup=go_to_menu, parse_mode="HTML")
    finally:
        submit_guard.release(user.id)


# ─── Кнопка «Назад» ─────────────────────────────────────────────────────────
@bot_router.callback_query(
    F.data == "go_back",
    StateFilter(
        CashbackStates.waiting_review_screenshot_state,
        CashbackStates.waiting_purchase_screenshot_state,
        CashbackStates.waiting_payment_data_state,
        CashbackStates.waiting_confirmation_state,
    ),
)
async def cashback_go_back_handler(clbck: CallbackQuery, state: FSMContext):
    current = await state.get_state()
    data = await state.get_data()
    chat_id = clbck.message.chat.id
    msg_id = clbck.message.message_id

    if current == CashbackStates.waiting_review_screenshot_state:
        # удаляем примеры отзыва
        await _delete_by_ids(clbck.bot, chat_id, data.get("review_media_ids", []))
        # если go_back нажат на сообщении с ошибкой — инструкция отзыва ещё в чате, удаляем её
        if data.get("review_instruction_msg_id") and data["review_instruction_msg_id"] != msg_id:
            await _delete_by_ids(clbck.bot, chat_id, [data["review_instruction_msg_id"]])
        # clbck.message (инструкция или ошибка) заменяем на шаг 1 через edit_text
        await get_cashback_handler(clbck, state)

    elif current == CashbackStates.waiting_purchase_screenshot_state:
        # удаляем примеры покупки
        await _delete_by_ids(clbck.bot, chat_id, data.get("purchase_media_ids", []))
        # если go_back нажат на сообщении с ошибкой — инструкция покупки ещё в чате, удаляем её
        if data.get("purchase_instruction_msg_id") and data["purchase_instruction_msg_id"] != msg_id:
            await _delete_by_ids(clbck.bot, chat_id, [data["purchase_instruction_msg_id"]])
        # удаляем примеры отзыва и инструкцию отзыва (будут отправлены заново)
        await _delete_by_ids(clbck.bot, chat_id, data.get("review_media_ids", []))
        await _delete_by_ids(clbck.bot, chat_id, [data["review_instruction_msg_id"]] if data.get("review_instruction_msg_id") else [])
        # review_left_handler удалит clbck.message и отправит шаг 2 заново
        await review_left_handler(clbck, state)

    elif current == CashbackStates.waiting_payment_data_state:
        # удаляем примеры покупки
        await _delete_by_ids(clbck.bot, chat_id, data.get("purchase_media_ids", []))
        # если go_back нажат на сообщении с ошибкой — инструкция реквизитов ещё в чате, удаляем её
        if data.get("payment_instruction_msg_id") and data["payment_instruction_msg_id"] != msg_id:
            await _delete_by_ids(clbck.bot, chat_id, [data["payment_instruction_msg_id"]])
        await clbck.message.delete()
        await _show_purchase_screenshot_step(clbck.message, state)

    elif current == CashbackStates.waiting_confirmation_state:
        # удаляем оригинальную инструкцию реквизитов (остаётся в чате после ввода данных)
        if data.get("payment_instruction_msg_id"):
            await _delete_by_ids(clbck.bot, chat_id, [data["payment_instruction_msg_id"]])
        await state.set_state(CashbackStates.waiting_payment_data_state)
        await clbck.message.edit_text(text=CashbackTexts.payment_data_instruction, reply_markup=go_back)
        await state.update_data(payment_instruction_msg_id=clbck.message.message_id)


# ─── Предупреждения о неверном типе контента ────────────────────────────────
@bot_router.message(
    F.content_type.in_([CT.VIDEO, CT.TEXT]),
    StateFilter(
        CashbackStates.waiting_review_screenshot_state,
        CashbackStates.waiting_purchase_screenshot_state,
    ),
)
async def cashback_wrong_photo_handler(msg: Message):
    await msg.answer(text=CashbackTexts.wrong_content_photo, reply_markup=go_back)


@bot_router.message(
    F.content_type.in_([CT.PHOTO, CT.VIDEO]),
    CashbackStates.waiting_payment_data_state,
)
async def cashback_wrong_text_handler(msg: Message):
    await msg.answer(text=CashbackTexts.wrong_content_text, reply_markup=go_back)


# ─── Вспомогательные функции ─────────────────────────────────────────────────
def _extract_photos(msg: Message, album: list[Message] | None) -> list[str]:
    if album:
        return [m.photo[-1].file_id for m in album if m.photo]
    return [msg.photo[-1].file_id] if msg.photo else []
