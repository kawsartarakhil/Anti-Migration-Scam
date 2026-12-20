def detect_warnings(ad_text):
    ad_text = ad_text.lower()

    suspicious_phrases = [
        "registration fee",
        "processing fee",
        "pay in advance",
        "upfront payment",
        "guaranteed visa",
        "guaranteed job",
        "no experience required",
        "send your passport",
        "плата за регистрацию",
        "предоплата",
        "оплатите заранее",
        "гарантированная виза",
        "отправьте паспорт",
        "пули бақайдгирӣ",
        "пешпардохт",
        "визаи кафолатнок"
    ]

    warnings = []

    for phrase in suspicious_phrases:
        if phrase in ad_text and phrase not in warnings:
            warnings.append(phrase)

    return warnings