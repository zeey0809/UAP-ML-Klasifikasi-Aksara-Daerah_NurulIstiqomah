"""AksaraScan: klasifikasi tulisan tangan aksara daerah Nusantara.

Jalankan:  streamlit run app.py
"""
import json

import numpy as np
import pandas as pd
import streamlit as st
import tensorflow as tf

from src.config import LABELS_PATH, MODELS, REPORT_DIR
from src.gradcam import make_gradcam_heatmap, overlay_heatmap
from src.preprocess import apply_model_preprocess, load_image

st.set_page_config(page_title="AksaraScan", page_icon="📜", layout="wide")

# ------------------------------------------------------------------ gaya tampilan
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=IBM+Plex+Sans:wght@400;500;600&family=Noto+Sans+Javanese&display=swap');

:root{
  --kertas:#F7F3EB; --kertas-2:#EFE7D8; --tinta:#2B2118; --tinta-2:#6B5D4F;
  --sogan:#8B3A1E; --sogan-muda:#E9D3C4; --garis:#DDD2BF;
}
.stApp{background:var(--kertas);}
html, body, .stApp, p, li, label, input, textarea, button, .stMarkdown{
  font-family:'IBM Plex Sans',sans-serif; color:var(--tinta);
}
h1,h2,h3{font-family:'Fraunces',serif !important; color:var(--tinta) !important; letter-spacing:-.01em;}
[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer{visibility:hidden;}
.block-container{padding-top:2.2rem; max-width:1150px;}

/* sidebar */
[data-testid="stSidebar"]{background:var(--kertas-2); border-right:1px solid var(--garis);}
[data-testid="stSidebar"] h3{font-size:1.05rem;}

/* header */
.kepala{display:flex; justify-content:space-between; align-items:flex-end;
  border-bottom:2px solid var(--tinta); padding-bottom:.9rem; margin-bottom:.4rem;}
.kepala .kecil{font-size:.78rem; letter-spacing:.14em; text-transform:uppercase; color:var(--sogan); font-weight:600;}
.kepala h1{font-size:2.9rem; margin:.15rem 0 .2rem 0; line-height:1;}
.kepala p{margin:0; color:var(--tinta-2); max-width:560px;}
.kepala .hiasan{font-family:'Noto Sans Javanese','Javanese Text',serif; font-size:3.2rem; color:var(--sogan); opacity:.85; line-height:1;}

/* tab */
.stTabs [data-baseweb="tab-list"]{gap:1.6rem; border-bottom:1px solid var(--garis);}
.stTabs [data-baseweb="tab"]{padding:.6rem 0; font-weight:500; color:var(--tinta-2);}
.stTabs [aria-selected="true"]{color:var(--tinta) !important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--sogan);}

/* unggah */
[data-testid="stFileUploaderDropzone"]{background:#FBF8F2; border:1.5px dashed #C9B89C; border-radius:6px;}

/* kartu hasil */
.kartu{background:#FFFDF8; border:1px solid var(--garis); border-radius:6px; padding:1.3rem 1.4rem; margin-bottom:1rem;}
.kartu .label{font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:var(--tinta-2); font-weight:600;}
.kartu .tebakan{font-family:'Fraunces',serif; font-size:2.1rem; line-height:1.1; margin:.35rem 0 .15rem;}
.kartu .daerah{color:var(--sogan); font-weight:500; font-size:.95rem;}
.kartu .ket{color:var(--tinta-2); font-size:.92rem; margin:.7rem 0 1rem; line-height:1.5;}
.yakin{display:flex; justify-content:space-between; font-size:.85rem; margin-bottom:.3rem;}
.yakin b{font-size:1rem;}
.meter{height:8px; background:var(--kertas-2); border-radius:4px; overflow:hidden;}
.meter i{display:block; height:100%; background:var(--sogan);}
.baris{display:grid; grid-template-columns:70px 1fr 52px; align-items:center; gap:.6rem; font-size:.85rem; margin:.35rem 0;}
.baris .bar{height:6px; background:var(--kertas-2); border-radius:3px; overflow:hidden;}
.baris .bar i{display:block; height:100%; background:#B08968;}
.baris.utama .bar i{background:var(--sogan);}
.baris span:last-child{text-align:right; color:var(--tinta-2); font-variant-numeric:tabular-nums;}
.garis-tipis{border-top:1px solid var(--garis); margin:1rem 0 .6rem;}
.catatan{background:#FBF1E6; border-left:3px solid var(--sogan); padding:.6rem .8rem; font-size:.85rem; color:var(--tinta); margin-top:.8rem; border-radius:0 4px 4px 0;}
.judul-gambar{font-size:.78rem; color:var(--tinta-2); margin:.3rem 0 .8rem;}

/* angka ringkas */
.angka{background:#FFFDF8; border:1px solid var(--garis); border-radius:6px; padding:1rem 1.1rem; min-height:112px;}
.banding{background:#FFFDF8; border:1px solid var(--garis); border-radius:6px; padding:1.1rem 1.3rem;}
.banding .grup{margin:.2rem 0 .9rem;} .banding .grup:last-child{margin-bottom:0;}
.banding .nama-metrik{font-size:.78rem; letter-spacing:.12em; text-transform:uppercase; color:var(--tinta-2); font-weight:600; margin-bottom:.25rem;}
.banding .baris{grid-template-columns:150px 1fr 64px;}
.legenda{display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:6px; vertical-align:middle;}
.angka .label{font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--tinta-2); font-weight:600;}
.angka .nilai{font-family:'Fraunces',serif; font-size:1.9rem; margin-top:.2rem;}
.angka .sub{font-size:.8rem; color:var(--tinta-2);}
.kosong{border:1.5px dashed var(--garis); border-radius:6px; padding:2.2rem; text-align:center; color:var(--tinta-2);}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ data aksara
AKSARA_INFO = {
    "bali": ("Aksara Bali", "Bali", "Turunan aksara Kawi. Masih dipakai pada papan nama, lontar, dan upacara adat di Bali."),
    "batak": ("Surat Batak", "Sumatra Utara", "Dipakai suku Batak pada kitab pustaha."),
    "bima": ("Aksara Bima (Mbojo)", "Nusa Tenggara Barat", "Aksara masyarakat Bima, ditemukan pada naskah-naskah Kesultanan Bima."),
    "jawa": ("Aksara Jawa", "Jawa Tengah, DIY, Jawa Timur", "Dikenal juga sebagai Hanacaraka, terdiri dari 20 aksara dasar dan berkembang dari aksara Kawi."),
    "java": ("Aksara Jawa", "Jawa Tengah, DIY, Jawa Timur", "Dikenal juga sebagai Hanacaraka, terdiri dari 20 aksara dasar dan berkembang dari aksara Kawi."),
    "lontara": ("Aksara Lontara", "Sulawesi Selatan", "Dipakai untuk bahasa Bugis dan Makassar."),
    "sunda": ("Aksara Sunda", "Jawa Barat dan Banten", "Aksara Sunda Baku dipakai kembali untuk menulis bahasa Sunda modern."),
}


def aksara_info(label):
    for k, v in AKSARA_INFO.items():
        if k in label.lower():
            return v
    return (label, "-", "")


def persen(x, d=1):
    return f"{x * 100:.{d}f}".replace(".", ",") + "%"


def koma(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------ model
@st.cache_resource(show_spinner="Memuat model...")
def load_models():
    out = {}
    for name, cfg in MODELS.items():
        if cfg["file"].exists():
            out[name] = tf.keras.models.load_model(cfg["file"], compile=False)
    return out


@st.cache_data
def load_labels():
    return json.load(open(LABELS_PATH)) if LABELS_PATH.exists() else []


def mirip_kertas(raw):
    """Cek sederhana: tulisan aksara umumnya berupa goresan gelap di latar terang."""
    abu = raw.mean(axis=2)
    return (abu > 150).mean() > 0.5


def kartu_hasil(nama_model, probs, labels, top_k):
    idx = int(np.argmax(probs))
    judul, daerah, ket = aksara_info(labels[idx])
    urut = np.argsort(probs)[::-1][:top_k]
    baris = "".join(
        f'<div class="baris{" utama" if i == idx else ""}"><span>{labels[i]}</span>'
        f'<div class="bar"><i style="width:{probs[i] * 100:.1f}%"></i></div><span>{persen(probs[i])}</span></div>'
        for i in urut
    )
    return f"""
<div class="kartu">
  <div class="label">{nama_model}</div>
  <div class="tebakan">{judul}</div>
  <div class="daerah">{daerah}</div>
  <div class="ket">{ket}</div>
  <div class="yakin"><span>Tingkat keyakinan</span><b>{persen(probs[idx])}</b></div>
  <div class="meter"><i style="width:{probs[idx] * 100:.1f}%"></i></div>
  <div class="garis-tipis"></div>
  <div class="label" style="margin-bottom:.3rem">Peluang tiap kelas</div>
  {baris}
</div>"""


def angka(label, nilai, sub=""):
    return f'<div class="angka"><div class="label">{label}</div><div class="nilai">{nilai}</div><div class="sub">{sub or "&nbsp;"}</div></div>'


models = load_models()
labels = load_labels()

# ------------------------------------------------------------------ header
st.markdown("""
<div class="kepala">
  <div>
    <div class="kecil">Proyek Akhir Machine Learning &middot; Tema Budaya</div>
    <h1>AksaraScan</h1>
    <p>Mengenali jenis aksara daerah Nusantara dari gambar tulisan tangan.</p>
  </div>
  <div class="hiasan">ꦲꦏ꧀ꦱꦫ</div>
</div>
""", unsafe_allow_html=True)

if not models or not labels:
    st.error("Model belum tersedia. Latih dulu dengan `python -m src.train`.")
    st.stop()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### Pengaturan")
    pilihan = {MODELS[n]["display_name"]: n for n in models}
    opsi = list(pilihan) + (["Bandingkan kedua model"] if len(models) > 1 else [])
    mode = st.radio("Model yang dipakai", opsi)
    tampil_cam = st.toggle("Tampilkan Grad-CAM", value=True,
                           help="Peta panas yang menunjukkan bagian gambar yang paling diperhatikan model.")
    top_k = st.slider("Jumlah kelas yang ditampilkan", 2, len(labels), len(labels))
    st.markdown("---")
    st.caption("Tips: gunakan foto satu karakter, ditulis dengan tinta gelap di atas kertas putih, "
               "dan usahakan pencahayaan merata.")

tab_klas, tab_performa, tab_tentang = st.tabs(["Klasifikasi", "Performa Model", "Tentang"])

# ------------------------------------------------------------------ tab klasifikasi
with tab_klas:
    kiri, kanan = st.columns([1, 1], gap="large")
    with kiri:
        files = st.file_uploader("Unggah gambar tulisan aksara", type=["png", "jpg", "jpeg", "bmp", "webp"],
                                 accept_multiple_files=True)
    with kanan:
        pakai_kamera = st.toggle("Ambil foto dengan kamera")
        foto = st.camera_input("Arahkan kamera ke tulisan", label_visibility="collapsed") if pakai_kamera else None

    sumber = list(files or []) + ([foto] if foto else [])
    nama_list = list(models) if mode == "Bandingkan kedua model" else [pilihan[mode]]

    if not sumber:
        st.markdown('<div class="kosong">Belum ada gambar. Unggah foto tulisan aksara atau gunakan kamera '
                    'untuk memulai.</div>', unsafe_allow_html=True)

    for src in sumber:
        raw = load_image(src)
        img8 = raw.astype(np.uint8)
        st.markdown(f"#### {getattr(src, 'name', 'Foto kamera')}")

        hasil = []
        for name in nama_list:
            cfg = MODELS[name]
            x = apply_model_preprocess(raw[None, ...], cfg["preprocess"])
            probs = models[name].predict(x, verbose=0)[0]
            cam = None
            if tampil_cam:
                heat = make_gradcam_heatmap(models[name], x, cfg["last_conv"], int(np.argmax(probs)))
                cam = overlay_heatmap(img8, heat) if heat.max() > 1e-6 else "kosong"
            hasil.append((cfg["display_name"], probs, cam))

        kolom = st.columns([0.8] + [1.2] * len(hasil), gap="large")
        with kolom[0]:
            st.image(img8, width="stretch")
            st.markdown('<div class="judul-gambar">Gambar masukan</div>', unsafe_allow_html=True)
            if not mirip_kertas(raw):
                st.markdown('<div class="catatan">Gambar ini tidak tampak seperti tulisan di atas kertas terang. '
                            'Model hanya mengenal 4 jenis aksara, jadi hasilnya bisa tidak bermakna.</div>',
                            unsafe_allow_html=True)
            elif max(float(p.max()) for _, p, _ in hasil) < 0.6:
                st.markdown('<div class="catatan">Keyakinan model rendah. Coba foto yang lebih jelas.</div>',
                            unsafe_allow_html=True)
        for col, (nama, probs, cam) in zip(kolom[1:], hasil):
            with col:
                st.markdown(kartu_hasil(nama, probs, labels, top_k), unsafe_allow_html=True)
                if isinstance(cam, str):
                    st.markdown('<div class="judul-gambar">Grad-CAM tidak menemukan area yang menonjol untuk gambar '
                                'ini (gradien bernilai nol).</div>', unsafe_allow_html=True)
                elif cam is not None:
                    st.image(cam, width="stretch")
                    st.markdown('<div class="judul-gambar">Grad-CAM: warna merah menandai bagian yang paling '
                                'memengaruhi keputusan model.</div>', unsafe_allow_html=True)
        st.markdown('<div class="garis-tipis"></div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ tab performa
with tab_performa:
    comp_path = REPORT_DIR / "model_comparison.csv"
    if comp_path.exists():
        comp = pd.read_csv(comp_path)
        st.markdown("### Hasil pada data uji")
        for _, r in comp.iterrows():
            st.markdown(f"**{r['Model']}**")
            c = st.columns(4)
            c[0].markdown(angka("Akurasi", persen(r["Accuracy"], 2), "data uji"), unsafe_allow_html=True)
            c[1].markdown(angka("F1-score", koma(r["F1-score (macro)"]), "rata-rata makro"), unsafe_allow_html=True)
            c[2].markdown(angka("Parameter", f"{int(r['Parameter']):,}".replace(",", "."), "bobot yang dilatih"),
                          unsafe_allow_html=True)
            c[3].markdown(angka("Waktu prediksi", koma(r["Inferensi (ms/gambar)"], 1) + " ms", "per gambar"),
                          unsafe_allow_html=True)
            st.write("")
        warna = ["#8B3A1E", "#B08968"]
        legenda = " &nbsp; ".join(f'<span class="legenda" style="background:{warna[i % 2]}"></span>{m}'
                                  for i, m in enumerate(comp["Model"]))
        isi = ""
        for metrik in ["Accuracy", "Precision (macro)", "Recall (macro)", "F1-score (macro)"]:
            baris = "".join(
                f'<div class="baris"><span>{r["Model"].split(" (")[0]}</span><div class="bar">'
                f'<i style="width:{r[metrik] * 100:.1f}%;background:{warna[i % 2]}"></i></div>'
                f'<span>{koma(r[metrik])}</span></div>'
                for i, (_, r) in enumerate(comp.iterrows()))
            isi += f'<div class="grup"><div class="nama-metrik">{metrik.replace(" (macro)", "")}</div>{baris}</div>'
        st.markdown("### Perbandingan metrik")
        st.markdown(f'<div class="banding"><div class="judul-gambar" style="margin-top:0">{legenda}</div>{isi}</div>',
                    unsafe_allow_html=True)
    else:
        st.info("Jalankan `python -m src.evaluate` untuk membuat laporan.")

    summ = REPORT_DIR / "dataset_summary.json"
    if summ.exists():
        s = json.load(open(summ))
        st.markdown("### Dataset")
        c = st.columns(4)
        c[0].markdown(angka("Total gambar", f"{s['final_total']:,}".replace(",", ".")), unsafe_allow_html=True)
        c[1].markdown(angka("Jumlah kelas", s["num_classes"]), unsafe_allow_html=True)
        c[2].markdown(angka("Data latih", f"{s['split']['train']:,}".replace(",", ".")), unsafe_allow_html=True)
        c[3].markdown(angka("Validasi / uji", f"{s['split']['val']:,} / {s['split']['test']:,}".replace(",", ".")),
                      unsafe_allow_html=True)

    st.markdown("### Detail per model")
    tabs = st.tabs([cfg["display_name"] for cfg in MODELS.values()])
    for t, (name, cfg) in zip(tabs, MODELS.items()):
        with t:
            for judul, f in [("Kurva training", f"{name}_training_curve.png"),
                             ("Confusion matrix", f"{name}_confusion_matrix.png"),
                             ("Contoh Grad-CAM", f"{name}_gradcam_samples.png")]:
                if (REPORT_DIR / f).exists():
                    st.markdown(f"**{judul}**")
                    st.image(str(REPORT_DIR / f), width="stretch")
            rep = REPORT_DIR / f"{name}_classification_report.csv"
            if rep.exists():
                st.markdown("**Precision, recall, dan F1 per kelas**")
                st.dataframe(pd.read_csv(rep, index_col=0).round(4), width="stretch")

# ------------------------------------------------------------------ tab tentang
with tab_tentang:
    kiri, kanan = st.columns([1.3, 1], gap="large")
    with kiri:
        st.markdown("""
### Latar belakang
Indonesia memiliki banyak aksara daerah, tetapi kini makin jarang dibaca dan dikenali.
Aplikasi ini mencoba membantu pengenalan aksara tradisional dengan menebak jenis aksara
dari sebuah gambar tulisan tangan.

### Cara kerja
Gambar diubah ukurannya menjadi 128 x 128 piksel, lalu diproses oleh dua model yang dibandingkan:

- **Custom CNN**, jaringan konvolusi yang dilatih dari awal.
- **MobileNetV2**, model pra-latih ImageNet yang disesuaikan ulang (*transfer learning*).

Grad-CAM dipakai untuk melihat bagian goresan mana yang paling memengaruhi keputusan model.

### Keterbatasan
Model hanya mengenal empat aksara di bawah ini. Gambar lain, misalnya foto wajah atau benda,
tetap akan dimasukkan ke salah satu kelas tersebut.

Dataset: [Indonesian Local Script Characters, Mendeley Data](https://data.mendeley.com/datasets/vfj32bpjsf/2) (CC BY 4.0).
""")
    with kanan:
        st.markdown("### Aksara yang dikenali")
        for l in labels:
            judul, daerah, ket = aksara_info(l)
            st.markdown(f'<div class="kartu" style="padding:.9rem 1.1rem"><div class="tebakan" '
                        f'style="font-size:1.3rem;margin:0">{judul}</div><div class="daerah">{daerah}</div>'
                        f'<div class="ket" style="margin:.4rem 0 0">{ket}</div></div>', unsafe_allow_html=True)