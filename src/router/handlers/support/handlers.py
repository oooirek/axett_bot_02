import logging
from asyncio import Lock

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from src.environ.settings import settings
from src.keyboards.main_keyboards import go_to_menu, create_keyboard
from src.keyboards.support.keyboard import SupportKeyboard
from src.states.support.state import AskToSupportStates
from src.texts import create_texts, go_to_profile_txt
from src.texts.support.text import SupportTexts

bot_router = Router()
lock = Lock()


@bot_router.callback_query(F.data == "ask_to_support")
async def ask_support_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    await state.set_state(AskToSupportStates.waiting_question_state)

    message = await create_texts(user, SupportTexts.ask_to_support)
    await clbck.message.edit_text(text=message, reply_markup=go_to_menu)


@bot_router.message(F.text, AskToSupportStates.waiting_question_state)
async def question_process_handler(msg: types.Message, state: FSMContext):
    user = msg.from_user
    await state.update_data(question=msg.text)
    await state.set_state(AskToSupportStates.waiting_confirmation_state)

    message = await create_texts(user, SupportTexts.support_action)
    await msg.answer(text=message, reply_markup=SupportKeyboard.send_to_support)


@bot_router.callback_query(F.data == "go_back", AskToSupportStates.waiting_confirmation_state)
async def edit_question_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user

    previous = None
    current_state = await state.get_state()
    for step in AskToSupportStates.__all_states__:
        if step.state == current_state:
            await state.set_state(previous)
            message = await create_texts(user, SupportTexts.ask_to_support)
            await clbck.message.edit_text(text=message, reply_markup=go_to_menu)
            return
        previous = step


@bot_router.callback_query(F.data == "send_to_support", AskToSupportStates.waiting_confirmation_state)
async def send_question_to_support_handler(clbck: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user = clbck.from_user

    message = await create_texts(user, SupportTexts.confirmation_for_user)
    await clbck.message.edit_text(text=message, reply_markup=go_to_menu)

    async with lock:
        message = await create_texts(user, SupportTexts.confirmation_for_support)
        await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=message)
        await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=f"<b>Вопрос:</b>\n{data['question']}")

        profile_message = await create_texts(user, go_to_profile_txt)
        keyboard = await create_keyboard(user)

        try:
            await clbck.bot.send_message(chat_id=settings.TELEGRAM.CHANNEL, text=profile_message, reply_markup=keyboard)
        except TelegramBadRequest as e:
            logging.error(f"TelegramBadRequest: {e}")
            await clbck.bot.send_message(
                chat_id=settings.TELEGRAM.CHANNEL,
                text=(
                    f"<b>Предупреждение:</b>\n- у пользователя {user.full_name} "
                    "отсутствует username и выключена опция пересылки сообщений\n"
                ),
            )
        except Exception as e:
            logging.error(f"Error: {e}")
        finally:
            await state.clear()
