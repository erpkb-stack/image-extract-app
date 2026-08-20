from __future__ import annotations

import os

from PIL import Image, ImageOps

from app.agents.state import ExtractionState

SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF", "TIFF", "BMP", "MPO"}
MIN_DIMENSION = 50


def intake_node(state: ExtractionState) -> ExtractionState:
    notes: list[str] = []
    path = state["image_path"]
    ok = True

    try:
        with Image.open(path) as img:
            fmt = (img.format or "").upper()
            width, height = img.size

            if fmt not in SUPPORTED_FORMATS:
                ok = False
                notes.append(f"unsupported format: {fmt}")
            if width < MIN_DIMENSION or height < MIN_DIMENSION:
                ok = False
                notes.append(f"image too small: {width}x{height}")

            if ok:
                # auto-orient using EXIF, then normalize mode for OCR engines
                normalized = ImageOps.exif_transpose(img)
                if normalized.mode not in ("RGB", "L"):
                    normalized = normalized.convert("RGB")

                base, _ = os.path.splitext(path)
                normalized_path = f"{base}.normalized.png"
                normalized.save(normalized_path, format="PNG")
                notes.append(f"normalized to {normalized_path}")
            else:
                normalized_path = path

    except Exception as exc:  # noqa: BLE001
        ok = False
        normalized_path = path
        notes.append(f"failed to open image: {exc}")

    return {
        "intake_ok": ok,
        "intake_notes": notes,
        "normalized_image_path": normalized_path,
        "status": "running",
    }
