
from PIL import Image
import pytesseract
import os

if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_text(image_path):
    image = Image.open(image_path)

    text = pytesseract.image_to_string(
        image,
        lang="eng+rus+tgk+fas+uzb+uzb_cyrl+kaz+kir+chi_sim+chi_tra+tur"
    )

    return text.strip()
