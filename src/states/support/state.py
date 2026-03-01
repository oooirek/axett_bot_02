from aiogram.fsm.state import StatesGroup, State


class AskToSupportStates(StatesGroup):
    waiting_question_state = State()
    waiting_confirmation_state = State()
