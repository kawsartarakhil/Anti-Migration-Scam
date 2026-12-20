from services.ocr import extract_text
from services.pdf_reader import extract_pdf_text
from services.web_reader import extract_website_text


def extract_content(source, file_type):
    if file_type == "image":
        return extract_text(source)

    elif file_type == "pdf":
        return extract_pdf_text(source)

    elif file_type == "link":
        return extract_website_text(source)

    elif file_type == "text":
        return source.strip()

    return "Unsupported file type."