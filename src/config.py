"""Konfigurasi utama project Klasifikasi Aksara Daerah Nusantara."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Lokasi data
RAW_DIR = ROOT / "data" / "raw"          # hasil ekstrak dataset Mendeley
PREPARED_DIR = ROOT / "data" / "prepared"  # dataset yang sudah dirapikan (1 folder = 1 kelas)
SPLIT_DIR = ROOT / "data" / "splits"      # file CSV pembagian train/val/test

# Lokasi output
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
LABELS_PATH = MODEL_DIR / "labels.json"

# Parameter umum
IMG_SIZE = 128
BATCH_SIZE = 32
SEED = 42
VAL_RATIO = 0.15
TEST_RATIO = 0.15

# Batas augmentasi dari modul UAP: maksimal 1 : 4 (data asli : data augmentasi)
MAX_AUG_RATIO = 4
MIN_IMAGES = 3000  # batas minimal jumlah gambar dari modul

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

# Daftar model yang dibandingkan
MODELS = {
    "cnn": {
        "display_name": "Custom CNN",
        "file": MODEL_DIR / "cnn.keras",
        "last_conv": "last_conv",
        "preprocess": "scale_01",       # piksel dibagi 255
    },
    "mobilenetv2": {
        "display_name": "MobileNetV2 (Transfer Learning)",
        "file": MODEL_DIR / "mobilenetv2.keras",
        "last_conv": "out_relu",
        "preprocess": "scale_pm1",      # piksel ke rentang -1..1
    },
}
