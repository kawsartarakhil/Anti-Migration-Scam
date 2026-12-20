from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def format_keyboard(lang="en", cancel_callback="cancel_analysis"):
    buttons = {
        "en": ["📝 Text", "🖼️ Image", "📄 PDF", "🔗 Website link", "❌ Cancel"],
        "ru": ["📝 Текст", "🖼️ Изображение", "📄 PDF", "🔗 Ссылка на сайт", "❌ Отмена"],
        "tj": ["📝 Матн", "🖼️ Расм", "📄 PDF", "🔗 Пайванди сомона", "❌ Бекор кардан"],
        "fa": ["📝 متن", "🖼️ تصویر", "📄 PDF", "🔗 لینک سایت", "❌ لغو"]
    }

    texts = buttons.get(lang, buttons["en"])

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=texts[0], callback_data="format_text"),
                InlineKeyboardButton(text=texts[1], callback_data="format_image")
            ],
            [
                InlineKeyboardButton(text=texts[2], callback_data="format_pdf"),
                InlineKeyboardButton(text=texts[3], callback_data="format_link")
            ],
            [
                InlineKeyboardButton(text=texts[4], callback_data=cancel_callback)
            ]
        ]
    )