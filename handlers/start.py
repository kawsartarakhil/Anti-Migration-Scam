
from aiogram import Router, F
from aiogram.filters import CommandStart,Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

from keyboards.language import language_keyboard,more_languages_keyboard
from keyboards.main import main_keyboard
from states.analyze import AnalyzeState

from services.translations import translations
from services.detection import detect_warnings
from services.ai_analysis import analyze_with_ai

from states.report import ReportState
from database import get_all_reports, get_report_by_id, get_report_stats, save_analysis, save_user, get_user_language, save_report, update_report_status
from config import user_languages, ADMIN_ID
from database import get_pending_reports

import os
import re
import tempfile
import asyncio

from services.file_reader import extract_content
from keyboards.formats import format_keyboard
from keyboards.admin import admin_keyboard
from keyboards.review import reports_keyboard, review_status_keyboard
from services.migration_info import migration_info

from services.ai_chat import chat_with_ai, clear_chat_history


router = Router()

def is_admin(message: Message):
    return message.from_user.id == ADMIN_ID


async def notify_reporter(bot, report_id, status):
    report = await get_report_by_id(report_id)

    if not report:
        return

    user_id = report["telegram_id"]
    lang = await get_user_language(user_id)

    if lang not in translations:
        lang = "en"

    status_texts = {
    "UNDER_REVIEW": {
        "en": "Under review",
        "ru": "На рассмотрении",
        "tj": "Дар ҳоли баррасӣ",
        "fa": "در حال بررسی",
        "uz": "Ko'rib chiqilmoqda",
        "ky": "Билдирүү каралууда",
        "kk": "Есеп қаралуда",
        "zh": "正在审核",
        "tr": "İnceleniyor"
    },
    "SUSPICIOUS": {
        "en": "Suspicious",
        "ru": "Подозрительное",
        "tj": "Шубҳанок",
        "fa": "مشکوک",
        "uz": "Shubhali",
        "ky": "Шектүү",
        "kk": "Күдікті",
        "zh": "可疑",
        "tr": "Şüpheli"
    },
    "UNVERIFIED": {
        "en": "Not yet verified",
        "ru": "Пока не подтверждено",
        "tj": "Ҳанӯз тасдиқ нашудааст",
        "fa": "هنوز تأیید نشده",
        "uz": "Hali tekshirilmagan",
        "ky": "Азырынча текшериле элек",
        "kk": "Әлі тексерілмеген",
        "zh": "尚未核实",
        "tr": "Henüz doğrulanmadı"
    },
    "RESOLVED": {
        "en": "Resolved",
        "ru": "Решено",
        "tj": "Ҳал карда шуд",
        "fa": "حل شده",
        "uz": "Hal qilindi",
        "ky": "Маселе чечилди",
        "kk": "Мәселе шешілді",
        "zh": "问题已解决",
        "tr": "Çözüldü"
    }
}

    labels = status_texts.get(status, {})
    status_label = labels.get(lang, labels.get("en", status))

    messages = {
    "en": f"Your submitted report has been reviewed.\nStatus: {status_label}",
    "ru": f"Ваше сообщение рассмотрено.\nСтатус: {status_label}",
    "tj": f"Дархости шумо баррасӣ шуд.\nВазъият: {status_label}",
    "fa": f"گزارش ارسال‌شده شما بررسی شد.\nوضعیت: {status_label}",
    "uz": f"Yuborgan xabaringiz ko'rib chiqildi.\nHolati: {status_label}",
    "ky": f"Сиздин билдирүүңүз каралды.\nСтатус: {status_label}",
    "kk": f"Сіздің есебіңіз қаралды.\nМәртебесі: {status_label}",
    "zh": f"您提交的举报已审核。\n状态：{status_label}",
    "tr": f"Gönderdiğiniz bildirim incelendi.\nDurum: {status_label}"
}

    try:
        await bot.send_message(
            chat_id=user_id,
            text=messages.get(lang, messages["en"])
        )
    except Exception as e:
        print(f"Notification Error: {e}")


async def wrong_format(message: Message, selected_format):
    lang = user_languages.get(message.from_user.id, "en")
    texts = translations.get(lang, translations["en"])
    format_names = {
        "text": "Text",
        "image": "Image",
        "pdf": "PDF",
        "link": "Website link"
    }

    await message.answer(
        texts["wrong_format"].format(
            format=format_names.get(selected_format, "Unknown")
        )
    )

def report_result_keyboard(lang):
    texts = translations[lang]

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=texts["report_offer_button"],
                    callback_data="report_analysis"
                )
            ],
            [
                InlineKeyboardButton(
                    text=texts["skip_report_button"],
                    callback_data="skip_report"
                )
            ]
        ]
    )

async def analyze_ad(message, state, ad_text):
    lang = user_languages.get(message.from_user.id, "en")

    if lang not in translations:
        lang = "en"

    if ad_text.startswith((
        "Could not",
        "Invalid or unsafe",
        "Website redirects",
        "This link",
        "Website is too large"
    )):
        await message.answer(ad_text)
        await state.clear()
        return

    if len(ad_text.strip()) < 20:
        messages = {
            "en": "The extracted advertisement is too short to analyze. Please send a more complete advertisement.",
            "ru": "Извлечённый текст объявления слишком короткий. Отправьте более полный текст.",
            "tj": "Матни эълони гирифташуда хеле кӯтоҳ аст. Лутфан матни пурратар фиристед.",
            "fa": "متن استخراج‌شده آگهی خیلی کوتاه است. لطفاً متن کامل‌تری ارسال کنید.",
            "uz": "Ajratib olingan e'lon matni juda qisqa. Iltimos, to'liqroq matn yuboring.",
            "ky": "Жарнамадан алынган текст өтө кыска. Толугураак текст жөнөтүңүз.",
            "kk": "Жарнамадан алынған мәтін тым қысқа. Толығырақ мәтін жіберіңіз.",
            "zh": "提取的招聘广告文本太短，请发送更完整的内容。",
            "tr": "Çıkarılan iş ilanı metni çok kısa. Lütfen daha kapsamlı bir metin gönderin."
        }

        await message.answer(messages[lang])
        await state.clear()
        return

    if len(ad_text) > 15000:
        ad_text = ad_text[:15000]

    await message.answer(translations[lang]["analyzing"])

    warnings = detect_warnings(ad_text)

    try:
        ai_result = await analyze_with_ai(ad_text, warnings)
        result = ai_result

    except Exception as e:
        print(f"AI Error: {e}")

        ai_result = translations[lang]["no_ai"]
        result = ai_result

        if warnings:
            result += "\n\nPotential warning signs:\n"

            for warning in warnings:
                result += f"• {warning}\n"

    await save_analysis(
        message.from_user.id,
        ad_text,
        warnings,
        ai_result
    )

    await state.update_data(report_text=ad_text)
    await state.set_state(ReportState.waiting_for_confirmation)

    report_prompts = {
        "en": "Would you like to report this offer?",
        "ru": "Хотите сообщить об этом предложении?",
        "tj": "Оё мехоҳед дар бораи ин пешниҳод хабар диҳед?",
        "fa": "آیا می‌خواهید این پیشنهاد را گزارش دهید؟",
        "uz": "Bu taklif haqida xabar bermoqchimisiz?",
        "ky": "Бул сунуш жөнүндө кабарлагыңыз келеби?",
        "kk": "Бұл ұсыныс туралы хабарлағыңыз келе ме?",
        "zh": "您想举报这个招聘信息吗？",
        "tr": "Bu iş teklifini bildirmek ister misiniz?"
    }

    await message.answer(
        result + "\n\n" + report_prompts[lang],
        reply_markup=report_result_keyboard(lang)
    )



@router.callback_query(
    ReportState.waiting_for_confirmation,
    F.data == "report_analysis"
)
async def report_analysis(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    report_text = data.get("report_text")
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if not report_text:
        not_found = {
        "en": "Advertisement not found.",
        "ru": "Объявление не найдено.",
        "tj": "Эълон ёфт нашуд.",
        "fa": "آگهی پیدا نشد.",
        "uz": "E'lon topilmadi.",
        "ky": "Жарнама табылган жок.",
        "kk": "Жарнама табылмады.",
        "zh": "未找到招聘信息。",
        "tr": "İş ilanı bulunamadı."
    }

        await callback.answer(not_found.get(lang, not_found["en"]), show_alert=True)
        await state.clear()
        return

    await save_report(callback.from_user.id, report_text)

    

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        translations[lang]["report_received"],
        reply_markup=main_keyboard(lang)
    )

    await state.clear()
    submitted = {
    "en": "Report submitted!",
    "ru": "Жалоба отправлена!",
    "tj": "Гузориш фиристода шуд!",
    "fa": "گزارش ارسال شد!",
    "uz": "Shikoyat yuborildi!",
    "ky": "Билдирүү жөнөтүлдү!",
    "kk": "Шағым жіберілді!",
    "zh": "举报已提交！",
    "tr": "Bildirim gönderildi!"
}

    await callback.answer(submitted.get(lang, submitted["en"]))


@router.callback_query(
    ReportState.waiting_for_confirmation,
    F.data == "skip_report"
)
async def skip_report(callback: CallbackQuery, state: FSMContext):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        translations[lang]["back_to_menu"],
        reply_markup=main_keyboard(lang)
    )

    await state.clear()
    await callback.answer()



@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()

    lang = await get_user_language(message.from_user.id)

    if lang is None:
        telegram_lang = message.from_user.language_code or "en"
        telegram_lang = telegram_lang.lower().split("-")[0]

        if telegram_lang in translations:
            lang = telegram_lang
        else:
            lang = "en"

        await save_user(message.from_user.id, lang)

    elif lang not in translations:
        lang = "en"

    user_languages[message.from_user.id] = lang

    if is_admin(message):
        await message.answer(
            translations[lang]["welcome"],
            reply_markup=admin_keyboard(lang)
        )
        return

    texts = translations[lang]

    await message.answer(
        f"{texts['welcome']}\n\n{texts['menu']}",
        reply_markup=main_keyboard(lang)
    )



@router.message(F.text.in_([
    "📋 Reports",
    "📋 Жалобы",
    "📋 Ҳисоботҳо",
    "📋 گزارش‌ها",
    "📋 Hisobotlar",
    "📋 Билдирүүлөр",
    "📋 Есептер",
    "📋 举报",
    "📋 Bildirimler"
]))
async def admin_reports_button(message: Message):
    if not is_admin(message):
        return

    await show_reports(message)


@router.message(F.text.in_([
    "📊 Statistics",
    "📊 Статистика",
    "📊 Омор",
    "📊 آمار",
    "📊 Statistika",
    "📊 Статистика",
    "📊 Статистика",
    "📊 统计",
    "📊 İstatistikler"
]))
async def admin_stats_button(message: Message):
    if not is_admin(message):
        return

    await report_stats(message)


@router.message(F.text.in_([
    translations[lang]["help"] for lang in translations
]))
async def help_button(message: Message):
    await help_command(message)

@router.message(F.text.in_([
    "👤 User menu",
    "👤 Меню пользователя",
    "👤 Менюи корбар",
    "👤 منوی کاربر",
    "👤 Foydalanuvchi menyusi",
    "👤 Колдонуучу менюсу",
    "👤 Пайдаланушы мәзірі",
    "👤 用户菜单",
    "👤 Kullanıcı Menüsü"
]))
async def user_menu(message: Message):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    await message.answer(
        translations[lang]["menu"],
        reply_markup=main_keyboard(lang)
    )


@router.message(F.text.in_([
    "📂 All Reports",
    "📂 Все жалобы",
    "📂 Ҳамаи ҳисоботҳо",
    "📂 همه گزارش‌ها",
    "📂 Barcha hisobotlar",
    "📂 Бардык билдирүүлөр",
    "📂 Барлық есептер",
    "📂 所有举报",
    "📂 Tüm Bildirimler"
]))
async def admin_all_reports_button(message: Message):
    if not is_admin(message):
        return

    await send_all_reports(message, 1)


@router.message(F.text.in_([
    "🔍 Review Report",
    "🔍 Проверить жалобу",
    "🔍 Баррасии ҳисобот",
    "🔍 بررسی گزارش",
    "🔍 Hisobotni ko'rib chiqish",
    "🔍 Билдирүүнү кароо",
    "🔍 Есепті қарау",
    "🔍 审核举报",
    "🔍 Bildirimi İncele"
]))
async def admin_review_button(message: Message):
    if not is_admin(message):
        return

    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    reports = await get_all_reports(1)

    if not reports:
        messages = {
    "en": "No reports to review.",
    "ru": "Нет жалоб для рассмотрения.",
    "tj": "Ҳисоботе барои баррасӣ нест.",
    "fa": "گزارشی برای بررسی وجود ندارد.",
    "uz": "Ko'rib chiqish uchun hisobotlar yo'q.",
    "ky": "Карап чыгуу үчүн билдирүүлөр жок.",
    "kk": "Қарауға арналған есептер жоқ.",
    "zh": "没有待审核的举报。",
    "tr": "İncelenecek bildirim yok."
}

        await message.answer(messages[lang])
        return

    prompts = {
    "en": "Select a report to review:",
    "ru": "Выберите жалобу для рассмотрения:",
    "tj": "Ҳисоботро барои баррасӣ интихоб кунед:",
    "fa": "گزارشی را برای بررسی انتخاب کنید:",
    "uz": "Ko'rib chiqish uchun hisobotni tanlang:",
    "ky": "Карап чыгуу үчүн билдирүүнү тандаңыз:",
    "kk": "Қарау үшін есепті таңдаңыз:",
    "zh": "请选择要审核的举报：",
    "tr": "İncelemek için bir bildirim seçin:"
}

    await message.answer(
        prompts[lang],
        reply_markup=reports_keyboard(reports, lang)
    )

@router.callback_query(F.data.startswith("lang_"))
async def select_language(callback: CallbackQuery):
    lang = callback.data.split("_")[1]

    if lang not in translations:
        await callback.answer("Invalid language.", show_alert=True)
        return

    user_languages[callback.from_user.id] = lang
    await save_user(callback.from_user.id, lang)

    texts = translations[lang]

    if is_admin(callback):
        await callback.message.answer(
            texts["welcome"],
            reply_markup=admin_keyboard(lang)
        )
    else:
        await callback.message.answer(
            f"{texts['welcome']}\n\n{texts['menu']}",
            reply_markup=main_keyboard(lang)
        )

    await callback.answer()

@router.message(Command("language"))
@router.message(F.text.in_([
    translations[lang]["change_language"] for lang in translations
]))
async def change_language(message: Message):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    texts = translations.get(lang, translations["en"])

    await message.answer(
        texts["change_language"],
        reply_markup=language_keyboard
    )


@router.callback_query(F.data.startswith("select_report_"))
async def select_report(callback: CallbackQuery):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if callback.from_user.id != ADMIN_ID:
        errors = {
            "en": "Not authorized.",
            "ru": "Нет доступа.",
            "tj": "Шумо иҷозат надоред.",
            "fa": "شما مجاز نیستید.",
            "uz": "Sizga ruxsat berilmagan.",
            "ky": "Сизге уруксат жок.",
            "kk": "Сізге рұқсат жоқ.",
            "zh": "您无权执行此操作。",
            "tr": "Yetkiniz yok."
        }
        await callback.answer(errors[lang], show_alert=True)
        return

    try:
        report_id = int(callback.data.split("_")[2])

        if report_id < 1:
            raise ValueError

    except (IndexError, ValueError):
        await callback.answer(
            translations[lang]["invalid_report"],
            show_alert=True
        )
        return

    messages = {
        "en": f"Choose a status for Report #{report_id}:",
        "ru": f"Выберите статус жалобы #{report_id}:",
        "tj": f"Ҳолати ҳисоботи #{report_id}-ро интихоб кунед:",
        "fa": f"وضعیت گزارش #{report_id} را انتخاب کنید:",
        "uz": f"#{report_id}-hisobot uchun holatni tanlang:",
        "ky": f"#{report_id}-билдирүүсү үчүн статусту тандаңыз:",
        "kk": f"#{report_id}-есеп үшін мәртебені таңдаңыз:",
        "zh": f"请选择举报 #{report_id} 的状态：",
        "tr": f"#{report_id} numaralı bildirim için bir durum seçin:"
    }

    await callback.message.answer(
        messages.get(lang, messages["en"]),
        reply_markup=review_status_keyboard(report_id, lang)
    )

    await callback.answer()




@router.callback_query(F.data.startswith("status_"))
async def select_report_status(callback: CallbackQuery):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if callback.from_user.id != ADMIN_ID:
        errors = {
            "en": "Not authorized.",
            "ru": "Нет доступа.",
            "tj": "Шумо иҷозат надоред.",
            "fa": "شما مجاز نیستید.",
            "uz": "Sizga ruxsat berilmagan.",
            "ky": "Сизге уруксат жок.",
            "kk": "Сізге рұқсат жоқ.",
            "zh": "您无权执行此操作。",
            "tr": "Yetkiniz yok."
        }
        await callback.answer(errors[lang], show_alert=True)
        return

    try:
        parts = callback.data.split("_")
        report_id = int(parts[1])

        if report_id < 1:
            raise ValueError

        status = "_".join(parts[2:])

    except (IndexError, ValueError):
        errors = {
            "en": "Invalid report data.",
            "ru": "Неверные данные жалобы.",
            "tj": "Маълумоти ҳисобот нодуруст аст.",
            "fa": "اطلاعات گزارش نامعتبر است.",
            "uz": "Hisobot ma'lumotlari noto'g'ri.",
            "ky": "Билдирүүнүн маалыматы туура эмес.",
            "kk": "Есеп деректері қате.",
            "zh": "举报数据无效。",
            "tr": "Bildirim verileri geçersiz."
        }
        await callback.answer(errors[lang], show_alert=True)
        return

    allowed_statuses = [
        "UNDER_REVIEW",
        "SUSPICIOUS",
        "UNVERIFIED",
        "RESOLVED"
    ]

    if status not in allowed_statuses:
        errors = {
            "en": "Invalid report status.",
            "ru": "Неверный статус жалобы.",
            "tj": "Ҳолати ҳисобот нодуруст аст.",
            "fa": "وضعیت گزارش نامعتبر است.",
            "uz": "Hisobot holati noto'g'ri.",
            "ky": "Билдирүүнүн статусу туура эмес.",
            "kk": "Есеп мәртебесі қате.",
            "zh": "举报状态无效。",
            "tr": "Bildirim durumu geçersiz."
        }
        await callback.answer(errors[lang], show_alert=True)
        return

    updated = await update_report_status(report_id, status)

    if not updated:
        errors = {
            "en": "Report not found.",
            "ru": "Жалоба не найдена.",
            "tj": "Ҳисобот ёфт нашуд.",
            "fa": "گزارش پیدا نشد.",
            "uz": "Hisobot topilmadi.",
            "ky": "Билдирүү табылган жок.",
            "kk": "Есеп табылмады.",
            "zh": "未找到举报。",
            "tr": "Bildirim bulunamadı."
        }
        await callback.answer(errors.get(lang, errors["en"]), show_alert=True)
        return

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
            "zh": "未经核实",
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

    status_text = statuses.get(status, {}).get(lang, status)

    messages = {
        "en": f"✅ Report #{report_id} updated to {status_text}.",
        "ru": f"✅ Статус жалобы #{report_id} изменён: {status_text}.",
        "tj": f"✅ Ҳолати ҳисоботи #{report_id} тағйир ёфт: {status_text}.",
        "fa": f"✅ وضعیت گزارش #{report_id} تغییر کرد: {status_text}.",
        "uz": f"✅ #{report_id}-hisobot holati o'zgartirildi: {status_text}.",
        "ky": f"✅ #{report_id}-билдирүүнүн статусу өзгөртүлдү: {status_text}.",
        "kk": f"✅ #{report_id}-есептің мәртебесі өзгертілді: {status_text}.",
        "zh": f"✅ 举报 #{report_id} 的状态已更新为：{status_text}。",
        "tr": f"✅ #{report_id} numaralı bildirimin durumu {status_text} olarak güncellendi."
    }

    await callback.message.edit_text(messages.get(lang, messages["en"]))

    await notify_reporter(callback.bot, report_id, status)

    confirmations = {
        "en": "Status updated!",
        "ru": "Статус обновлён!",
        "tj": "Ҳолат нав карда шуд!",
        "fa": "وضعیت به‌روزرسانی شد!",
        "uz": "Holat yangilandi!",
        "ky": "Статус жаңыртылды!",
        "kk": "Мәртебе жаңартылды!",
        "zh": "状态已更新！",
        "tr": "Durum güncellendi!"
    }

    await callback.answer(confirmations.get(lang, confirmations["en"]))



@router.message(Command("check"))
@router.message(F.text.in_([
    translations[lang]["check"] for lang in translations
]))
async def check_job(message: Message, state: FSMContext):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    await state.clear()
    await state.set_state(AnalyzeState.waiting_for_ad)

    await message.answer(
        translations[lang]["choose_format"],
        reply_markup=format_keyboard(lang)
    )





@router.callback_query(
    AnalyzeState.waiting_for_ad,
    F.data.startswith("format_")
)
async def select_format(callback: CallbackQuery, state: FSMContext):
    selected_format = callback.data.replace("format_", "")
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    formats = {
        "text": "format_text",
        "image": "format_image",
        "pdf": "format_pdf",
        "link": "format_link"
    }

    if selected_format not in formats:
        invalid_format = {
    "en": "Invalid format.",
    "ru": "Неверный формат.",
    "tj": "Формати нодуруст.",
    "fa": "فرمت نامعتبر است.",
    "uz": "Format noto‘g‘ri.",
    "ky": "Формат туура эмес.",
    "kk": "Формат қате.",
    "zh": "格式无效。",
    "tr": "Geçersiz format."
}

        await callback.answer(invalid_format.get(lang, invalid_format["en"]))
        return

    await state.update_data(selected_format=selected_format)
    format_selected = {
        "en": "Format selected!",
        "ru": "Формат выбран!",
        "tj": "Формат интихоб шуд!",
        "fa": "فرمت انتخاب شد!",
        "uz": "Format tanlandi!",
        "ky": "Формат тандалды!",
        "kk": "Формат таңдалды!",
        "zh": "已选择格式！",
        "tr": "Format seçildi!"
    }

    await callback.answer(format_selected.get(lang, format_selected["en"]))


    await callback.message.answer(
    translations[lang][formats[selected_format]]
)


@router.callback_query(
    AnalyzeState.waiting_for_ad,
    F.data == "cancel_analysis"
)
async def cancel_analysis(callback: CallbackQuery, state: FSMContext):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        translations[lang]["analysis_cancelled"] + "\n\n" +
        translations[lang]["back_to_menu"]
    )

    await callback.answer()



@router.message(Command("report"))
@router.message(F.text.in_([
    translations[lang]["report"] for lang in translations
]))
async def report_offer(message: Message, state: FSMContext):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    await state.clear()
    await state.set_state(ReportState.waiting_for_format)
    await message.answer(
        translations[lang]["choose_format"],
        reply_markup=format_keyboard(lang,"cancel_report")
    )


@router.callback_query(
    ReportState.waiting_for_format,
    F.data.startswith("format_")
)
async def select_report_format(callback: CallbackQuery, state: FSMContext):
    selected_format = callback.data.replace("format_", "")

    formats = {
        "text": "format_text",
        "image": "format_image",
        "pdf": "format_pdf",
        "link": "format_link"
    }

    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if selected_format not in formats:
        await callback.answer(
            translations[lang]["invalid_format"],
            show_alert=True
        )
        return

    await state.update_data(selected_format=selected_format)
    await state.set_state(ReportState.waiting_for_report)

    await callback.message.edit_reply_markup(reply_markup=None)

    await callback.message.answer(
        translations[lang][formats[selected_format]]
    )
    await callback.answer(translations[lang]["format_selected"])


@router.callback_query(
    ReportState.waiting_for_format,
    F.data == "cancel_report"
)
async def cancel_report(callback: CallbackQuery, state: FSMContext):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        translations[lang]["analysis_cancelled"] + "\n\n" +
        translations[lang]["back_to_menu"]
    )
    await callback.answer()


async def save_user_report(message: Message, state: FSMContext, report_text):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    if not report_text or not report_text.strip():
        errors = {
    "en": "Could not extract text. Please try another file.",
    "ru": "Не удалось извлечь текст. Попробуйте другой файл.",
    "tj": "Матн гирифта нашуд. Лутфан файли дигарро санҷед.",
    "fa": "استخراج متن ناموفق بود. لطفاً فایل دیگری را امتحان کنید.",
    "uz": "Matnni ajratib bo‘lmadi. Boshqa faylni sinab ko‘ring.",
    "ky": "Текстти алуу мүмкүн болгон жок. Башка файлды колдонуп көрүңүз.",
    "kk": "Мәтінді алу мүмкін болмады. Басқа файлды қолданып көріңіз.",
    "zh": "无法提取文本，请尝试其他文件。",
    "tr": "Metin çıkarılamadı. Lütfen başka bir dosya deneyin."
}

        await message.answer(errors.get(lang, errors["en"]))
        return

    if report_text.startswith((
        "Could not",
        "Invalid or unsafe",
        "Website redirects",
        "This link",
        "Website is too large"
    )):
        await message.answer(report_text)
        return

    await save_report(message.from_user.id, report_text)

    await message.answer(translations[lang]["report_received"])
    await state.clear()


@router.message(ReportState.waiting_for_report, F.text)
async def receive_report(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    selected_format = data.get("selected_format")

    if selected_format is None:
        messages = {
    "en": "Please choose a format first.",
    "ru": "Сначала выберите формат.",
    "tj": "Аввал форматро интихоб кунед.",
    "fa": "ابتدا یک قالب انتخاب کنید.",
    "uz": "Avval formatni tanlang.",
    "ky": "Адегенде форматты тандаңыз.",
    "kk": "Алдымен форматты таңдаңыз.",
    "zh": "请先选择一种格式。",
    "tr": "Lütfen önce bir format seçin."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    if selected_format == "text":
        report_text = message.text.strip()

        if re.search(r'https?://\S+', report_text):
            messages = {
    "en": "You selected Text. Please send the advertisement text without a website link.",
    "ru": "Вы выбрали текстовый формат. Отправьте текст объявления без ссылки на сайт.",
    "tj": "Шумо формати матнро интихоб кардед. Матни эълонро бе пайванди сомона фиристед.",
    "fa": "شما قالب متنی را انتخاب کردید. متن آگهی را بدون لینک وب‌سایت ارسال کنید.",
    "uz": "Siz matn formatini tanladingiz. E'lon matnini veb-sayt havolasisiz yuboring.",
    "ky": "Сиз текст форматын тандадыңыз. Жарнаманын текстин веб-сайт шилтемесисиз жөнөтүңүз.",
    "kk": "Сіз мәтін пішімін таңдадыңыз. Хабарландыру мәтінін веб-сайт сілтемесінсіз жіберіңіз.",
    "zh": "您选择了文本格式。请发送不含网站链接的招聘广告文本。",
    "tr": "Metin biçimini seçtiniz. Lütfen web sitesi bağlantısı olmadan ilan metnini gönderin."
}

            await message.answer(messages.get(lang, messages["en"]))
            return

        report_text = await asyncio.to_thread(
            extract_content, report_text, "text"
        )

    elif selected_format == "link":
        url = re.search(r'https?://\S+', message.text)

        if not url:
            messages = {
    "en": "Please send a valid website link starting with http:// or https://.",
    "ru": "Отправьте корректную ссылку на сайт, начинающуюся с http:// или https://.",
    "tj": "Лутфан пайванди дурусти сомонаро, ки бо http:// ё https:// оғоз мешавад, фиристед.",
    "fa": "لطفاً یک لینک معتبر وب‌سایت که با http:// یا https:// شروع می‌شود ارسال کنید.",
    "uz": "Iltimos, http:// yoki https:// bilan boshlanadigan to‘g‘ri veb-sayt havolasini yuboring.",
    "ky": "http:// же https:// менен башталган туура веб-сайт шилтемесин жөнөтүңүз.",
    "kk": "http:// немесе https:// арқылы басталатын дұрыс веб-сайт сілтемесін жіберіңіз.",
    "zh": "请发送以 http:// 或 https:// 开头的有效网站链接。",
    "tr": "Lütfen http:// veya https:// ile başlayan geçerli bir web sitesi bağlantısı gönderin."
}

            await message.answer(messages.get(lang, messages["en"]))
            return

        website_url = url.group(0).rstrip(".,!?;)")

        website_text = await asyncio.to_thread(
            extract_content, website_url, "link"
        )

        if website_text.startswith((
            "Invalid or unsafe",
            "Could not",
            "Website redirects",
            "This link",
            "Website is too large"
        )):
            await message.answer(website_text)
            return

        report_text = (
            f"Website link: {website_url}\n\n"
            f"Website content:\n{website_text}"
        )

    else:
        await wrong_format(message, selected_format)
        return

    await save_user_report(message, state, report_text)


@router.message(ReportState.waiting_for_report, F.photo)
async def receive_report_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    if data.get("selected_format") != "image":
        await wrong_format(message, data.get("selected_format"))
        return

    photo = message.photo[-1]

    if photo.file_size and photo.file_size > 10 * 1024 * 1024:
        messages = {
    "en": "Image is too large. Maximum size is 10 MB.",
    "ru": "Изображение слишком большое. Максимальный размер — 10 МБ.",
    "tj": "Акс хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
    "fa": "حجم تصویر بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
    "uz": "Rasm juda katta. Maksimal hajm 10 MB.",
    "ky": "Сүрөт өтө чоң. Максималдуу өлчөмү 10 МБ.",
    "kk": "Сурет тым үлкен. Ең үлкен өлшемі 10 МБ.",
    "zh": "图片过大，最大限制为 10 MB。",
    "tr": "Görsel çok büyük. En fazla 10 MB olabilir."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".jpg", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            photo.file_id,
            destination=file_path
        )

        report_text = await asyncio.to_thread(
            extract_content, file_path, "image"
        )

        await save_user_report(message, state, report_text)

    except Exception as e:
        print(f"Report Image Error: {e}")
        messages = {
    "en": "Could not read this image. Please try another one.",
    "ru": "Не удалось прочитать изображение. Попробуйте другое.",
    "tj": "Акс хонда нашуд. Лутфан акси дигарро санҷед.",
    "fa": "خواندن تصویر ممکن نبود. لطفاً تصویر دیگری را امتحان کنید.",
    "uz": "Rasmni o‘qib bo‘lmadi. Iltimos, boshqasini sinab ko‘ring.",
    "ky": "Сүрөттү окуу мүмкүн болгон жок. Башкасын колдонуп көрүңүз.",
    "kk": "Суретті оқу мүмкін болмады. Басқа суретті қолданып көріңіз.",
    "zh": "无法读取此图片，请尝试其他图片。",
    "tr": "Bu görsel okunamadı. Lütfen başka bir görsel deneyin."
}

        await message.answer(messages.get(lang, messages["en"]))

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


@router.message(ReportState.waiting_for_report, F.document)
async def receive_report_pdf(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    if data.get("selected_format") != "pdf":
        await wrong_format(message, data.get("selected_format"))
        return

    document = message.document

    if not (document.file_name or "").lower().endswith(".pdf"):
        messages = {
    "en": "Please upload a PDF document.",
    "ru": "Пожалуйста, загрузите PDF-документ.",
    "tj": "Лутфан ҳуҷҷати PDF-ро бор кунед.",
    "fa": "لطفاً یک سند PDF بارگذاری کنید.",
    "uz": "Iltimos, PDF hujjatini yuklang.",
    "ky": "PDF документин жүктөңүз.",
    "kk": "PDF құжатын жүктеңіз.",
    "zh": "请上传 PDF 文档。",
    "tr": "Lütfen bir PDF belgesi yükleyin."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    if document.file_size and document.file_size > 10 * 1024 * 1024:
        messages = {
    "en": "PDF is too large. Maximum size is 10 MB.",
    "ru": "PDF-файл слишком большой. Максимальный размер — 10 МБ.",
    "tj": "Файли PDF хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
    "fa": "حجم فایل PDF بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
    "uz": "PDF fayli juda katta. Maksimal hajm 10 MB.",
    "ky": "PDF файлы өтө чоң. Максималдуу өлчөмү 10 МБ.",
    "kk": "PDF файлы тым үлкен. Ең үлкен өлшемі 10 МБ.",
    "zh": "PDF 文件过大，最大限制为 10 MB。",
    "tr": "PDF dosyası çok büyük. En fazla 10 MB olabilir."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            document.file_id,
            destination=file_path
        )

        report_text = await asyncio.to_thread(
            extract_content, file_path, "pdf"
        )

        await save_user_report(message, state, report_text)

    except Exception as e:
        print(f"Report PDF Error: {e}")
        messages = {
    "en": "Could not read this PDF. Please try another one.",
    "ru": "Не удалось прочитать PDF-файл. Попробуйте другой файл.",
    "tj": "Файли PDF хонда нашуд. Лутфан файли дигарро санҷед.",
    "fa": "خواندن فایل PDF ممکن نبود. لطفاً فایل دیگری را امتحان کنید.",
    "uz": "PDF faylni o‘qib bo‘lmadi. Iltimos, boshqa faylni sinab ko‘ring.",
    "ky": "PDF файлын окуу мүмкүн болгон жок. Башка файлды колдонуп көрүңүз.",
    "kk": "PDF файлын оқу мүмкін болмады. Басқа файлды қолданып көріңіз.",
    "zh": "无法读取此 PDF 文件，请尝试其他文件。",
    "tr": "PDF dosyası okunamadı. Lütfen başka bir dosya deneyin."
}

        await message.answer(messages.get(lang, messages["en"]))

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)



@router.message(Command("resources"))
@router.message(Command("migration"))
@router.message(F.text.in_([
    translations[lang]["migration"] for lang in translations
]))
async def migration_guide(message: Message):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    info = migration_info.get(lang, migration_info["en"])

    text = (
    f"{info['title']}\n\n"
    f"{info['intro']}\n\n"
    f"{info['before_text']}\n"
    f"{info['rights_text']}\n"
    f"{info['websites']}\n"
    f"{info['disclaimer']}"
)

    await message.answer(text)


@router.message(Command("about"))
@router.message(F.text.in_([
    translations[lang]["about"] for lang in translations
]))
async def about(message: Message):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    await message.answer(translations.get(lang, translations["en"])["about_text"])


@router.message(AnalyzeState.waiting_for_ad, F.text)
async def receive_ad(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    selected_format = data.get("selected_format")

    if selected_format is None:
        messages = {
    "en": "Please choose a format using the buttons first.",
    "ru": "Сначала выберите формат с помощью кнопок.",
    "tj": "Аввал бо истифода аз тугмаҳо форматро интихоб кунед.",
    "fa": "ابتدا با استفاده از دکمه‌ها یک قالب انتخاب کنید.",
    "uz": "Avval tugmalar yordamida formatni tanlang.",
    "ky": "Адегенде баскычтар аркылуу форматты тандаңыз.",
    "kk": "Алдымен батырмалар арқылы форматты таңдаңыз.",
    "zh": "请先使用按钮选择格式。",
    "tr": "Lütfen önce düğmeleri kullanarak bir format seçin."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    ad_text = message.text.strip()

    if selected_format == "text":
        if re.search(r'https?://\S+', ad_text):
            messages = {
    "en": "You selected Text. Please send the advertisement text without a website link.",
    "ru": "Вы выбрали текстовый формат. Отправьте текст объявления без ссылки на сайт.",
    "tj": "Шумо формати матнро интихоб кардед. Матни эълонро бе пайванди сомона фиристед.",
    "fa": "شما قالب متنی را انتخاب کردید. متن آگهی را بدون لینک وب‌سایت ارسال کنید.",
    "uz": "Siz matn formatini tanladingiz. E'lon matnini veb-sayt havolasisiz yuboring.",
    "ky": "Сиз текст форматын тандадыңыз. Жарнаманын текстин веб-сайт шилтемесисиз жөнөтүңүз.",
    "kk": "Сіз мәтін пішімін таңдадыңыз. Хабарландыру мәтінін веб-сайт сілтемесінсіз жіберіңіз.",
    "zh": "您选择了文本格式。请发送不含网站链接的招聘广告文本。",
    "tr": "Metin biçimini seçtiniz. Lütfen web sitesi bağlantısı olmadan ilan metnini gönderin."
}

            await message.answer(messages.get(lang, messages["en"]))
            return

        ad_text = await asyncio.to_thread(
            extract_content, ad_text, "text"
        )

    elif selected_format == "link":
        url = re.search(r'https?://\S+', ad_text)

        if not url:
            messages = {
    "en": "Please send a valid website link starting with http:// or https://.",
    "ru": "Отправьте корректную ссылку на сайт, начинающуюся с http:// или https://.",
    "tj": "Лутфан пайванди дурусти сомонаро, ки бо http:// ё https:// оғоз мешавад, фиристед.",
    "fa": "لطفاً یک لینک معتبر وب‌سایت که با http:// یا https:// شروع می‌شود ارسال کنید.",
    "uz": "Iltimos, http:// yoki https:// bilan boshlanadigan to‘g‘ri veb-sayt havolasini yuboring.",
    "ky": "http:// же https:// менен башталган туура веб-сайт шилтемесин жөнөтүңүз.",
    "kk": "http:// немесе https:// арқылы басталатын дұрыс веб-сайт сілтемесін жіберіңіз.",
    "zh": "请发送以 http:// 或 https:// 开头的有效网站链接。",
    "tr": "Lütfen http:// veya https:// ile başlayan geçerli bir web sitesi bağlantısı gönderin."
}

            await message.answer(messages.get(lang, messages["en"]))
            return

        website_url = url.group(0).rstrip(".,!?;)")

        website_text = await asyncio.to_thread(
            extract_content, website_url, "link"
        )

        if website_text.startswith((
            "Invalid or unsafe",
            "Could not",
            "Website redirects",
            "This link",
            "Website is too large"
        )):
            await message.answer(website_text)
            return

        ad_text = (
            f"Website link: {website_url}\n\n"
            f"Website content:\n{website_text}"
        )

    else:
        await wrong_format(message, selected_format)
        return

    await analyze_ad(message, state, ad_text)


@router.message(AnalyzeState.waiting_for_ad, F.photo)
async def receive_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    if data.get("selected_format") != "image":
        await wrong_format(message, data.get("selected_format"))
        return

    photo = message.photo[-1]

    if photo.file_size and photo.file_size > 10 * 1024 * 1024:
        messages = {
    "en": "Image is too large. Maximum size is 10 MB.",
    "ru": "Изображение слишком большое. Максимальный размер — 10 МБ.",
    "tj": "Акс хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
    "fa": "حجم تصویر بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
    "uz": "Rasm juda katta. Maksimal hajm 10 MB.",
    "ky": "Сүрөт өтө чоң. Максималдуу өлчөмү 10 МБ.",
    "kk": "Сурет тым үлкен. Ең үлкен өлшемі 10 МБ.",
    "zh": "图片过大，最大限制为 10 MB。",
    "tr": "Görsel çok büyük. En fazla 10 MB olabilir."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".jpg", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            photo.file_id,
            destination=file_path
        )

        ad_text = await asyncio.to_thread(
            extract_content, file_path, "image"
        )

        await analyze_ad(message, state, ad_text)

    except Exception as e:
        print(f"Image Error: {e}")
        messages = {
    "en": "Could not read this image. Please try another one.",
    "ru": "Не удалось прочитать изображение. Попробуйте другое.",
    "tj": "Акс хонда нашуд. Лутфан акси дигарро санҷед.",
    "fa": "خواندن تصویر ممکن نبود. لطفاً تصویر دیگری را امتحان کنید.",
    "uz": "Rasmni o‘qib bo‘lmadi. Iltimos, boshqasini sinab ko‘ring.",
    "ky": "Сүрөттү окуу мүмкүн болгон жок. Башкасын колдонуп көрүңүз.",
    "kk": "Суретті оқу мүмкін болмады. Басқа суретті қолданып көріңіз.",
    "zh": "无法读取此图片，请尝试其他图片。",
    "tr": "Bu görsel okunamadı. Lütfen başka bir görsel deneyin."
}

        await message.answer(messages.get(lang, messages["en"]))

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


@router.message(AnalyzeState.waiting_for_ad, F.document)
async def receive_pdf(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    if data.get("selected_format") != "pdf":
        await wrong_format(message, data.get("selected_format"))
        return

    document = message.document

    if not (document.file_name or "").lower().endswith(".pdf"):
        messages = {
    "en": "Please upload a PDF document.",
    "ru": "Пожалуйста, загрузите PDF-документ.",
    "tj": "Лутфан ҳуҷҷати PDF-ро бор кунед.",
    "fa": "لطفاً یک سند PDF بارگذاری کنید.",
    "uz": "Iltimos, PDF hujjatini yuklang.",
    "ky": "PDF документин жүктөңүз.",
    "kk": "PDF құжатын жүктеңіз.",
    "zh": "请上传 PDF 文档。",
    "tr": "Lütfen bir PDF belgesi yükleyin."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    if document.file_size and document.file_size > 10 * 1024 * 1024:
        messages = {
    "en": "PDF is too large. Maximum size is 10 MB.",
    "ru": "PDF-файл слишком большой. Максимальный размер — 10 МБ.",
    "tj": "Файли PDF хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
    "fa": "حجم فایل PDF بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
    "uz": "PDF fayli juda katta. Maksimal hajm 10 MB.",
    "ky": "PDF файлы өтө чоң. Максималдуу өлчөмү 10 МБ.",
    "kk": "PDF файлы тым үлкен. Ең үлкен өлшемі 10 МБ.",
    "zh": "PDF 文件过大，最大限制为 10 MB。",
    "tr": "PDF dosyası çok büyük. En fazla 10 MB olabilir."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            document.file_id,
            destination=file_path
        )

        ad_text = await asyncio.to_thread(
            extract_content, file_path, "pdf"
        )

        await analyze_ad(message, state, ad_text)

    except Exception as e:
        print(f"PDF Error: {e}")
        messages = {
    "en": "Could not read this PDF. Please try another one.",
    "ru": "Не удалось прочитать PDF-файл. Попробуйте другой файл.",
    "tj": "Файли PDF хонда нашуд. Лутфан файли дигарро санҷед.",
    "fa": "خواندن فایل PDF ممکن نبود. لطفاً فایل دیگری را امتحان کنید.",
    "uz": "PDF faylni o‘qib bo‘lmadi. Iltimos, boshqa faylni sinab ko‘ring.",
    "ky": "PDF файлын окуу мүмкүн болгон жок. Башка файлды колдонуп көрүңүз.",
    "kk": "PDF файлын оқу мүмкін болмады. Басқа файлды қолданып көріңіз.",
    "zh": "无法读取此 PDF 文件，请尝试其他文件。",
    "tr": "PDF dosyası okunamadı. Lütfen başka bir dosya deneyin."
}

        await message.answer(messages.get(lang, messages["en"]))

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


async def show_reports(message: Message):
    if not is_admin(message):
        return

    lang = user_languages.get(message.from_user.id, "en")
    reports = await get_pending_reports()

    if not reports:
        texts = {
    "en": "No pending reports.",
    "ru": "Нет ожидающих рассмотрения жалоб.",
    "tj": "Ҳисоботи интизори баррасӣ нест.",
    "fa": "گزارش در انتظار بررسی وجود ندارد.",
    "uz": "Ko'rib chiqilishi kutilayotgan hisobotlar yo'q.",
    "ky": "Каралууну күтүп жаткан билдирүүлөр жок.",
    "kk": "Қарауды күтіп тұрған есептер жоқ.",
    "zh": "没有待处理的举报。",
    "tr": "İncelenmeyi bekleyen bildirim yok."
}

        await message.answer(texts.get(lang, texts["en"]))
        return

    labels = {
    "en": ["Report", "User ID", "Advertisement", "Date"],
    "ru": ["Жалоба", "ID пользователя", "Объявление", "Дата"],
    "tj": ["Ҳисобот", "ID-и корбар", "Эълон", "Сана"],
    "fa": ["گزارش", "شناسه کاربر", "آگهی", "تاریخ"],
    "uz": ["Hisobot", "Foydalanuvchi ID", "E'lon", "Sana"],
    "ky": ["Билдирүү", "Колдонуучунун ID'си", "Жарнама", "Дата"],
    "kk": ["Есеп", "Пайдаланушы ID", "Жарнама", "Күні"],
    "zh": ["举报", "用户 ID", "招聘广告", "日期"],
    "tr": ["Bildirim", "Kullanıcı ID", "İş ilanı", "Tarih"]
}

    names = labels.get(lang, labels["en"])

    for report in reports:
        text = (
            f"📢 {names[0]} #{report['id']}\n\n"
            f"{names[1]}: {report['telegram_id']}\n"
            f"{names[2]}:\n{report['report_text']}\n\n"
            f"{names[3]}: {report['created_at']}"
        )

        await message.answer(text)



@router.message(Command("review"))
async def review_report(message: Message):
    if not is_admin(message):
        return

    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    parts = message.text.split()

    # /review opens the report selection
    if len(parts) == 1:
        reports = await get_all_reports(1)

        if not reports:
            errors = {
                "en": "No reports found.",
                "ru": "Жалобы не найдены.",
                "tj": "Ҳисобот ёфт нашуд.",
                "fa": "گزارشی پیدا نشد.",
                "uz": "Hisobotlar topilmadi.",
                "ky": "Билдирүүлөр табылган жок.",
                "kk": "Есептер табылмады.",
                "zh": "未找到举报。",
                "tr": "Bildirim bulunamadı."
            }
            await message.answer(errors.get(lang, errors["en"]))
            return

        prompts = {
            "en": "Select a report to review:",
            "ru": "Выберите жалобу для рассмотрения:",
            "tj": "Ҳисоботро барои баррасӣ интихоб кунед:",
            "fa": "گزارشی را برای بررسی انتخاب کنید:",
            "uz": "Ko'rib chiqish uchun hisobotni tanlang:",
            "ky": "Карап чыгуу үчүн билдирүүнү тандаңыз:",
            "kk": "Қарау үшін есепті таңдаңыз:",
            "zh": "请选择要审核的举报：",
            "tr": "İncelemek için bir bildirim seçin:"
        }

        await message.answer(
            prompts.get(lang, prompts["en"]),
            reply_markup=reports_keyboard(reports, lang)
        )
        return

    # /review 1 SUSPICIOUS updates a report
    try:
        if len(parts) != 3:
            raise ValueError

        report_id = int(parts[1])
        status = parts[2].upper()

        if report_id < 1:
            raise ValueError

        allowed_statuses = [
            "UNDER_REVIEW",
            "SUSPICIOUS",
            "UNVERIFIED",
            "RESOLVED"
        ]

        if status not in allowed_statuses:
            errors = {
                "en": "Invalid status.\nAvailable: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "ru": "Недопустимый статус.\nДоступно: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "tj": "Ҳолати нодуруст.\nДастрас: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "fa": "وضعیت نامعتبر است.\nوضعیت‌های موجود: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "uz": "Noto'g'ri holat.\nMavjud: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "ky": "Статус туура эмес.\nЖеткиликтүү: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "kk": "Мәртебе қате.\nҚолжетімді: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "zh": "状态无效。\n可用状态：UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED",
                "tr": "Geçersiz durum.\nKullanılabilir: UNDER_REVIEW, SUSPICIOUS, UNVERIFIED, RESOLVED"
            }
            await message.answer(errors.get(lang, errors["en"]))
            return

    except (IndexError, ValueError):
        messages = {
            "en": "Usage:\n/review\n/review 1 SUSPICIOUS",
            "ru": "Использование:\n/review\n/review 1 SUSPICIOUS",
            "tj": "Тарзи истифода:\n/review\n/review 1 SUSPICIOUS",
            "fa": "نحوه استفاده:\n/review\n/review 1 SUSPICIOUS",
            "uz": "Foydalanish:\n/review\n/review 1 SUSPICIOUS",
            "ky": "Колдонуу:\n/review\n/review 1 SUSPICIOUS",
            "kk": "Қолдану:\n/review\n/review 1 SUSPICIOUS",
            "zh": "使用方法：\n/review\n/review 1 SUSPICIOUS",
            "tr": "Kullanım:\n/review\n/review 1 SUSPICIOUS"
        }
        await message.answer(messages.get(lang, messages["en"]))
        return

    status_names = {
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
            "tj": "Санҷида нашудааст",
            "fa": "تأیید نشده",
            "uz": "Tasdiqlanmagan",
            "ky": "Текшерилген эмес",
            "kk": "Тексерілмеген",
            "zh": "未经核实",
            "tr": "Doğrulanmadı"
        },
        "RESOLVED": {
            "en": "Resolved",
            "ru": "Решено",
            "tj": "Ҳал шуд",
            "fa": "حل شده",
            "uz": "Hal qilindi",
            "ky": "Чечилди",
            "kk": "Шешілді",
            "zh": "已解决",
            "tr": "Çözüldü"
        }
    }

    messages = {
        "en": ["Report not found.", f"Report #{report_id} updated to {status_names[status][lang]}."],
        "ru": ["Жалоба не найдена.", f"Жалоба #{report_id} обновлена. Новый статус: {status_names[status][lang]}."],
        "tj": ["Ҳисобот ёфт нашуд.", f"Ҳисоботи #{report_id} нав карда шуд. Ҳолати нав: {status_names[status][lang]}."],
        "fa": ["گزارش پیدا نشد.", f"گزارش شماره {report_id} به‌روزرسانی شد. وضعیت جدید: {status_names[status][lang]}."],
        "uz": ["Hisobot topilmadi.", f"#{report_id}-hisobot yangilandi. Yangi holat: {status_names[status][lang]}."],
        "ky": ["Билдирүү табылган жок.", f"#{report_id} билдирүүсү жаңыртылды. Жаңы статус: {status_names[status][lang]}."],
        "kk": ["Есеп табылмады.", f"#{report_id} есебі жаңартылды. Жаңа мәртебе: {status_names[status][lang]}."],
        "zh": ["未找到举报。", f"举报 #{report_id} 已更新。新状态：{status_names[status][lang]}。"],
        "tr": ["Bildirim bulunamadı.", f"#{report_id} numaralı bildirim güncellendi. Yeni durum: {status_names[status][lang]}."]
    }

    updated = await update_report_status(report_id, status)

    if not updated:
        await message.answer(messages.get(lang, messages["en"])[0])
        return

    await message.answer(messages.get(lang, messages["en"])[1])

    await notify_reporter(message.bot, report_id, status)


def all_reports_keyboard(page, has_next, lang="en"):
    texts = {
    "en": ["⬅️ Previous", "Next ➡️"],
    "ru": ["⬅️ Назад", "Далее ➡️"],
    "tj": ["⬅️ Қафо", "Пеш ➡️"],
    "fa": ["⬅️ قبلی", "بعدی ➡️"],
    "uz": ["⬅️ Oldingi", "Keyingi ➡️"],
    "ky": ["⬅️ Артка", "Кийинки ➡️"],
    "kk": ["⬅️ Артқа", "Келесі ➡️"],
    "zh": ["⬅️ 上一页", "下一页 ➡️"],
    "tr": ["⬅️ Önceki", "Sonraki ➡️"]
}

    labels = texts.get(lang, texts["en"])
    buttons = []

    if page > 1:
        buttons.append(
            InlineKeyboardButton(
                text=labels[0],
                callback_data=f"allreports_{page - 1}"
            )
        )

    if has_next:
        buttons.append(
            InlineKeyboardButton(
                text=labels[1],
                callback_data=f"allreports_{page + 1}"
            )
        )

    if not buttons:
        return None

    return InlineKeyboardMarkup(inline_keyboard=[buttons])


@router.message(Command("allreports"))
async def show_all_reports(message: Message):
    lang = user_languages.get(message.from_user.id, "en")

    if lang not in translations:
        lang = "en"

    if not is_admin(message):
        await message.answer(translations[lang]["admin_only"])
        return

    parts = message.text.split()

    try:
        if len(parts) > 2:
            raise ValueError

        page = int(parts[1]) if len(parts) == 2 else 1

        if page < 1:
            raise ValueError

    except ValueError:
        errors = {
            "en": "❌ Invalid page number. Use: /allreports or /allreports 2",
            "ru": "❌ Неверный номер страницы. Используйте: /allreports или /allreports 2",
            "tj": "❌ Рақами саҳифа нодуруст аст. Истифода баред: /allreports ё /allreports 2",
            "fa": "❌ شماره صفحه نامعتبر است. استفاده کنید: /allreports یا /allreports 2",
            "uz": "❌ Sahifa raqami noto‘g‘ri. Foydalaning: /allreports yoki /allreports 2",
            "ky": "❌ Барактын номери туура эмес. Колдонуңуз: /allreports же /allreports 2",
            "kk": "❌ Бет нөмірі қате. Қолданыңыз: /allreports немесе /allreports 2",
            "zh": "❌ 页码无效。请使用：/allreports 或 /allreports 2",
            "tr": "❌ Sayfa numarası geçersiz. Şunu kullanın: /allreports veya /allreports 2"
        }

        await message.answer(errors[lang])
        return

    await send_all_reports(message, page, lang)



async def send_all_reports(message, page, lang=None):
    if lang is None:
        lang = user_languages.get(message.from_user.id, "en")

    if lang not in translations:
        lang = "en"

    reports = await get_all_reports(page)

    if not reports:
        errors = {
            "en": "No reports found.",
            "ru": "Жалобы не найдены.",
            "tj": "Ҳисобот ёфт нашуд.",
            "fa": "گزارشی پیدا نشد.",
            "uz": "Hisobotlar topilmadi.",
            "ky": "Билдирүүлөр табылган жок.",
            "kk": "Есептер табылмады.",
            "zh": "未找到举报。",
            "tr": "Bildirim bulunamadı."
        }

        await message.answer(errors.get(lang, errors["en"]))
        return

    labels = {
        "en": ["Report", "User ID", "Status", "Advertisement", "Date", "Page"],
        "ru": ["Жалоба", "ID пользователя", "Статус", "Объявление", "Дата", "Страница"],
        "tj": ["Ҳисобот", "ID-и корбар", "Ҳолат", "Эълон", "Сана", "Саҳифа"],
        "fa": ["گزارش", "شناسه کاربر", "وضعیت", "آگهی", "تاریخ", "صفحه"],
        "uz": ["Hisobot", "Foydalanuvchi ID", "Holati", "E'lon", "Sana", "Sahifa"],
        "ky": ["Билдирүү", "Колдонуучунун ID'си", "Статус", "Жарнама", "Дата", "Барак"],
        "kk": ["Есеп", "Пайдаланушы ID", "Мәртебесі", "Жарнама", "Күні", "Бет"],
        "zh": ["举报", "用户 ID", "状态", "招聘广告", "日期", "页码"],
        "tr": ["Bildirim", "Kullanıcı ID", "Durum", "İş ilanı", "Tarih", "Sayfa"]
    }

    statuses = {
        "UNDER_REVIEW": {
            "en": "Under review", "ru": "На рассмотрении",
            "tj": "Дар баррасӣ", "fa": "در حال بررسی",
            "uz": "Ko'rib chiqilmoqda", "ky": "Каралууда",
            "kk": "Қаралуда", "zh": "审核中", "tr": "İnceleniyor"
        },
        "SUSPICIOUS": {
            "en": "Suspicious", "ru": "Подозрительно",
            "tj": "Шубҳанок", "fa": "مشکوک",
            "uz": "Shubhali", "ky": "Шектүү",
            "kk": "Күдікті", "zh": "可疑", "tr": "Şüpheli"
        },
        "UNVERIFIED": {
            "en": "Unverified", "ru": "Не проверено",
            "tj": "Тасдиқнашуда", "fa": "تأییدنشده",
            "uz": "Hali tekshirilmagan", "ky": "Текшериле элек",
            "kk": "Тексерілмеген", "zh": "未经核实", "tr": "Doğrulanmadı"
        },
        "RESOLVED": {
            "en": "Resolved", "ru": "Решено",
            "tj": "Ҳал шуд", "fa": "حل‌شده",
            "uz": "Hal qilindi", "ky": "Чечилди",
            "kk": "Шешілді", "zh": "已解决", "tr": "Çözüldü"
        }
    }

    names = labels.get(lang, labels["en"])

    for report in reports:
        status = statuses.get(report["status"], {}).get(lang, report["status"])

        text = (
            f"📢 {names[0]} #{report['id']}\n\n"
            f"{names[1]}: {report['telegram_id']}\n"
            f"{names[2]}: {status}\n"
            f"{names[3]}:\n{report['report_text'][:2500]}\n\n"
            f"{names[4]}: {report['created_at']}"
        )

        await message.answer(text)

    next_reports = await get_all_reports(page + 1)

    await message.answer(
        f"📄 {names[5]} {page}",
        reply_markup=all_reports_keyboard(page, bool(next_reports), lang)
    )




@router.callback_query(F.data.startswith("allreports_"))
async def all_reports_pagination(callback: CallbackQuery):
    lang = user_languages.get(callback.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if callback.from_user.id != ADMIN_ID:
        errors = {
            "en": "Not authorized.",
            "ru": "Нет доступа.",
            "tj": "Шумо иҷозат надоред.",
            "fa": "شما مجاز نیستید.",
            "uz": "Sizga ruxsat berilmagan.",
            "ky": "Сизге уруксат жок.",
            "kk": "Сізге рұқсат жоқ.",
            "zh": "您无权执行此操作。",
            "tr": "Yetkiniz yok."
        }

        await callback.answer(errors[lang], show_alert=True)
        return

    try:
        page = int(callback.data.split("_")[1])

        if page < 1:
            raise ValueError

    except (IndexError, ValueError):
        errors = {
            "en": "Invalid page.",
            "ru": "Неверная страница.",
            "tj": "Саҳифа нодуруст аст.",
            "fa": "صفحه نامعتبر است.",
            "uz": "Sahifa noto'g'ri.",
            "ky": "Барак туура эмес.",
            "kk": "Бет қате.",
            "zh": "页码无效。",
            "tr": "Sayfa geçersiz."
        }

        await callback.answer(errors[lang], show_alert=True)
        return

    reports = await get_all_reports(page)

    if not reports:
        messages = {
            "en": "No reports on this page.",
            "ru": "На этой странице нет жалоб.",
            "tj": "Дар ин саҳифа ҳисобот нест.",
            "fa": "در این صفحه گزارشی وجود ندارد.",
            "uz": "Bu sahifada hisobotlar yo'q.",
            "ky": "Бул баракта билдирүүлөр жок.",
            "kk": "Бұл бетте есептер жоқ.",
            "zh": "此页面没有举报。",
            "tr": "Bu sayfada bildirim yok."
        }

        await callback.answer(messages.get(lang, messages["en"]))
        return

    await send_all_reports(callback.message, page, lang)

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()



@router.message(Command("help"))
async def help_command(message: Message):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    texts = translations.get(lang, translations["en"])

    if is_admin(message):
        await message.answer(texts["admin_help"])
    else:
        await message.answer(texts["help_text"])

@router.message(F.text == "/stats")
async def report_stats(message: Message):
    if not is_admin(message):
        return

    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"
    stats = await get_report_stats()

    texts = {
    "en": [
        "📊 AMS Report Statistics",
        "Total reports", "Pending", "Under review",
        "Suspicious", "Unverified", "Resolved"
    ],
    "ru": [
        "📊 Статистика жалоб AMS",
        "Всего жалоб", "Ожидают рассмотрения", "На рассмотрении",
        "Подозрительные", "Не проверены", "Решены"
    ],
    "tj": [
        "📊 Омори ҳисоботҳои AMS",
        "Ҳамаи ҳисоботҳо", "Интизорӣ", "Дар баррасӣ",
        "Шубҳанок", "Тасдиқнашуда", "Ҳалшуда"
    ],
    "fa": [
        "📊 آمار گزارش‌های AMS",
        "مجموع گزارش‌ها", "در انتظار", "در حال بررسی",
        "مشکوک", "تأییدنشده", "حل‌شده"
    ],
    "uz": [
        "📊 AMS hisobotlari statistikasi",
        "Jami hisobotlar", "Kutilmoqda", "Ko'rib chiqilmoqda",
        "Shubhali", "Tasdiqlanmagan", "Hal qilindi"
    ],
    "ky": [
        "📊 AMS билдирүүлөрүнүн статистикасы",
        "Жалпы билдирүүлөр", "Күтүүдө", "Каралууда",
        "Шектүү", "Текшериле элек", "Чечилди"
    ],
    "kk": [
        "📊 AMS есептерінің статистикасы",
        "Барлық есептер", "Күтуде", "Қаралуда",
        "Күдікті", "Тексерілмеген", "Шешілді"
    ],
    "zh": [
        "📊 AMS 举报统计",
        "举报总数", "待处理", "审核中",
        "可疑", "未经核实", "已解决"
    ],
    "tr": [
        "📊 AMS Bildirim İstatistikleri",
        "Toplam bildirim", "Beklemede", "İnceleniyor",
        "Şüpheli", "Doğrulanmamış", "Çözüldü"
    ]
}

    labels = texts.get(lang, texts["en"])

    await message.answer(
        f"{labels[0]}\n\n"
        f"{labels[1]}: {stats['total']}\n"
        f"{labels[2]}: {stats['pending']}\n"
        f"{labels[3]}: {stats['under_review']}\n"
        f"{labels[4]}: {stats['suspicious']}\n"
        f"{labels[5]}: {stats['unverified']}\n"
        f"{labels[6]}: {stats['resolved']}"
    )


@router.message(Command("newchat"))
async def new_chat(message: Message, state: FSMContext):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
            lang = "en"
    if await state.get_state():
        messages = {
    "en": "Please finish or cancel your current operation first.",
    "ru": "Сначала завершите или отмените текущую операцию.",
    "tj": "Аввал амалиёти ҷориро анҷом диҳед ё бекор кунед.",
    "fa": "ابتدا عملیات فعلی را تمام یا لغو کنید.",
    "uz": "Avval joriy amalni yakunlang yoki bekor qiling.",
    "ky": "Адегенде учурдагы аракетти бүтүрүңүз же жокко чыгарыңыз.",
    "kk": "Алдымен ағымдағы әрекетті аяқтаңыз немесе тоқтатыңыз.",
    "zh": "请先完成或取消当前操作。",
    "tr": "Lütfen önce mevcut işlemi tamamlayın veya iptal edin."
}

        await message.answer(messages.get(lang, messages["en"]))
        return

    clear_chat_history(message.from_user.id)

    messages = {
    "en": "🔄 New conversation started! You can ask me anything about safe migration and job offers.",
    "ru": "🔄 Начат новый разговор! Вы можете задавать вопросы о безопасной миграции и предложениях о работе.",
    "tj": "🔄 Суҳбати нав оғоз шуд! Шумо метавонед дар бораи муҳоҷирати бехатар ва пешниҳодҳои корӣ савол диҳед.",
    "fa": "🔄 گفتگوی جدید آغاز شد! می‌توانید درباره مهاجرت امن و پیشنهادهای کاری سؤال بپرسید.",
    "uz": "🔄 Yangi suhbat boshlandi! Xavfsiz migratsiya va ish takliflari haqida savollar berishingiz mumkin.",
    "ky": "🔄 Жаңы маек башталды! Коопсуз миграция жана жумуш сунуштары жөнүндө суроо бере аласыз.",
    "kk": "🔄 Жаңа әңгіме басталды! Қауіпсіз көші-қон және жұмыс ұсыныстары туралы сұрақ қоя аласыз.",
    "zh": "🔄 新对话已开始！您可以询问有关安全移民和工作机会的问题。",
    "tr": "🔄 Yeni sohbet başladı! Güvenli göç ve iş teklifleri hakkında bana soru sorabilirsiniz."
}

    await message.answer(messages.get(lang, messages["en"]))


@router.message(F.text)
async def ai_default_chat(message: Message, state: FSMContext):

    if await state.get_state():
        return

    user_message = message.text.strip()

    if not user_message:
        return

    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if len(user_message) > 4000:
        await message.answer(translations[lang]["chat_too_long"])
        return

    url = re.search(r'https?://\S+', user_message)

    if url:
        website_url = url.group(0).rstrip(".,!?;)")

        

        try:
            website_text = await asyncio.to_thread(
                extract_content, website_url, "link"
            )

            if website_text.startswith((
                "Invalid or unsafe",
                "Could not",
                "Website redirects",
                "This link",
                "Website is too large"
            )):
                await message.answer(website_text)
                return

            user_message = (
            "The user shared this website:\n"
            + website_url
            + "\n\nUser's message:\n"
            + user_message.replace(website_url, "").strip()
            + "\n\nWebsite content:\n"
            + website_text[:12000]
        )

        except Exception as e:
            print(f"AMS Website Error: {e}")
            await message.answer(translations.get(lang, translations["en"])["no_ai"])
            return


    try:
        response = await chat_with_ai(
            user_message,
            message.from_user.id
        )
        await message.answer(response)

    except Exception as e:
        print(f"AMS AI Error: {e}")
        await message.answer(translations.get(lang, translations["en"])["no_ai"])






@router.message(F.photo)
async def ai_chat_photo(message: Message, state: FSMContext):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
        lang = "en"

    if await state.get_state():
        return

    photo = message.photo[-1]

    if photo.file_size and photo.file_size > 10 * 1024 * 1024:
        messages = {
            "en": "Image is too large. Maximum size is 10 MB.",
            "ru": "Изображение слишком большое. Максимальный размер — 10 МБ.",
            "tj": "Акс хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
            "fa": "حجم تصویر بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
            "uz": "Rasm juda katta. Maksimal hajm 10 MB.",
            "ky": "Сүрөт өтө чоң. Максималдуу өлчөмү 10 МБ.",
            "kk": "Сурет тым үлкен. Ең үлкен өлшемі 10 МБ.",
            "zh": "图片过大，最大限制为 10 MB。",
            "tr": "Görsel çok büyük. En fazla 10 MB olabilir."
        }

        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".jpg", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            photo.file_id,
            destination=file_path
        )

        extracted_text = await asyncio.to_thread(
            extract_content, file_path, "image"
        )

        if not extracted_text.strip():
            messages = {
                "en": "I couldn't extract text from this image. Please send a clearer image.",
                "ru": "Не удалось извлечь текст из изображения. Отправьте более чёткое изображение.",
                "tj": "Матн аз акс гирифта нашуд. Лутфан акси равшантар фиристед.",
                "fa": "متن از تصویر استخراج نشد. لطفاً تصویر واضح‌تری ارسال کنید.",
                "uz": "Rasmdan matnni ajratib bo‘lmadi. Iltimos, aniqroq rasm yuboring.",
                "ky": "Сүрөттөн текст алынган жок. Тазараак сүрөт жөнөтүңүз.",
                "kk": "Суреттен мәтін алынбады. Анығырақ сурет жіберіңіз.",
                "zh": "无法从图片中提取文字，请发送更清晰的图片。",
                "tr": "Görselden metin çıkarılamadı. Lütfen daha net bir görsel gönderin."
            }

            await message.answer(messages.get(lang, messages["en"]))
            return

        user_message = (
            "The user sent an image. Here is the text extracted "
            "from it using OCR:\n\n"
            + extracted_text[:12000]
        )

        if message.caption:
            user_message += "\n\nUser's question: " + message.caption

        response = await chat_with_ai(
            user_message,
            message.from_user.id
        )
        await message.answer(response)

    except Exception as e:
        print(f"AMS Image Chat Error: {e}")
        await message.answer(translations[lang]["no_ai"])

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


@router.message(F.document)
async def ai_chat_pdf(message: Message, state: FSMContext):
    lang = user_languages.get(message.from_user.id, "en")
    if lang not in translations:
            lang = "en"
    if await state.get_state():
        return

    document = message.document

    if not (document.file_name or "").lower().endswith(".pdf"):
        messages = {
            "en": "Currently, AI chat supports PDF documents only.",
            "ru": "В настоящее время AI-чат поддерживает только PDF-документы.",
            "tj": "Ҳоло AI-чат танҳо ҳуҷҷатҳои PDF-ро дастгирӣ мекунад.",
            "fa": "در حال حاضر، چت هوش مصنوعی فقط از اسناد PDF پشتیبانی می‌کند.",
            "uz": "Hozirda AI chat faqat PDF hujjatlarini qo‘llab-quvvatlaydi.",
            "ky": "Учурда AI чат PDF документтерин гана колдойт.",
            "kk": "Қазіргі уақытта AI чат тек PDF құжаттарын қолдайды.",
            "zh": "目前，AI 聊天仅支持 PDF 文档。",
            "tr": "Şu anda yapay zekâ sohbeti yalnızca PDF belgelerini destekliyor."
        }
        await message.answer(messages.get(lang, messages["en"]))
        return

    if document.file_size and document.file_size > 10 * 1024 * 1024:
        messages = {
            "en": "PDF is too large. Maximum size is 10 MB.",
            "ru": "PDF-файл слишком большой. Максимальный размер — 10 МБ.",
            "tj": "Файли PDF хеле калон аст. Андозаи ҳадди аксар 10 МБ мебошад.",
            "fa": "حجم فایل PDF بیش از حد مجاز است. حداکثر اندازه ۱۰ مگابایت است.",
            "uz": "PDF fayli juda katta. Maksimal hajm 10 MB.",
            "ky": "PDF файлы өтө чоң. Максималдуу өлчөмү 10 МБ.",
            "kk": "PDF файлы тым үлкен. Ең үлкен өлшемі 10 МБ.",
            "zh": "PDF 文件过大，最大限制为 10 MB。",
            "tr": "PDF dosyası çok büyük. En fazla 10 MB olabilir."
        }
        await message.answer(messages.get(lang, messages["en"]))
        return

    file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf", delete=False
        ) as temp:
            file_path = temp.name

        await message.bot.download(
            document.file_id,
            destination=file_path
        )

        extracted_text = await asyncio.to_thread(
            extract_content, file_path, "pdf"
        )

        if not extracted_text.strip():
            messages = {
                "en": "I couldn't extract text from this PDF.",
                "ru": "Не удалось извлечь текст из этого PDF-файла.",
                "tj": "Матн аз ин файли PDF гирифта нашуд.",
                "fa": "استخراج متن از این فایل PDF ممکن نبود.",
                "uz": "Ushbu PDF fayldan matnni ajratib bo‘lmadi.",
                "ky": "Бул PDF файлынан текст алынган жок.",
                "kk": "Бұл PDF файлынан мәтін алынбады.",
                "zh": "无法从此 PDF 文件中提取文字。",
                "tr": "Bu PDF dosyasından metin çıkarılamadı."
            }
            await message.answer(messages.get(lang, messages["en"]))
            return

        user_message = (
            "The user sent a PDF document. Here is its extracted text:\n\n"
            + extracted_text[:12000]
        )

        if message.caption:
            user_message += "\n\nUser's question: " + message.caption

        response = await chat_with_ai(
            user_message,
            message.from_user.id
        )
        await message.answer(response)

    except Exception as e:
        print(f"AMS PDF Chat Error: {e}")
        await message.answer(translations.get(lang, translations["en"])["no_ai"])

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
@router.callback_query(F.data == "more_languages")
async def show_more_languages(callback: CallbackQuery):
    await callback.message.edit_reply_markup(
        reply_markup=more_languages_keyboard
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_languages")
async def back_to_languages(callback: CallbackQuery):
    await callback.message.edit_reply_markup(
        reply_markup=language_keyboard
    )
    await callback.answer()

@router.message(F.text.in_([
    texts["contact_support"]
    for texts in translations.values()
]))
async def contact_support(message: Message):
    for lang, texts in translations.items():
        if message.text == texts["contact_support"]:
            await message.answer(texts["contact_support_text"])
            break