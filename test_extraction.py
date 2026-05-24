"""
Quick test script to verify PDF extraction works.

Usage:
    python test_extraction.py uploads/your_invoice.pdf
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from extraction.pdf_reader import extract_text, is_scanned_pdf


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_extraction.py <path_to_pdf>")
        print("Example: python test_extraction.py uploads/invoice1.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]

    if not os.path.exists(pdf_path):
        print(f"ERROR: File not found: {pdf_path}")
        sys.exit(1)

    print(f"File: {pdf_path}")
    print(f"Scanned PDF: {is_scanned_pdf(pdf_path)}")
    print("=" * 60)

    result = extract_text(pdf_path)

    print(f"Method used: {result['method']}")
    print("=" * 60)
    print(result["pages_text"])


if __name__ == "__main__":
    main()
