"""Prepare invoice images and run PaddleOCR for text extraction."""
import re

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from extraction.paddle_ocr_engine import paddle_ocr_image

GSTIN_HINT = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z]", re.IGNORECASE)
KEYWORD_HINT = re.compile(
    r"GSTIN|INVOICE|TAX|CGST|SGST|TOTAL|AMOUNT|BUYER|SUPPLIER|P-TECH|AUTOMATION|"
    r"ELECTRIC\s+MOTOR|HSN|RPM|ENGINEERING",
    re.IGNORECASE,
)
AMOUNT_HINT = re.compile(r"[\d,]{3,}\.\d{2,3}|[\d,]{4,}")


def _ocr_quality_score(text: str) -> int:
    """Higher = more likely correct orientation/read."""
    if not text or len(text.strip()) < 30:
        return 0

    score = 0
    t = text.strip()

    if re.search(r"Tax\s+Invoice", t, re.IGNORECASE):
        score += 120
    if re.search(r"P-TECH|AUTOMATION", t, re.IGNORECASE):
        score += 100
    if re.search(r"R\s*['']?\s*Sons|Engineering\s+Company", t, re.IGNORECASE):
        score += 80
    if re.search(r"\b8501\b|ELECTRIC\s+MOTOR|HSN", t, re.I):
        score += 40
    if AMOUNT_HINT.search(t) and re.search(r"CGST|SGST|Taxable", t, re.I):
        score += 35
    if GSTIN_HINT.search(t):
        score += 90
    if re.search(r"GSTIN", t, re.IGNORECASE):
        score += 50
    if KEYWORD_HINT.search(t):
        score += 30
    if re.search(r"\d{1,2}-(?:\d{1,2}|[A-Za-z]{3})-\d{4}", t, re.IGNORECASE):
        score += 40

    words = re.findall(r"[A-Za-z]{4,}", t)
    score += min(len(words) * 2, 50)

    good = sum(1 for c in t if c.isalnum() or c.isspace())
    ratio = good / max(len(t), 1)
    if ratio < 0.55:
        score -= 120
    if ratio > 0.75:
        score += 30

    noise = len(re.findall(r"[=|<>©®°²³]|(?:\d\s){5,}", t))
    if noise > len(t) * 0.08:
        score -= 150

    if re.search(r"NOILIGNOO|NOLLGNOO|GANOLLNAW|DTMOgrog", t):
        score -= 250

    if len(t) > 4000 and score < 80:
        score -= 100

    return score


def _prepare_image(
    img: Image.Image,
    scale: float = 1.0,
    strong: bool = False,
    binarize: bool = False,
) -> Image.Image:
    if scale > 1.0:
        w, h = img.size
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    img = img.convert("L")
    contrast = 2.2 if strong else 1.5
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Sharpness(img).enhance(1.3 if strong else 1.15)
    if strong:
        img = img.filter(ImageFilter.SHARPEN)
    if binarize:
        img = img.point(lambda p: 255 if p > 155 else 0, mode="1").convert("L")
    return img.convert("RGB")


def _ocr_once(prepared: Image.Image, lang: str = "en") -> str:
    return paddle_ocr_image(prepared, lang=lang).strip()


def _collect_ocr_candidates(img: Image.Image, lang: str = "en") -> list[tuple[int, str]]:
    candidates: list[tuple[int, str]] = []

    def add_raw(img_variant: Image.Image):
        text = _ocr_once(img_variant.convert("RGB"), lang)
        if text:
            candidates.append((_ocr_quality_score(text), text))

    def add(img_variant: Image.Image, scale: float, strong: bool, binarize: bool = False):
        prepared = _prepare_image(
            img_variant, scale=scale, strong=strong, binarize=binarize
        )
        text = _ocr_once(prepared, lang)
        if text:
            candidates.append((_ocr_quality_score(text), text))

    base = ImageOps.exif_transpose(img)

    for angle in (0, 180):
        rotated = base.rotate(angle, expand=True) if angle else base
        add_raw(rotated)
        add(rotated, 1.5, False)
        add(rotated, 2.0, True)

    for angle in (90, 270):
        rotated = base.rotate(angle, expand=True)
        add_raw(rotated)

    if not candidates:
        add_raw(base)

    return candidates


def ocr_image_best(img: Image.Image, lang: str = "en") -> str:
    """Try multiple preprocess variants; return best-scoring PaddleOCR text."""
    candidates = _collect_ocr_candidates(img, lang)
    if not candidates:
        return ""
    candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_text = candidates[0]
    if best_score < 50 and len(candidates) > 1:
        for score, text in candidates[1:5]:
            if re.search(r"P-TECH|GSTIN|Tax\s+Invoice", text, re.I):
                return text
    return best_text


def normalize_ocr_text(text: str) -> str:
    """Fix common OCR misreads (delegates to invoice parser normalizer)."""
    from extraction.invoice_parser import normalize_invoice_text

    return normalize_invoice_text(text)


def ocr_image_file(image_path: str, lang: str = "en") -> str:
    with Image.open(image_path) as img:
        return normalize_ocr_text(ocr_image_best(img, lang=lang))
