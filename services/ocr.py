from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def extract_text(image_path):
    image = Image.open(image_path)

    text = pytesseract.image_to_string(
        image,
        lang="eng+rus+tgk+fas+uzb"
    )

    return text.strip()