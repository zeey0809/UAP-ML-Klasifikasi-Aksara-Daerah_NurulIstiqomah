"""Tahap 1: merapikan dataset, menghitung jumlah gambar, augmentasi offline (opsional),
dan membagi data menjadi train / validation / test.

Contoh pemakaian:
    python -m src.prepare_data                     # rapikan + split
    python -m src.prepare_data --augment-to 5000   # tambah augmentasi sampai 5000 gambar (maks 1:4)

Dataset Mendeley (Indonesian Local Script Characters) diekstrak ke data/raw/.
Nama folder tingkat pertama di dalam data/raw dianggap sebagai nama kelas (jenis aksara),
gambar di subfolder yang lebih dalam (misal per karakter) tetap ikut ke kelas aksaranya.
"""
import argparse
import json
import random
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageFilter
from sklearn.model_selection import train_test_split

from .config import (IMAGE_EXTS, MAX_AUG_RATIO, MIN_IMAGES, PREPARED_DIR, RAW_DIR,
                     SEED, SPLIT_DIR, TEST_RATIO, VAL_RATIO, REPORT_DIR)


def find_class_root(raw_dir: Path) -> Path:
    """Turun ke dalam folder selama isinya hanya 1 folder (misal hasil ekstrak zip)."""
    current = raw_dir
    while True:
        subdirs = [p for p in current.iterdir() if p.is_dir() and not p.name.startswith((".", "__"))]
        files = [p for p in current.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
        if len(subdirs) == 1 and not files:
            current = subdirs[0]
        else:
            return current


def collect_images(class_root: Path) -> pd.DataFrame:
    rows = []
    for class_dir in sorted(p for p in class_root.iterdir() if p.is_dir()):
        for f in class_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in IMAGE_EXTS:
                rows.append({"path": str(f), "label": class_dir.name, "augmented": False})
    if not rows:
        raise SystemExit(f"Tidak ada gambar ditemukan di {class_root}. Cek struktur folder data/raw/.")
    return pd.DataFrame(rows)


def check_images(df: pd.DataFrame) -> pd.DataFrame:
    """Buang file gambar yang rusak / tidak bisa dibuka."""
    ok = []
    for p in df["path"]:
        try:
            with Image.open(p) as im:
                im.verify()
            ok.append(True)
        except Exception:
            ok.append(False)
    bad = len(ok) - sum(ok)
    if bad:
        print(f"[!] {bad} file rusak dibuang.")
    return df[ok].reset_index(drop=True)


def augment_one(img: Image.Image, rng: random.Random) -> Image.Image:
    """Augmentasi ringan yang aman untuk tulisan tangan (tanpa flip, karena flip mengubah huruf)."""
    img = img.convert("RGB")
    angle = rng.uniform(-12, 12)
    img = img.rotate(angle, resample=Image.BILINEAR, expand=False, fillcolor=(255, 255, 255))
    w, h = img.size
    scale = rng.uniform(0.9, 1.1)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    img = img.resize((nw, nh), Image.BILINEAR)
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    dx, dy = rng.randint(-w // 12, w // 12), rng.randint(-h // 12, h // 12)
    canvas.paste(img, ((w - nw) // 2 + dx, (h - nh) // 2 + dy))
    if rng.random() < 0.3:
        canvas = canvas.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.3, 0.9)))
    return canvas


def offline_augment(train_df: pd.DataFrame, target_total: int, current_total: int, out_dir: Path) -> pd.DataFrame:
    """Menambah gambar augmentasi HANYA dari data train, dengan batas rasio 1:4."""
    need = target_total - current_total
    max_allowed = len(train_df) * MAX_AUG_RATIO
    if need <= 0:
        print("Jumlah data sudah memenuhi target, augmentasi offline tidak diperlukan.")
        return train_df.iloc[0:0]
    if need > max_allowed:
        print(f"[!] Target butuh {need} gambar augmentasi, tapi batas modul 1:{MAX_AUG_RATIO} "
              f"hanya mengizinkan {max_allowed}. Dipakai {max_allowed}.")
        need = max_allowed
    rng = random.Random(SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Bagi rata ke tiap kelas sesuai proporsi, kelas kecil diprioritaskan
    counts = train_df["label"].value_counts()
    weights = (1 / counts) / (1 / counts).sum()
    per_class = (weights * need).round().astype(int)
    rows = []
    for label, n in per_class.items():
        sources = train_df[train_df["label"] == label]["path"].tolist()
        n = min(n, len(sources) * MAX_AUG_RATIO)
        (out_dir / label).mkdir(exist_ok=True)
        for i in range(n):
            src = sources[i % len(sources)]
            with Image.open(src) as im:
                aug = augment_one(im, rng)
            dst = out_dir / label / f"aug_{i:05d}.png"
            aug.save(dst)
            rows.append({"path": str(dst), "label": label, "augmented": True})
    aug_df = pd.DataFrame(rows)
    print(f"Augmentasi offline: {len(aug_df)} gambar ditambahkan ke data train.")
    return aug_df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(RAW_DIR), help="folder dataset mentah")
    ap.add_argument("--augment-to", type=int, default=0,
                    help="target total gambar setelah augmentasi offline (0 = tanpa augmentasi offline)")
    ap.add_argument("--min-per-class", type=int, default=10,
                    help="kelas dengan gambar lebih sedikit dari ini dibuang")
    ap.add_argument("--max-per-class", type=int, default=0,
                    help="batasi jumlah gambar per kelas secara acak agar seimbang (0 = semua)")
    args = ap.parse_args()

    raw = Path(args.raw)
    if not raw.exists():
        raise SystemExit(f"Folder {raw} belum ada. Ekstrak dataset Mendeley ke folder tersebut.")
    class_root = find_class_root(raw)
    print(f"Folder kelas terdeteksi: {class_root}")

    df = check_images(collect_images(class_root))
    counts = df["label"].value_counts()
    small = counts[counts < args.min_per_class].index.tolist()
    if small:
        print(f"[!] Kelas dibuang karena terlalu sedikit gambar: {small}")
        df = df[~df["label"].isin(small)].reset_index(drop=True)

    if args.max_per_class:
        before = len(df)
        # acak dulu, lalu ambil N teratas per kelas (aman untuk pandas 2.x dan 3.x)
        df = (df.sample(frac=1, random_state=SEED)
                .groupby("label").head(args.max_per_class)
                .sort_values(["label", "path"]).reset_index(drop=True))
        print(f"Undersampling: maks {args.max_per_class} gambar per kelas ({before} -> {len(df)} gambar)")

    print("\nJumlah gambar per kelas:")
    print(df["label"].value_counts().sort_index().to_string())
    total = len(df)
    n_class = df["label"].nunique()
    print(f"\nTOTAL: {total} gambar, {n_class} kelas")
    if n_class < 3:
        print("[!] Modul mensyaratkan minimal 3 kelas.")
    if total < MIN_IMAGES and not args.augment_to:
        print(f"[!] Total di bawah {MIN_IMAGES}. Jalankan ulang dengan --augment-to {MIN_IMAGES} (atau 5000).")

    # Split stratified: train / val / test
    train_df, test_df = train_test_split(df, test_size=TEST_RATIO, stratify=df["label"], random_state=SEED)
    train_df, val_df = train_test_split(train_df, test_size=VAL_RATIO / (1 - TEST_RATIO),
                                        stratify=train_df["label"], random_state=SEED)

    aug_df = pd.DataFrame(columns=df.columns)
    if args.augment_to:
        if PREPARED_DIR.exists():
            shutil.rmtree(PREPARED_DIR)
        aug_df = offline_augment(train_df, args.augment_to, total, PREPARED_DIR / "augmented")
        train_df = pd.concat([train_df, aug_df], ignore_index=True)

    SPLIT_DIR.mkdir(parents=True, exist_ok=True)
    for name, part in [("train", train_df), ("val", val_df), ("test", test_df)]:
        part.to_csv(SPLIT_DIR / f"{name}.csv", index=False)

    summary = {
        "max_per_class": int(args.max_per_class),
        "original_total": int(total),
        "augmented_total": int(len(aug_df)),
        "final_total": int(total + len(aug_df)),
        "augmentation_ratio": f"1:{len(aug_df) / total:.2f}",
        "num_classes": int(n_class),
        "classes": sorted(df["label"].unique().tolist()),
        "per_class_original": {k: int(v) for k, v in Counter(df["label"]).items()},
        "split": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORT_DIR / "dataset_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSplit -> train {len(train_df)} | val {len(val_df)} | test {len(test_df)}")
    print(f"Ringkasan disimpan di {REPORT_DIR / 'dataset_summary.json'}")


if __name__ == "__main__":
    main()
