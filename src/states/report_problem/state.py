from aiogram.fsm.state import StatesGroup, State

from src.texts.report_problem.text import ReportProblemTexts


class ReportProblemStates(StatesGroup):
    fill_problem_form_state = State()
    waiting_text_state = State()
    waiting_photo_state = State()
    waiting_video_state = State()
    confirm_problem_form_state = State()

    texts = {
        "ReportProblemStates:waiting_text_state": ReportProblemTexts.waiting_text,
        "ReportProblemStates:waiting_photo_state": ReportProblemTexts.waiting_photo,
        "ReportProblemStates:waiting_video_state": ReportProblemTexts.waiting_video,
    }
