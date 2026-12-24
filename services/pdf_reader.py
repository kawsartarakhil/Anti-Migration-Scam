import pymupdf
from PIL import Image
import pytesseract
from io import BytesIO
import os

if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def extract_pdf_text(pdf_path):
    document = pymupdf.open(pdf_path)
    text = ""

    for page in document:
        page_text = page.get_text()

        if page_text.strip():
            text += page_text
        else:
            pix = page.get_pixmap(dpi=200)
            image = Image.open(BytesIO(pix.tobytes("png")))

            page_text = pytesseract.image_to_string(
                image,
                lang="eng+rus+tgk+fas"
            )

            text += page_text

    document.close()

    return text.strip()