
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

language_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🇹🇯 Тоҷикӣ", callback_data="lang_tj"),
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")
        ],
        [
            InlineKeyboardButton(text="🇺🇸 English", callback_data="lang_en"),
            InlineKeyboardButton(text="🇦🇫 فارسی", callback_data="lang_fa")
        ],
        [
            InlineKeyboardButton(
                text="🌐 More languages",
                callback_data="more_languages"
            )
        ]
    ]
)

more_languages_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🇺🇿 O‘zbekcha", callback_data="lang_uz"),
            InlineKeyboardButton(text="🇰🇬 Кыргызча", callback_data="lang_ky")
        ],
        [
            InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="lang_kk"),
            InlineKeyboardButton(text="🇨🇳 中文", callback_data="lang_zh")
        ],
        [
            InlineKeyboardButton(text="🇹🇷 Türkçe", callback_data="lang_tr")
        ],
        [
            InlineKeyboardButton(
                text="⬅️ Back",
                callback_data="back_to_languages"
            )
        ]
    ]
)
