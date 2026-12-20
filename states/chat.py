from aiogram.fsm.state import State, StatesGroup

class ChatState(StatesGroup):
    waiting_for_message = State()