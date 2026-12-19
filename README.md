# 📜 AksaraScan Nusantara
### Klasifikasi Tulisan Tangan Aksara Daerah Nusantara Menggunakan CNN dan MobileNetV2 Berbasis Web dengan Grad-CAM

**Nama:** Nurul Istiqomah  
**NIM:** _202310370311225_  
**Kelas:** Machine Learning 7A  
**Tema:** Culture

🔗 **Live Demo:** _https://uap-ml-klasifikasi-aksara-daerahnurulistiqomah-g5fszjwrvfk2ysq.streamlit.app/_

---

## 1. Deskripsi Project

### Latar Belakang
Indonesia memiliki banyak aksara daerah, seperti aksara Jawa, Bali, Sunda, Batak, dan Lontara. Saat ini aksara-aksara tersebut makin jarang dipakai dan dikenali generasi muda. Karena bentuk karakternya mirip satu sama lain, orang awam sulit membedakan jenis aksara hanya dengan melihat tulisannya.

### Tujuan
1. Membangun model deep learning yang dapat mengenali **jenis aksara daerah** dari gambar tulisan tangan.
2. Membandingkan performa **Custom CNN** (dilatih dari nol) dengan **MobileNetV2** (transfer learning).
3. Menyajikan model dalam **aplikasi web** yang interaktif, dilengkapi **Grad-CAM** untuk menjelaskan bagian goresan yang diperhatikan model.

### Dataset
- **Sumber:** [Indonesian Local Script Characters, Mendeley Data](https://data.mendeley.com/datasets/vfj32bpjsf/2) (CC BY 4.0)
- **Jenis data:** Image Data (gambar tulisan tangan per karakter)
- **Kelas (4 aksara):**

| Aksara | Jumlah gambar asli | Isi |
|---|---|---|
| Sunda | 31.106 | 7 subfolder vokal (A, E, Eu, I, O, U, É) |
| Bali | 13.461 | huruf (10.973) dan angka (2.488) |
| Jawa | 13.261 | all_class (12.195) dan variations (1.066) |
| Bima | 2.200 | 22 karakter × 100 gambar |
| **Total** | **60.028** | |

- **Penyeimbangan data:** jumlah per kelas sangat tidak seimbang (Sunda 14× lebih banyak dari Bima), jadi tiap kelas diambil acak **maksimal 3.000 gambar** (`--max-per-class 3000`). Hasilnya sekitar 11.200 gambar, dan sisa ketidakseimbangan ditangani dengan class weight.
- **Augmentasi offline:** tidak diperlukan karena jumlah data sudah jauh di atas 5.000. Augmentasi hanya dilakukan on-the-fly saat training.
- **Pembagian data:** 70% train, 15% validation, 15% test (stratified)

## 2. Langkah Instalasi

```bash
# 1. Clone repository
git clone https://github.com/zeey0809/UAP-ML-Klasifikasi-Aksara-Daerah_NurulIstiqomah.git
cd UAP-ML-Klasifikasi-Aksara-Daerah_NurulIstiqomah

# 2. Install dependency (pilih salah satu)
pdm install                       # menggunakan PDM
pip install -r requirements.txt   # atau menggunakan pip

# 3. Jalankan aplikasi web (model sudah tersedia di folder models/)
streamlit run app.py
```

### Melatih ulang model dari awal
1. Unduh dataset dari Mendeley, lalu ekstrak ke folder `data/raw/`.
2. Jalankan:
```bash
python -m src.prepare_data --max-per-class 3000   # cek, seimbangkan & bagi data
python -m src.train --model all     # latih CNN dan MobileNetV2
python -m src.evaluate              # evaluasi + grafik perbandingan
```
Dengan PDM cukup menjalankan `pdm run prepare`, `pdm run train`, `pdm run evaluate`, dan `pdm run app`.

### Struktur Folder
```
├── app.py                  # aplikasi web Streamlit
├── src/
│   ├── config.py           # konfigurasi (ukuran gambar, path, daftar model)
│   ├── prepare_data.py     # cek data, augmentasi offline, split train/val/test
│   ├── data.py             # pipeline tf.data + augmentasi on-the-fly
│   ├── models.py           # arsitektur Custom CNN & MobileNetV2
│   ├── train.py            # training kedua model
│   ├── evaluate.py         # evaluasi, confusion matrix, perbandingan
│   ├── gradcam.py          # Explainable AI (Grad-CAM)
│   └── preprocess.py       # preprocessing gambar (dipakai training & web)
├── models/                 # model hasil training (.keras) + labels.json
├── reports/                # grafik & tabel hasil evaluasi
├── requirements.txt
└── pyproject.toml          # konfigurasi PDM
```

## 3. Deskripsi Model

| | Custom CNN | MobileNetV2 |
|---|---|---|
| Pendekatan | Dilatih dari nol | Transfer learning (bobot ImageNet) |
| Arsitektur | 3 blok (Conv-BN-ReLU ×2 + MaxPool + Dropout), Conv 256, GAP, Dense 256 | MobileNetV2 + GAP + Dense 256 |
| Ukuran input | 128×128×3 | 128×128×3 |
| Normalisasi | piksel / 255 | piksel ke rentang -1..1 |
| Strategi training | Adam (lr 1e-3) | Fase 1: base dibekukan (lr 1e-3). Fase 2: fine-tune 40 layer terakhir (lr 1e-5) |

Pengaturan yang sama untuk kedua model:
- **Augmentasi on-the-fly:** rotasi kecil, zoom, geser, dan kontras. Tidak memakai flip karena membalik karakter bisa mengubah bentuk hurufnya.
- **Class weight** untuk mengatasi jumlah data per kelas yang tidak seimbang.
- **Callback:** EarlyStopping, ReduceLROnPlateau, ModelCheckpoint (menyimpan model dengan val_accuracy terbaik).

## 4. Hasil dan Analisis

### Perbandingan Model (data test)
Data test: 1.680 gambar (Bali 450, Bima 330, Jawa 450, Sunda 450). Pembagian data: train 7.840, validation 1.680, test 1.680.

| Model | Accuracy | Precision (macro) | Recall (macro) | F1-score (macro) | Parameter | Waktu training | Inferensi |
|---|---|---|---|---|---|---|---|
| Custom CNN | **0.9875** | **0.9886** | **0.9883** | **0.9883** | 651.108 | 12,1 menit | 8,35 ms/gambar |
| MobileNetV2 | 0.9857 | 0.9860 | 0.9867 | 0.9863 | 2.586.948 | 17,7 menit | 21,14 ms/gambar |

**F1-score per kelas**

| Aksara | Custom CNN | MobileNetV2 |
|---|---|---|
| Bali | 0.9807 | 0.9877 |
| Bima | 0.9985 | 0.9940 |
| Jawa | 0.9783 | 0.9790 |
| Sunda | 0.9955 | 0.9844 |

![Perbandingan](reports/model_comparison.png)

### Kurva Training
![CNN](reports/cnn_training_curve.png)
![MobileNetV2](reports/mobilenetv2_training_curve.png)

### Confusion Matrix
![CNN](reports/cnn_confusion_matrix.png)
![MobileNetV2](reports/mobilenetv2_confusion_matrix.png)

### Grad-CAM
![Grad-CAM](reports/mobilenetv2_gradcam_samples.png)

### Analisis
_(tulis analisis kamu sendiri, contoh poin yang bisa dibahas:)_
- Model mana yang lebih akurat dan berapa selisihnya?
- Aksara mana yang paling sering tertukar (lihat confusion matrix), dan kenapa bentuknya mirip?
- Apakah ada overfitting (lihat jarak kurva train dan validation)?
- Trade-off ukuran model dan kecepatan inferensi (kolom Parameter dan ms/gambar).
- Apa yang terlihat dari Grad-CAM: apakah model fokus pada goresan karakter atau pada latar?

## 5. Live Demo
🔗 _(isi link Streamlit Community Cloud)_

### Fitur Web
- Upload satu atau beberapa gambar sekaligus, atau ambil foto langsung dari kamera
- Pilih model, atau tampilkan prediksi kedua model berdampingan
- Hasil prediksi dengan persentase keyakinan, grafik top-k kandidat, dan info asal daerah aksara
- Grad-CAM (Explainable AI) untuk melihat area yang diperhatikan model
- Halaman performa: tabel perbandingan, confusion matrix, kurva training, dan ringkasan dataset
