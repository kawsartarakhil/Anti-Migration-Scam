from aiogram.fsm.state import State, StatesGroup


class ReportState(StatesGroup):
    waiting_for_format = State()
    waiting_for_report = State()
    waiting_for_confirmation = State()