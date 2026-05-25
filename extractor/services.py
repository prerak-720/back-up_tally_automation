 import os
from pathlib import Path

from django.conf import settings

from extraction.invoice_parser import parse_invoice_text, save_extracted_json
from extraction.pdf_reader import extract_text, save_extracted_text


def parse_and_store_invoice(invoice) -> dict:
    """Parse extracted_text on an Invoice and save JSON to model + disk."""
    parsed = parse_invoice_text(invoice.extracted_text or "")
    invoice.extracted_json = parsed
    invoice.save(update_fields=["extracted_json"])

    stem = Path(invoice.original_filename).stem
    if invoice.file:
        stem = Path(invoice.file.name).stem

    save_extracted_json(
        parsed,
        str(settings.EXTRACTED_JSON_DIR),
        stem,
    )
    return parsed


def reprocess_invoice(invoice) -> dict:
    """Re-run PaddleOCR + parsing on a saved upload file."""
    if not invoice.file:
        raise FileNotFoundError("No file on record for this invoice.")

    path = str(invoice.file.path)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File missing on disk: {path}")

    result = extract_text(path)
    invoice.extraction_method = result["method"]
    invoice.extracted_text = result["pages_text"]
    invoice.save(update_fields=["extraction_method", "extracted_text"])

    save_extracted_text(path, str(settings.EXTRACTED_TEXT_DIR))
    return parse_and_store_invoice(invoice)
