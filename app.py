"""Web AI: Klasifikasi Tulisan Tangan Aksara Daerah Nusantara.

Jalankan:  streamlit run app.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import tensorflow as tf

from src.config import LABELS_PATH, MODELS, REPORT_DIR
from src.gradcam import make_gradcam_heatmap, overlay_heatmap
from src.preprocess import apply_model_preprocess, load_image

st.set_page_config(page_title="AksaraScan Nusantara", page_icon="📜", layout="wide")

# Info singkat tiap aksara, dicocokkan dengan nama folder kelas (huruf kecil)
AKSARA_INFO = {
    "bali": ("Aksara Bali", "Bali", "Turunan aksara Kawi, masih dipakai di papan nama, lontar, dan upacara adat Bali."),
    "batak": ("Surat Batak", "Sumatra Utara", "Dipakai suku Batak (Toba, Karo, Simalungun, Mandailing, Pakpak) pada kitab pustaha."),
    "bima": ("Aksara Bima (Mbojo)", "Nusa Tenggara Barat", "Aksara masyarakat Bima, ditemukan pada naskah-naskah Kesultanan Bima."),
    "iban": ("Aksara Iban", "Kalimantan Barat", "Aksara suku Iban di pedalaman Kalimantan."),
    "jawa": ("Aksara Jawa (Hanacaraka)", "Jawa Tengah, DIY, Jawa Timur", "Terdiri dari 20 aksara dasar 'ha-na-ca-ra-ka', berkembang dari aksara Kawi."),
    "java": ("Aksara Jawa (Hanacaraka)", "Jawa Tengah, DIY, Jawa Timur", "Terdiri dari 20 aksara dasar 'ha-na-ca-ra-ka', berkembang dari aksara Kawi."),
    "kawi": ("Aksara Kawi (Jawa Kuno)", "Jawa & Bali", "Dipakai sekitar abad ke-8 sampai ke-16, induk dari aksara Jawa dan Bali."),
    "jawi": ("Aksara Jawi (Arab-Melayu)", "Aceh & wilayah Melayu", "Huruf Arab yang disesuaikan untuk menulis bahasa Melayu dan Aceh."),
    "lontara": ("Aksara Lontara", "Sulawesi Selatan", "Dipakai untuk bahasa Bugis dan Makassar, contohnya pada naskah La Galigo."),
    "pallawa": ("Aksara Pallawa", "Kutai, Tarumanegara", "Berasal dari India Selatan, dipakai pada prasasti-prasasti tertua di Nusantara."),
    "rencong": ("Aksara Rencong / Lampung", "Sumatra bagian selatan", "Termasuk rumpun aksara Kaganga (Surat Ulu) di Sumatra bagian selatan."),
    "lampung": ("Aksara Lampung (Had Lampung)", "Lampung", "Termasuk rumpun aksara Kaganga, masih diajarkan di sekolah di Lampung."),
    "minang": ("Aksara Minangkabau", "Sumatra Barat", "Aksara yang dikaitkan dengan masyarakat Minangkabau."),
    "ogan": ("Aksara Ogan", "Sumatra Selatan", "Bagian dari rumpun aksara Ulu/Kaganga di sekitar Sungai Ogan."),
    "sunda": ("Aksara Sunda", "Jawa Barat & Banten", "Aksara Sunda Baku diresmikan kembali untuk menulis bahasa Sunda modern."),
}


def aksara_info(label: str):
    key = label.lower()
    for k, v in AKSARA_INFO.items():
        if k in key:
            return v
    return (label, "-", "Belum ada deskripsi untuk aksara ini.")


@st.cache_resource(show_spinner="Memuat model ...")
def load_models():
    loaded = {}
    for name, cfg in MODELS.items():
        if cfg["file"].exists():
            loaded[name] = tf.keras.models.load_model(cfg["file"], compile=False)
    return loaded


@st.cache_data
def load_labels():
    return json.load(open(LABELS_PATH)) if LABELS_PATH.exists() else []


def predict(model, cfg, raw):
    x = apply_model_preprocess(raw[None, ...], cfg["preprocess"])
    probs = model.predict(x, verbose=0)[0]
    return x, probs


# ---------------- Sidebar ----------------
st.sidebar.title("📜 AksaraScan Nusantara")
page = st.sidebar.radio("Menu", ["🔍 Klasifikasi", "📊 Performa Model", "ℹ️ Tentang"])

models = load_models()
labels = load_labels()

if not models or not labels:
    st.error("Model belum tersedia. Latih dulu dengan `python -m src.train` lalu jalankan ulang aplikasi.")
    st.stop()

# ---------------- Halaman Klasifikasi ----------------
if page == "🔍 Klasifikasi":
    st.title("Klasifikasi Tulisan Tangan Aksara Daerah Nusantara")
    st.caption("Unggah foto tulisan tangan satu karakter aksara daerah, lalu sistem menebak jenis aksaranya.")

    options = {MODELS[n]["display_name"]: n for n in models}
    mode = st.sidebar.selectbox("Pilih model", list(options) + (["Bandingkan kedua model"] if len(models) > 1 else []))
    show_cam = st.sidebar.checkbox("Tampilkan Grad-CAM (XAI)", value=True)
    top_k = st.sidebar.slider("Jumlah kandidat teratas", 3, min(10, len(labels)), 5)

    tab_up, tab_cam = st.tabs(["📁 Unggah Gambar", "📷 Kamera"])
    with tab_up:
        files = st.file_uploader("Pilih satu atau beberapa gambar", type=["png", "jpg", "jpeg", "bmp", "webp"],
                                 accept_multiple_files=True)
    with tab_cam:
        shot = st.camera_input("Foto tulisan tangan di kertas putih")
    sources = list(files or []) + ([shot] if shot else [])

    if not sources:
        st.info("Belum ada gambar. Gunakan tab **Unggah Gambar** atau **Kamera**.")
    names = list(models) if mode == "Bandingkan kedua model" else [options.get(mode)]

    for src in sources:
        raw = load_image(src)
        st.divider()
        st.subheader(getattr(src, "name", "Foto kamera"))
        cols = st.columns([1] + [2] * len(names))
        cols[0].image(raw.astype(np.uint8), caption="Input (setelah resize)", width="stretch")

        for col, name in zip(cols[1:], names):
            cfg, model = MODELS[name], models[name]
            x, probs = predict(model, cfg, raw)
            idx = int(np.argmax(probs))
            title, region, desc = aksara_info(labels[idx])
            with col:
                st.markdown(f"**{cfg['display_name']}**")
                conf = float(probs[idx])
                st.metric("Prediksi", title, f"keyakinan {conf:.1%}")
                if conf < 0.5:
                    st.warning("Keyakinan rendah. Coba foto yang lebih jelas dengan latar putih.")
                st.caption(f"📍 {region} — {desc}")
                top = np.argsort(probs)[::-1][:top_k]
                chart = pd.DataFrame({"Aksara": [labels[i] for i in top], "Probabilitas": probs[top]})
                st.bar_chart(chart.set_index("Aksara"), horizontal=True, height=220)
                if show_cam:
                    heat = make_gradcam_heatmap(model, x, cfg["last_conv"], idx)
                    st.image(overlay_heatmap(raw.astype(np.uint8), heat),
                             caption="Grad-CAM: area merah = bagian yang paling diperhatikan model",
                             width="stretch")

# ---------------- Halaman Performa ----------------
elif page == "📊 Performa Model":
    st.title("Perbandingan Performa Model")
    comp_path = REPORT_DIR / "model_comparison.csv"
    if comp_path.exists():
        comp = pd.read_csv(comp_path)
        st.dataframe(comp.style.format(precision=4).highlight_max(
            subset=["Accuracy", "F1-score (macro)"], color="#c8e6c9"), width="stretch")
        img = REPORT_DIR / "model_comparison.png"
        if img.exists():
            st.image(str(img))
    else:
        st.info("Jalankan `python -m src.evaluate` untuk membuat laporan perbandingan.")

    summ = REPORT_DIR / "dataset_summary.json"
    if summ.exists():
        s = json.load(open(summ))
        st.subheader("Ringkasan Dataset")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Gambar asli", s["original_total"])
        c2.metric("Augmentasi", s["augmented_total"], s["augmentation_ratio"])
        c3.metric("Jumlah kelas", s["num_classes"])
        c4.metric("Train / Val / Test", f"{s['split']['train']} / {s['split']['val']} / {s['split']['test']}")
        st.bar_chart(pd.Series(s["per_class_original"], name="Jumlah gambar"))

    for name, cfg in MODELS.items():
        files = {"Kurva training": f"{name}_training_curve.png",
                 "Confusion matrix": f"{name}_confusion_matrix.png",
                 "Contoh Grad-CAM": f"{name}_gradcam_samples.png"}
        if not any((REPORT_DIR / f).exists() for f in files.values()):
            continue
        with st.expander(f"Detail {cfg['display_name']}"):
            for cap, f in files.items():
                if (REPORT_DIR / f).exists():
                    st.markdown(f"**{cap}**")
                    st.image(str(REPORT_DIR / f))
            rep = REPORT_DIR / f"{name}_classification_report.csv"
            if rep.exists():
                st.markdown("**Classification report (per kelas)**")
                st.dataframe(pd.read_csv(rep, index_col=0), width="stretch")

# ---------------- Halaman Tentang ----------------
else:
    st.title("Tentang Aplikasi")
    st.markdown("""
Aplikasi ini mengenali **jenis aksara daerah Nusantara** dari gambar tulisan tangan,
sebagai upaya digital untuk membantu pelestarian dan pengenalan aksara tradisional Indonesia.

**Model yang dibandingkan**
- **Custom CNN**: jaringan konvolusi yang dibangun dan dilatih dari nol.
- **MobileNetV2**: model pre-trained ImageNet yang di-*fine-tune* (transfer learning).

**Explainable AI**: Grad-CAM menampilkan bagian goresan yang paling memengaruhi keputusan model.

**Dataset**: [Indonesian Local Script Characters (Mendeley Data)](https://data.mendeley.com/datasets/vfj32bpjsf/2), lisensi CC BY 4.0.
""")
    st.subheader("Daftar aksara yang dikenali")
    st.dataframe(pd.DataFrame([{"Kelas": l, "Nama": aksara_info(l)[0], "Daerah": aksara_info(l)[1]} for l in labels]),
                 width="stretch", hide_index=True)
