"""AksaraScan versi Flask.

Jalankan lokal :  python flask_app.py        lalu buka http://localhost:7860
Produksi        :  gunicorn -b 0.0.0.0:7860 -w 1 --threads 4 --timeout 180 flask_app:app
"""
import base64
import io
import json
import os
import time

import numpy as np
import pandas as pd
import tensorflow as tf
from flask import Flask, abort, jsonify, render_template, request, send_from_directory
from PIL import Image

from src.config import LABELS_PATH, MODELS, REPORT_DIR
from src.gradcam import make_gradcam_heatmap, overlay_heatmap
from src.preprocess import apply_model_preprocess, load_image

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # maks 8 MB per unggahan

# Info tiap aksara: (nama, daerah, keterangan, contoh tulisan)
AKSARA = {
    "bali": ("Aksara Bali", "Bali",
             "Turunan aksara Kawi. Masih dipakai pada papan nama, lontar, dan upacara adat di Bali.", "ᬅᬓ᭄ᬱᬭ"),
    "bima": ("Aksara Bima", "Nusa Tenggara Barat",
             "Disebut juga aksara Mbojo, ditemukan pada naskah-naskah Kesultanan Bima.", "Mbojo"),
    "jawa": ("Aksara Jawa", "Jawa Tengah, DIY, Jawa Timur",
             "Dikenal sebagai Hanacaraka, terdiri dari 20 aksara dasar dan berkembang dari aksara Kawi.", "ꦲꦏ꧀ꦱꦫ"),
    "sunda": ("Aksara Sunda", "Jawa Barat dan Banten",
              "Aksara Sunda Baku dipakai kembali untuk menulis bahasa Sunda modern.", "ᮃᮊ᮪ᮞᮛ"),
}


def aksara_info(label):
    for key, val in AKSARA.items():
        if key in label.lower():
            return val
    return (label, "-", "", label)


def ke_data_url(arr):
    buf = io.BytesIO()
    Image.fromarray(arr.astype(np.uint8)).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def mirip_kertas(raw):
    """Tulisan aksara umumnya berupa goresan gelap di atas latar terang."""
    return bool((raw.mean(axis=2) > 150).mean() > 0.5)


# ------------------------------------------------------------ muat model sekali saat server menyala
LABELS = json.load(open(LABELS_PATH))
MODEL = {name: tf.keras.models.load_model(cfg["file"], compile=False)
         for name, cfg in MODELS.items() if cfg["file"].exists()}
print(f"Model dimuat: {list(MODEL)} | kelas: {LABELS}")


def baca_laporan():
    """Ambil hasil evaluasi dari folder reports/ untuk ditampilkan di halaman."""
    perbandingan, ringkasan = [], None
    path = REPORT_DIR / "model_comparison.csv"
    if path.exists():
        for _, r in pd.read_csv(path).iterrows():
            perbandingan.append({
                "nama": r["Model"].split(" (")[0],
                "nama_lengkap": r["Model"],
                "akurasi": float(r["Accuracy"]),
                "precision": float(r["Precision (macro)"]),
                "recall": float(r["Recall (macro)"]),
                "f1": float(r["F1-score (macro)"]),
                "parameter": int(r["Parameter"]),
                "ms": float(r["Inferensi (ms/gambar)"]),
            })
    path = REPORT_DIR / "dataset_summary.json"
    if path.exists():
        ringkasan = json.load(open(path))
    gambar = {name: [(judul, f"{name}_{akhiran}.png") for judul, akhiran in
                     [("Kurva training", "training_curve"), ("Confusion matrix", "confusion_matrix"),
                      ("Contoh Grad-CAM", "gradcam_samples")]
                     if (REPORT_DIR / f"{name}_{akhiran}.png").exists()]
              for name in MODELS}
    return perbandingan, ringkasan, gambar


# ------------------------------------------------------------ halaman
@app.get("/")
def beranda():
    perbandingan, ringkasan, gambar = baca_laporan()
    daftar_aksara = [dict(zip(["nama", "daerah", "ket", "contoh"], aksara_info(l)), label=l) for l in LABELS]
    model_opsi = [{"kunci": n, "nama": MODELS[n]["display_name"].split(" (")[0]} for n in MODEL]
    return render_template("index.html", perbandingan=perbandingan, ringkasan=ringkasan, gambar=gambar,
                           daftar_aksara=daftar_aksara, model_opsi=model_opsi,
                           nama_model={n: c["display_name"] for n, c in MODELS.items()})


@app.get("/reports/<path:nama>")
def laporan(nama):
    if not nama.endswith(".png"):
        abort(404)
    return send_from_directory(REPORT_DIR, nama)


@app.post("/api/predict")
def prediksi():
    berkas = request.files.get("image")
    if not berkas:
        return jsonify(error="Belum ada gambar yang dikirim."), 400
    mode = request.form.get("model", "cnn")
    daftar = list(MODEL) if mode == "both" else [mode]
    if any(n not in MODEL for n in daftar):
        return jsonify(error="Model tidak dikenal."), 400
    try:
        raw = load_image(berkas.stream)
    except Exception:
        return jsonify(error="File ini bukan gambar yang bisa dibaca."), 400

    img8 = raw.astype(np.uint8)
    hasil = []
    for n in daftar:
        cfg = MODELS[n]
        x = apply_model_preprocess(raw[None, ...], cfg["preprocess"])
        mulai = time.perf_counter()
        probs = MODEL[n](x, training=False).numpy()[0]
        ms = (time.perf_counter() - mulai) * 1000
        idx = int(np.argmax(probs))
        heat = make_gradcam_heatmap(MODEL[n], x, cfg["last_conv"], idx)
        nama, daerah, ket, contoh = aksara_info(LABELS[idx])
        urut = np.argsort(probs)[::-1]
        hasil.append({
            "kunci": n,
            "model": cfg["display_name"],
            "label": LABELS[idx],
            "nama": nama, "daerah": daerah, "ket": ket, "contoh": contoh,
            "yakin": float(probs[idx]),
            "peluang": [{"label": LABELS[i], "p": float(probs[i])} for i in urut],
            "gradcam": ke_data_url(overlay_heatmap(img8, heat)) if heat.max() > 1e-6 else None,
            "ms": round(ms, 1),
        })
    return jsonify(input=ke_data_url(img8), kertas=mirip_kertas(raw), hasil=hasil)


@app.errorhandler(413)
def terlalu_besar(_):
    return jsonify(error="Ukuran gambar terlalu besar (maksimal 8 MB)."), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 7860)), debug=False)
