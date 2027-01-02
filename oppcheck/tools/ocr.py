"""Read text from a poster or screenshot (local Tesseract OCR, English + Hindi).

Most fake offers reach students as WhatsApp images, so Veriscope accepts an image, extracts its text
with the app's own Tesseract (never sent to an AI service; when run locally, nothing leaves the computer; on the hosted demo the Streamlit server reads it and does not store it) and investigates that text. If the text is hard to read, the
case is marked so the reviewer sends it to a person.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageFilter, ImageOps

LOW_CONFIDENCE = 60.0  # mean word confidence (0-100) below which the reading is "unclear"


@dataclass
class OcrResult:
    text: str
    confidence: float   # mean confidence of recognised words, 0-100
    words: int


def _prepare(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("L")
    if min(img.size) < 1000:  # small screenshots read better enlarged, within limits (audit Q1)
        scale = min(1000 / min(img.size), 4000 / max(img.size), 3.0)
        if scale > 1:
            img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img = ImageOps.autocontrast(img)
    # Light text on a dark background: invert so text is dark on light.
    if sum(img.histogram()[:128]) > sum(img.histogram()[128:]):
        img = ImageOps.invert(img)
    return img.filter(ImageFilter.SHARPEN)


MAX_PIXELS = 40_000_000
OCR_TIMEOUT = 25   # seconds; a slow image is skipped with a note, not left to block the page
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def read_image(data: bytes | str, lang: str = "eng+hin") -> OcrResult:
    import pytesseract

    img = Image.open(io.BytesIO(data) if isinstance(data, bytes) else data)
    if img.width * img.height > MAX_PIXELS or max(img.size) > 12000:   # v7 (audit A5/Q1): refuse bombs before decoding
        raise ValueError(f"image is {img.width}x{img.height}, larger than this app reads")
    if img.width * img.height > 16_000_000:   # large photos: shrink before OCR, it reads just as well
        img.thumbnail((4000, 4000))
    prep = _prepare(img)
    d = pytesseract.image_to_data(prep, lang=lang, config="--psm 6", output_type=pytesseract.Output.DICT,
                                  timeout=OCR_TIMEOUT)
    lines: dict[tuple, list[str]] = {}
    confs = []
    for i, word in enumerate(d["text"]):
        w = word.strip()
        conf = float(d["conf"][i])
        if not w or conf < 0:
            continue
        lines.setdefault((d["block_num"][i], d["par_num"][i], d["line_num"][i]), []).append(w)
        confs.append(conf)
    text = "\n".join(" ".join(ws) for _, ws in sorted(lines.items()))
    return OcrResult(text=text, confidence=round(sum(confs) / len(confs), 1) if confs else 0.0, words=len(confs))
