"""PaddleOCR engine wrapper (singleton) for invoice text extraction."""
from __future__ import annotations

import logging
import os
from typing import Any

# Avoid OneDNN errors on Windows CPU (common with PaddlePaddle 2.6+)
os.environ.setdefault("FLAGS_use_mkldnn", "0")
os.environ.setdefault("PADDLE_ENABLE_MKLDNN", "0")

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

_ocr_instance: Any = None
_init_error: str | None = None

# Map legacy Tesseract-style codes to PaddleOCR language codes
LANG_MAP = {
    "eng": "en",
    "en": "en",
    "english": "en",
}


def _to_paddle_lang(lang: str) -> str:
    return LANG_MAP.get((lang or "en").lower(), lang.lower()[:2] if lang else "en")


def get_paddle_ocr(lang: str = "en"):
    """Return a shared PaddleOCR instance (lazy-loaded)."""
    global _ocr_instance, _init_error
    if _ocr_instance is not None:
        return _ocr_instance
    if _init_error:
        raise RuntimeError(_init_error)

    paddle_lang = _to_paddle_lang(lang)
    try:
        import paddle

        paddle.set_flags({"FLAGS_use_mkldnn": False})
        from paddleocr import PaddleOCR
    except ImportError as exc:
        _init_error = (
            "PaddleOCR is not installed. Run: pip install paddlepaddle paddleocr"
        )
        raise RuntimeError(_init_error) from exc

    kwargs: dict[str, Any] = {
        "lang": paddle_lang,
        "show_log": False,
        "use_mkldnn": False,
        "ir_optim": False,
    }
    try:
        _ocr_instance = PaddleOCR(use_angle_cls=True, **kwargs)
    except TypeError:
        for key in ("ir_optim", "use_mkldnn"):
            kwargs.pop(key, None)
        try:
            _ocr_instance = PaddleOCR(use_angle_cls=True, **kwargs)
        except TypeError:
            _ocr_instance = PaddleOCR(**kwargs)

    logger.info("PaddleOCR engine initialized (lang=%s)", paddle_lang)
    return _ocr_instance


def _pil_to_rgb_array(img: Image.Image) -> np.ndarray:
    if img.mode == "RGBA":
        img = img.convert("RGB")
    elif img.mode != "RGB":
        img = img.convert("RGB")
    return np.array(img)


def _parse_ocr_result(result: Any) -> list[tuple[float, float, str, float]]:
    """Normalize PaddleOCR output to (y, x, text, confidence) tuples."""
    items: list[tuple[float, float, str, float]] = []
    if not result:
        return items

    pages = result if isinstance(result, list) else [result]
    for page in pages:
        if page is None:
            continue
        if isinstance(page, dict):
            texts = page.get("rec_texts") or page.get("text") or []
            scores = page.get("rec_scores") or page.get("score") or []
            boxes = page.get("rec_boxes") or page.get("dt_polys") or []
            for i, text in enumerate(texts):
                conf = float(scores[i]) if i < len(scores) else 1.0
                if boxes is not None and len(boxes) > i:
                    box = boxes[i]
                    ys = [p[1] for p in box]
                    xs = [p[0] for p in box]
                    items.append((min(ys), min(xs), str(text), conf))
                else:
                    items.append((i * 20, 0, str(text), conf))
            continue

        for entry in page:
            if not entry:
                continue
            if len(entry) == 2:
                box, text_part = entry
            else:
                continue
            if isinstance(text_part, (list, tuple)) and len(text_part) >= 2:
                text, conf = str(text_part[0]), float(text_part[1])
            elif isinstance(text_part, str):
                text, conf = text_part, 1.0
            else:
                continue
            if not text.strip():
                continue
            ys = [float(p[1]) for p in box]
            xs = [float(p[0]) for p in box]
            items.append((min(ys), min(xs), text.strip(), conf))

    return items


def _items_to_text(items: list[tuple[float, float, str, float]], line_gap: float = 18) -> str:
    if not items:
        return ""
    items.sort(key=lambda t: (round(t[0] / line_gap), t[1]))
    lines: list[str] = []
    current_y: float | None = None
    current_parts: list[tuple[float, str]] = []

    for y, x, text, _conf in items:
        if current_y is None or abs(y - current_y) > line_gap:
            if current_parts:
                current_parts.sort(key=lambda p: p[0])
                lines.append(" ".join(t for _, t in current_parts))
            current_parts = [(x, text)]
            current_y = y
        else:
            current_parts.append((x, text))

    if current_parts:
        current_parts.sort(key=lambda p: p[0])
        lines.append(" ".join(t for _, t in current_parts))

    return "\n".join(lines)


def paddle_ocr_image(img: Image.Image, lang: str = "en") -> str:
    """Run PaddleOCR on a PIL image and return plain text."""
    ocr = get_paddle_ocr(lang)
    img_array = _pil_to_rgb_array(img)

    result = None
    last_error: Exception | None = None
    for call in (
        lambda: ocr.ocr(img_array, cls=True),
        lambda: ocr.ocr(img_array),
    ):
        try:
            result = call()
            if result:
                break
        except TypeError:
            continue
        except Exception as exc:
            last_error = exc
            logger.warning("PaddleOCR call failed: %s", exc)
            continue

    if result is None and last_error is not None:
        raise last_error

    items = _parse_ocr_result(result)
    return _items_to_text(items)
