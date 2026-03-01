from aiogram.fsm.state import StatesGroup, State

from src.texts.cashback.text import CashbackTexts


class CashbackStates(StatesGroup):
    waiting_review_confirm_state = State()               # Шаг 1: ждём клик «Отзыв оставлен»
    waiting_review_screenshot_state = State()            # Шаг 2: ждём фото скриншота отзыва
    waiting_review_screenshot_confirm_state = State()    # Шаг 2.5: фото получено, подтвердить или переотправить
    waiting_purchase_screenshot_state = State()          # Шаг 3: ждём фото скриншота покупки
    waiting_purchase_screenshot_confirm_state = State()  # Шаг 3.5: фото получено, подтвердить или переотправить
    waiting_payment_data_state = State()                 # Шаг 4: ждём текст с реквизитами
    waiting_confirmation_state = State()                 # Шаг 5: подтверждение перед отправкой

    texts = {
        "CashbackStates:waiting_review_confirm_state": CashbackTexts.review_instruction,
        "CashbackStates:waiting_review_screenshot_state": CashbackTexts.review_screenshot_instruction,
        "CashbackStates:waiting_purchase_screenshot_state": CashbackTexts.purchase_screenshot_instruction,
        "CashbackStates:waiting_payment_data_state": CashbackTexts.payment_data_instruction,
    }
