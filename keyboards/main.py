from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from services.translations import translations

def main_keyboard(lang):
    texts = translations[lang]

    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=texts["check"]),
                KeyboardButton(text=texts["migration"])
            ],
            [
                KeyboardButton(text=texts["report"]),
                KeyboardButton(text=texts["contact_support"])
            ],
            [
                KeyboardButton(text=texts["change_language"]),
                KeyboardButton(text=texts["help"])
            ]
        ],
        resize_keyboard=True,
        input_field_placeholder="Choose an option..."
    )