from services.translations import translations

english_keys = set(translations["en"])

for lang, texts in translations.items():
    missing = english_keys - set(texts)
    extra = set(texts) - english_keys

    print(f"\nLanguage: {lang}")

    if missing:
        print("Missing:", missing)
    else:
        print("All keys present!")

    if extra:
        print("Extra:", extra)