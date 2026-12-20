
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def reports_keyboard(reports, lang="en"):
    buttons = []

    labels = {
        "en": "Report",
        "ru": "Жалоба",
        "tj": "Ҳисобот",
        "fa": "گزارش",
        "uz": "Hisobot",
        "ky": "Билдирүү",
        "kk": "Есеп",
        "zh": "举报",
        "tr": "Bildirim"
    }

    statuses = {
        "UNDER_REVIEW": {
            "en": "Under review",
            "ru": "На рассмотрении",
            "tj": "Дар баррасӣ",
            "fa": "در حال بررسی",
            "uz": "Ko'rib chiqilmoqda",
            "ky": "Каралууда",
            "kk": "Қаралуда",
            "zh": "审核中",
            "tr": "İnceleniyor"
        },
        "SUSPICIOUS": {
            "en": "Suspicious",
            "ru": "Подозрительно",
            "tj": "Шубҳанок",
            "fa": "مشکوک",
            "uz": "Shubhali",
            "ky": "Шектүү",
            "kk": "Күдікті",
            "zh": "可疑",
            "tr": "Şüpheli"
        },
        "UNVERIFIED": {
            "en": "Unverified",
            "ru": "Не проверено",
            "tj": "Тасдиқнашуда",
            "fa": "تأییدنشده",
            "uz": "Hali tekshirilmagan",
            "ky": "Текшериле элек",
            "kk": "Тексерілмеген",
            "zh": "尚未核实",
            "tr": "Doğrulanmadı"
        },
        "RESOLVED": {
            "en": "Resolved",
            "ru": "Решено",
            "tj": "Ҳал шуд",
            "fa": "حل‌شده",
            "uz": "Hal qilindi",
            "ky": "Чечилди",
            "kk": "Шешілді",
            "zh": "已解决",
            "tr": "Çözüldü"
        }
    }

    for report in reports:
        status = report["status"]

        buttons.append([
            InlineKeyboardButton(
                text=f"{labels.get(lang, labels['en'])} #{report['id']} - {statuses.get(status, {}).get(lang, status)}",
                callback_data=f"select_report_{report['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def review_status_keyboard(report_id, lang="en"):
    statuses = {
        "UNDER_REVIEW": {
            "en": "🔄 Under Review",
            "ru": "🔄 На рассмотрении",
            "tj": "🔄 Дар баррасӣ",
            "fa": "🔄 در حال بررسی",
            "uz": "🔄 Ko'rib chiqilmoqda",
            "ky": "🔄 Каралууда",
            "kk": "🔄 Қаралуда",
            "zh": "🔄 审核中",
            "tr": "🔄 İnceleniyor"
        },
        "SUSPICIOUS": {
            "en": "🚨 Suspicious",
            "ru": "🚨 Подозрительно",
            "tj": "🚨 Шубҳанок",
            "fa": "🚨 مشکوک",
            "uz": "🚨 Shubhali",
            "ky": "🚨 Шектүү",
            "kk": "🚨 Күдікті",
            "zh": "🚨 可疑",
            "tr": "🚨 Şüpheli"
        },
        "UNVERIFIED": {
            "en": "❔ Unverified",
            "ru": "❔ Не проверено",
            "tj": "❔ Тасдиқнашуда",
            "fa": "❔ تأییدنشуда",
            "uz": "❔ Hali tekshirilmagan",
            "ky": "❔ Текшериле элек",
            "kk": "❔ Тексерілмеген",
            "zh": "❔ 尚未核实",
            "tr": "❔ Doğrulanmadı"
        },
        "RESOLVED": {
            "en": "✅ Resolved",
            "ru": "✅ Решено",
            "tj": "✅ Ҳал шуд",
            "fa": "✅ حل‌شده",
            "uz": "✅ Hal qilindi",
            "ky": "✅ Чечилди",
            "kk": "✅ Шешілді",
            "zh": "✅ 已解决",
            "tr": "✅ Çözüldü"
        }
    }

    buttons = []

    for status, translations_by_lang in statuses.items():
        buttons.append([
            InlineKeyboardButton(
                text=translations_by_lang.get(lang, translations_by_lang["en"]),
                callback_data=f"status_{report_id}_{status}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
