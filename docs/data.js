window.AKSARA_DATA = {
 "labels": [
  "Bali",
  "Bima",
  "Jawa",
  "Sunda"
 ],
 "aksara": {
  "Bali": {
   "nama": "Aksara Bali",
   "daerah": "Bali",
   "ket": "Turunan aksara Kawi. Masih dipakai pada papan nama, lontar, dan upacara adat di Bali.",
   "contoh": "ᬅᬓ᭄ᬱᬭ"
  },
  "Bima": {
   "nama": "Aksara Bima",
   "daerah": "Nusa Tenggara Barat",
   "ket": "Disebut juga aksara Mbojo, ditemukan pada naskah-naskah Kesultanan Bima.",
   "contoh": "Mbojo"
  },
  "Jawa": {
   "nama": "Aksara Jawa",
   "daerah": "Jawa Tengah, DIY, Jawa Timur",
   "ket": "Dikenal sebagai Hanacaraka, terdiri dari 20 aksara dasar dan berkembang dari aksara Kawi.",
   "contoh": "ꦲꦏ꧀ꦱꦫ"
  },
  "Sunda": {
   "nama": "Aksara Sunda",
   "daerah": "Jawa Barat dan Banten",
   "ket": "Aksara Sunda Baku dipakai kembali untuk menulis bahasa Sunda modern.",
   "contoh": "ᮃᮊ᮪ᮞᮛ"
  }
 },
 "model": [
  {
   "kunci": "cnn",
   "nama": "Custom CNN",
   "berkas": "model/cnn/model.json",
   "last_conv": "last_conv",
   "preprocess": "scale_01"
  },
  {
   "kunci": "mobilenetv2",
   "nama": "MobileNetV2 (Transfer Learning)",
   "berkas": "model/mobilenetv2/model.json",
   "last_conv": "out_relu",
   "preprocess": "scale_pm1"
  }
 ]
};
