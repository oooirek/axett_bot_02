from aiogram import Router

from src.router.handlers.base.handlers import bot_router as base_router
from src.router.handlers.video_instruction.handlers import bot_router as video_instruction_router
from src.router.handlers.cashback.handlers import bot_router as cashback_router
from src.router.handlers.report_problem.handlers import bot_router as report_problem_router
from src.router.handlers.support.handlers import bot_router as support_router


bot_router = Router()

bot_router.include_routers(
    base_router,
    video_instruction_router,
    cashback_router,
    report_problem_router,
    support_router,
)