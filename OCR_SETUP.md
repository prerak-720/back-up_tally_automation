# PaddleOCR setup (Invoice AI)

This project uses **PaddleOCR** (not Tesseract) for scanned PDFs and invoice photos.

## Install

From the `invoice_ai` folder:

```powershell
pip install -r requirements.txt
```

Pinned versions (important on Windows):

- `paddlepaddle>=2.6.0,<3.0` — do **not** install PaddlePaddle 3.x with PaddleOCR 2.7
- `paddleocr==2.7.3`
- `numpy>=1.24,<2`
- `opencv-python-headless`

If OCR fails with a OneDNN error, reinstall:

```powershell
pip install "paddlepaddle==2.6.2" "numpy>=1.24,<2" "paddleocr==2.7.3" --force-reinstall
```

## Poppler (PDF → images)

For **scanned PDFs**, install Poppler (used by `pdf2image`):

```powershell
winget install oschwartz10612.Poppler
```

## First run

The first OCR run downloads English detection/recognition models (~15 MB) into `%USERPROFILE%\.paddleocr\`.

## Restart Django

After installing packages, restart the dev server:

```powershell
python manage.py runserver
```
