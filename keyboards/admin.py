
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def admin_keyboard(lang="en"):
    texts = {
        "en": ["📋 Reports", "📂 All Reports", "🔍 Review Report", "📊 Statistics", "❓ Help", "👤 User menu"],
        "ru": ["📋 Жалобы", "📂 Все жалобы", "🔍 Проверить жалобу", "📊 Статистика", "❓ Помощь", "👤 Меню пользователя"],
        "tj": ["📋 Ҳисоботҳо", "📂 Ҳамаи ҳисоботҳо", "🔍 Баррасии ҳисобот", "📊 Омор", "❓ Ёрӣ", "👤 Менюи корбар"],
        "fa": ["📋 گزارش‌ها", "📂 همه گزارش‌ها", "🔍 بررسی گزارش", "📊 آمار", "❓ راهنما", "👤 منوی کاربر"],
        "uz": ["📋 Hisobotlar", "📂 Barcha hisobotlar", "🔍 Hisobotni ko'rib chiqish", "📊 Statistika", "❓ Yordam", "👤 Foydalanuvchi menyusi"],
        "ky": ["📋 Билдирүүлөр", "📂 Бардык билдирүүлөр", "🔍 Билдирүүнү кароо", "📊 Статистика", "❓ Жардам", "👤 Колдонуучу менюсу"],
        "kk": ["📋 Есептер", "📂 Барлық есептер", "🔍 Есепті қарау", "📊 Статистика", "❓ Көмек", "👤 Пайдаланушы мәзірі"],
        "zh": ["📋 举报", "📂 所有举报", "🔍 审核举报", "📊 统计", "❓ 帮助", "👤 用户菜单"],
        "tr": ["📋 Bildirimler", "📂 Tüm Bildirimler", "🔍 Bildirimi İncele", "📊 İstatistikler", "❓ Yardım", "👤 Kullanıcı Menüsü"]
    }

    labels = texts.get(lang, texts["en"])

    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=labels[0]),
                KeyboardButton(text=labels[1])
            ],
            [
                KeyboardButton(text=labels[2]),
                KeyboardButton(text=labels[3])
            ],
            [
                KeyboardButton(text=labels[4])
            ],
            [
                KeyboardButton(text=labels[5])
            ]
        ],
        resize_keyboard=True
    )
