from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from src.keyboards.video_instruction.keyboard import VideoInstructionKeyboard
from src.states.video_instruction.state import VideoInstructionStates
from src.texts import create_texts
from src.texts.video_instruction.text import VideoInstructionTexts

bot_router = Router()


@bot_router.callback_query(F.data == "get_video_instruction")
async def get_video_instruction_handler(clbck: CallbackQuery, state: FSMContext):
    user = clbck.from_user
    await state.set_state(VideoInstructionStates.get_video_instruction_state)

    message = await create_texts(user, VideoInstructionTexts.get_video_instruction)
    await clbck.message.edit_text(text=message, reply_markup=VideoInstructionKeyboard.main)
