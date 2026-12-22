"""Membangun situs statis (folder docs/) untuk GitHub Pages dari template Flask.

    python tools/build_pages.py

Hasil: docs/index.html, style.css, app.js, data.js, reports/*.png
(folder docs/model/ dibuat oleh tools/konversi_tfjs.py)
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import MODELS  # noqa: E402

DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"
LABELS = json.load(open(ROOT / "models" / "labels.json"))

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


def info(label):
    for k, v in AKSARA.items():
        if k in label.lower():
            return dict(zip(["nama", "daerah", "ket", "contoh"], v))
    return {"nama": label, "daerah": "-", "ket": "", "contoh": label}


def main():
    DOCS.mkdir(exist_ok=True)
    (DOCS / "reports").mkdir(exist_ok=True)

    # --- data evaluasi
    perbandingan = []
    comp = REPORTS / "model_comparison.csv"
    if comp.exists():
        for _, r in pd.read_csv(comp).iterrows():
            perbandingan.append({
                "nama": r["Model"].split(" (")[0], "nama_lengkap": r["Model"],
                "akurasi": float(r["Accuracy"]), "precision": float(r["Precision (macro)"]),
                "recall": float(r["Recall (macro)"]), "f1": float(r["F1-score (macro)"]),
                "parameter": int(r["Parameter"]), "ms": float(r["Inferensi (ms/gambar)"]),
            })
    summ = REPORTS / "dataset_summary.json"
    ringkasan = json.load(open(summ)) if summ.exists() else None
    gambar = {}
    for name in MODELS:
        gambar[name] = []
        for judul, akhiran in [("Kurva training", "training_curve"), ("Confusion matrix", "confusion_matrix"),
                               ("Contoh Grad-CAM", "gradcam_samples")]:
            f = f"{name}_{akhiran}.png"
            if (REPORTS / f).exists():
                shutil.copy(REPORTS / f, DOCS / "reports" / f)
                gambar[name].append((judul, f))

    model_tersedia = [n for n in MODELS if (DOCS / "model" / n / "model.json").exists()]
    if not model_tersedia:
        raise SystemExit("docs/model/ belum ada. Jalankan dulu: python tools/konversi_tfjs.py")

    # --- render template Flask menjadi HTML statis
    def url_for(endpoint, filename=None, nama=None):
        return filename if endpoint == "static" else f"reports/{nama}"

    env = Environment(loader=FileSystemLoader(ROOT / "templates"))
    html = env.get_template("index.html").render(
        url_for=url_for, perbandingan=perbandingan, ringkasan=ringkasan, gambar=gambar,
        daftar_aksara=[dict(info(l), label=l) for l in LABELS],
        model_opsi=[{"kunci": n, "nama": MODELS[n]["display_name"].split(" (")[0]} for n in model_tersedia],
        nama_model={n: c["display_name"] for n, c in MODELS.items()},
    )
    # status pemuatan model + library TensorFlow.js
    html = html.replace('<div class="segmen" id="pilihModel"',
        '<div class="status-model" id="statusModel"><div class="status-jalur"><i class="status-isi"></i></div>'
        '<span class="status-teks">Memuat model ke browser… 0%</span></div>\n      <div class="segmen" id="pilihModel"', 1)
    html = html.replace('<script src="app.js"></script>',
        '<script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js"></script>\n'
        '<script src="data.js"></script>\n<script src="app.js"></script>')
    assert "tf.min.js" in html and "efek2.js" in html and "jalur.js" in html
    html = html.replace("Machine Learning 2026</p>",
                        "Machine Learning 2026 &middot; model berjalan langsung di browser dengan TensorFlow.js</p>")
    (DOCS / "index.html").write_text(html, encoding="utf-8")

    data = {
        "labels": LABELS,
        "aksara": {l: info(l) for l in LABELS},
        "model": [{"kunci": n, "nama": MODELS[n]["display_name"], "berkas": f"model/{n}/model.json",
                   "last_conv": MODELS[n]["last_conv"], "preprocess": MODELS[n]["preprocess"]}
                  for n in model_tersedia],
    }
    (DOCS / "data.js").write_text("window.AKSARA_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n",
                                  encoding="utf-8")
    shutil.copy(ROOT / "static" / "style.css", DOCS / "style.css")
    with open(DOCS / "style.css", "a", encoding="utf-8") as f:
        f.write((ROOT / "web_tfjs" / "tambahan.css").read_text(encoding="utf-8"))
    shutil.copy(ROOT / "web_tfjs" / "app.js", DOCS / "app.js")
    for f in ["efek.js", "efek2.js", "efek2.css", "jalur.js"]:
        shutil.copy(ROOT / "static" / f, DOCS / f)
    (DOCS / ".nojekyll").write_text("")
    print("Selesai ->", DOCS)


if __name__ == "__main__":
    main()
