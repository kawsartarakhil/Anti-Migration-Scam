from aiogram.fsm.state import State, StatesGroup


class AnalyzeState(StatesGroup):
    waiting_for_ad = State()