import os
from pathlib import Path

import pdfplumber
from pdf2image import convert_from_path

from extraction.image_preprocess import normalize_ocr_text, ocr_image_best, ocr_image_file

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}


def is_image_file(file_path: str) -> bool:
    ext = Path(file_path).suffix.lower()
    return ext in {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}


def is_scanned_pdf(pdf_path: str, sample_pages: int = 2) -> bool:
    """Detect whether a PDF is scanned (image-based) or digital (text-based)."""
    with pdfplumber.open(pdf_path) as pdf:
        pages_to_check = min(sample_pages, len(pdf.pages))
        total_chars = 0
        for i in range(pages_to_check):
            text = pdf.pages[i].extract_text() or ""
            total_chars += len(text.strip())
        return total_chars < 50


def extract_text_digital(pdf_path: str) -> str:
    """Extract text from a digital (text-based) PDF using pdfplumber."""
    all_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                all_text.append(text)
    return "\n\n".join(all_text)


def extract_text_ocr(pdf_path: str, lang: str = "en") -> str:
    """Extract text from a scanned PDF using PaddleOCR."""
    pages = convert_from_path(pdf_path, dpi=300)
    all_text = []
    for page_img in pages:
        text = normalize_ocr_text(ocr_image_best(page_img, lang=lang))
        if text.strip():
            all_text.append(text)
    return "\n\n".join(all_text)


def extract_text_from_image(image_path: str, lang: str = "en") -> str:
    """Extract text from a JPEG/PNG/image file using PaddleOCR."""
    return ocr_image_file(image_path, lang=lang)


def extract_text(file_path: str) -> dict:
    """
    Auto-detect file type (PDF or image) and extract text accordingly.
    Returns a dict with the extraction method used and the text.
    """
    file_path = str(Path(file_path).resolve())
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = Path(file_path).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}")

    if is_image_file(file_path):
        text = extract_text_from_image(file_path)
        method = "ocr"
    else:
        scanned = is_scanned_pdf(file_path)
        method = "ocr" if scanned else "digital"
        text = extract_text_ocr(file_path) if scanned else extract_text_digital(file_path)

    return {
        "file": os.path.basename(file_path),
        "method": method,
        "ocr_engine": "paddleocr" if method == "ocr" else None,
        "pages_text": text,
    }


def save_extracted_text(file_path: str, output_dir: str) -> str:
    """Extract text from a file and save it to a .txt file."""
    result = extract_text(file_path)
    os.makedirs(output_dir, exist_ok=True)

    filename = Path(file_path).stem + ".txt"
    output_path = os.path.join(output_dir, filename)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Source: {result['file']}\n")
        f.write(f"Method: {result['method']}\n")
        f.write("=" * 60 + "\n\n")
        f.write(result["pages_text"])

    return output_path
