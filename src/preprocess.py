"""Fungsi preprocessing yang dipakai bersama oleh training dan aplikasi web."""
import numpy as np
from PIL import Image, ImageOps

from .config import IMG_SIZE


def load_image(source, size: int = IMG_SIZE) -> np.ndarray:
    """Membaca gambar (path / file upload), ubah ke RGB, pad agar persegi, lalu resize.

    Hasil: array float32 bentuk (size, size, 3) dengan nilai 0..255.
    """
    img = Image.open(source)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        # Latar transparan diganti putih (umum pada gambar tulisan tangan)
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img)
    img = img.convert("RGB")
    # Pad ke bentuk persegi supaya karakter tidak gepeng
    img = ImageOps.pad(img, (size, size), color=(255, 255, 255))
    return np.asarray(img, dtype=np.float32)


def apply_model_preprocess(x, mode: str):
    """Normalisasi piksel sesuai kebutuhan masing-masing model."""
    if mode == "scale_01":
        return x / 255.0
    if mode == "scale_pm1":  # sama dengan mobilenet_v2.preprocess_input
        return x / 127.5 - 1.0
    raise ValueError(f"Mode preprocessing tidak dikenal: {mode}")
