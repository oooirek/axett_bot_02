import logging
from asyncio import Lock

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InputMediaPhoto, InputMediaVideo, Message
from aiogram.types import ContentType as CT

from src.environ.settings import settings
from src.keyboards.main_keyboards import go_back, go_to_menu, create_keyboard
from src.keyboards.report_problem.keyboard import ReportProblemKeyboard
from src.states.report_problem.state import ReportProblemStates
from src.texts import create_texts, go_to_profile_txt, max_photo_count_warning_txt
from src.texts.report_problem.text import ReportProblemTexts
from src.utils.guard import SubmitGuard
from src.utils.messages import safe_edit_text

bot_router = Router()
lock = Lock()
submit_guard = SubmitGuard()


@bot_router.callback_query(F.data == "report_problem")
async def report_problem_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    await state.set_state(ReportProblemStates.fill_problem_form_state)

    message = await create_texts(user, ReportProblemTexts.report_problem)
    await clbck.message.edit_text(text=message, reply_markup=ReportProblemKeyboard.start_fill_form)


@bot_router.callback_query(F.data == "start_fill_form", ReportProblemStates.fill_problem_form_state)
async def start_fill_form_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    next_state = ReportProblemStates.waiting_text_state
    await state.set_state(next_state)

    message = await create_texts(user, ReportProblemStates.texts[next_state])
    await clbck.message.edit_text(text=message, reply_markup=go_back)
    await state.update_data(text_instruction_msg_id=clbck.message.message_id)


@bot_router.message(F.text, ReportProblemStates.waiting_text_state)
async def description_process_handler(msg: types.Message, state: FSMContext):
    user = msg.from_user
    await state.update_data(text_problem=msg.text)
    next_state = ReportProblemStates.waiting_photo_state
    await state.set_state(next_state)

    message = await create_texts(user, ReportProblemStates.texts[next_state])
    instruction_msg = await msg.answer(text=message, reply_markup=go_back)
    await state.update_data(photo_instruction_msg_id=instruction_msg.message_id)


@bot_router.message(F.content_type.in_([CT.PHOTO]), ReportProblemStates.waiting_photo_state)
async def photo_process_handler(msg: Message, state: FSMContext, album: list[Message] = None):
    user = msg.from_user
    photos = []
    if not album:
        if msg.photo:
            photos = [msg.photo[-1].file_id]
    else:
        for message in album:
            if message.photo:
                photos.append(message.photo[-1].file_id)

    if len(photos) > 3:
        message = await create_texts(user, max_photo_count_warning_txt)
        await msg.answer(text=message, reply_markup=go_back)
        return

    await state.update_data(photos=photos)
    next_state = ReportProblemStates.waiting_video_state
    await state.set_state(next_state)

    message = await create_texts(user, ReportProblemStates.texts[next_state])
    instruction_msg = await msg.answer(text=message, reply_markup=go_back)
    await state.update_data(video_instruction_msg_id=instruction_msg.message_id)


@bot_router.message(F.content_type.in_([CT.VIDEO]), ReportProblemStates.waiting_video_state)
async def video_process_handler(msg: Message, state: FSMContext):
    user = msg.from_user
    await state.update_data(video=msg.video.file_id)
    await state.set_state(ReportProblemStates.confirm_problem_form_state)

    message = await create_texts(user, ReportProblemTexts.problem_form_action)
    await msg.answer(text=message, reply_markup=ReportProblemKeyboard.send_problem_form)


@bot_router.callback_query(F.data == "send_problem_form", ReportProblemStates.confirm_problem_form_state)
async def send_to_channel_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    if not submit_guard.acquire(user.id):
        await clbck.answer("Анкета уже отправляется, подождите")
        return

    try:
        data = await state.get_data()
        # .get() вместо [] — при гонке двойного клика данные могут быть уже очищены
        if not data.get("text_problem") or not data.get("photos") or not data.get("video"):
            logging.warning("Анкета пользователя %s неполная, отправка отменена: %s", user.id, list(data))
            await clbck.answer("Анкета не заполнена до конца, начните заново")
            await state.clear()
            return

        problem_txt = f"<b>Описание предполагаемого дефекта:</b>\n{data['text_problem']}."
        media = [InputMediaPhoto(media=photo) for photo in data["photos"]]
        media.append(InputMediaVideo(media=data["video"]))

        # сначала анкета в канал, потом подтверждение пользователю:
        # при обратном порядке падение edit_text отменяло отправку анкеты
        async with lock:
            message = await create_texts(user, ReportProblemTexts.confirm_problem_for_support)
            await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=message)
            await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=problem_txt)
            await clbck.bot.send_media_group(chat_id=settings.TELEGRAM.CHANNEL, media=media)

            profile_message = await create_texts(user, go_to_profile_txt)
            keyboard = await create_keyboard(user)

            try:
                await clbck.bot.send_message(
                    chat_id=settings.TELEGRAM.CHANNEL, text=profile_message, reply_markup=keyboard
                )
            except TelegramBadRequest as e:
                logging.error("Не удалось отправить ссылку на профиль: %s", e)
                await clbck.bot.send_message(
                    chat_id=settings.TELEGRAM.CHANNEL,
                    text=(
                        f"<b>Предупреждение:</b>\n- у пользователя {user.full_name} "
                        "отсутствует username и выключена опция пересылки сообщений\n"
                    ),
                )

        await state.clear()

        message = await create_texts(user, ReportProblemTexts.confirm_problem_form_for_user)
        await safe_edit_text(clbck.message, message, reply_markup=go_to_menu)
    finally:
        submit_guard.release(user.id)


# ─── Кнопка «Назад» ─────────────────────────────────────────────────────────
@bot_router.callback_query(
    F.data == "go_back",
    StateFilter(
        ReportProblemStates.waiting_text_state,
        ReportProblemStates.waiting_photo_state,
        ReportProblemStates.waiting_video_state,
        ReportProblemStates.confirm_problem_form_state,
    ),
)
async def report_problem_go_back_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    current_state = await state.get_state()
    data = await state.get_data()
    msg_id = clbck.message.message_id
    chat_id = clbck.message.chat.id

    # маппинг: состояние → ключ сохранённой инструкции
    instruction_keys = {
        ReportProblemStates.waiting_text_state: "text_instruction_msg_id",
        ReportProblemStates.waiting_photo_state: "photo_instruction_msg_id",
        ReportProblemStates.waiting_video_state: "video_instruction_msg_id",
    }

    # если go_back нажат на сообщении с ошибкой — удаляем оригинальную инструкцию
    key = instruction_keys.get(current_state)
    if key and data.get(key) and data[key] != msg_id:
        try:
            await clbck.bot.delete_message(chat_id=chat_id, message_id=data[key])
        except Exception:
            pass

    if current_state == ReportProblemStates.waiting_text_state:
        # возвращаемся к вводному экрану с кнопкой «Заполнить анкету»
        await state.set_state(ReportProblemStates.fill_problem_form_state)
        message = await create_texts(user, ReportProblemTexts.report_problem)
        await clbck.message.edit_text(text=message, reply_markup=ReportProblemKeyboard.start_fill_form)
    else:
        # для остальных состояний — ищем предыдущее и показываем его инструкцию
        previous = None
        for step in ReportProblemStates.__all_states__:
            if step.state == current_state:
                await state.set_state(previous)
                message = await create_texts(user, ReportProblemStates.texts[previous.state])
                await clbck.message.edit_text(text=message, reply_markup=go_back)
                return
            previous = step


# ─── Предупреждения о неверном типе контента ────────────────────────────────
@bot_router.message(F.content_type.in_([CT.PHOTO, CT.TEXT]), ReportProblemStates.waiting_video_state)
async def report_send_video_warning(msg: types.Message):
    user = msg.from_user
    message = await create_texts(user, ReportProblemTexts.video_warning)
    await msg.answer(text=message, reply_markup=go_back)


@bot_router.message(F.content_type.in_([CT.VIDEO, CT.TEXT]), ReportProblemStates.waiting_photo_state)
async def report_send_photo_warning(msg: types.Message):
    user = msg.from_user
    message = await create_texts(user, ReportProblemTexts.photo_warning)
    await msg.answer(text=message, reply_markup=go_back)


@bot_router.message(F.content_type.in_([CT.PHOTO, CT.VIDEO]), ReportProblemStates.waiting_text_state)
async def report_send_text_warning(msg: types.Message):
    user = msg.from_user
    message = await create_texts(user, ReportProblemTexts.text_warning)
    await msg.answer(text=message, reply_markup=go_back)
