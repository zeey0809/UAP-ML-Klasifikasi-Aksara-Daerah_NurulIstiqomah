"""Konversi model Keras 3 (.keras) ke format TensorFlow.js untuk GitHub Pages.

Kenapa lewat tf_keras? Konverter tensorflowjs masih memakai Keras 2, sedangkan model dilatih
dengan Keras 3. Jadi arsitektur dibangun ulang di tf_keras, bobot disalin per layer,
hasilnya dicek sama persis, baru diekspor ke model.json + file .bin.

Jalankan (cukup sekali, di Colab/Linux):
    pip install tf_keras tensorflowjs
    python tools/konversi_tfjs.py
"""
import sys, json
import numpy as np
import tensorflow as tf
import keras
import tf_keras
from tf_keras import layers as L

from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
MDIR = ROOT / "models"
OUT = ROOT / "docs" / "model"
N = len(json.load(open(f"{MDIR}/labels.json")))

def cnn_tfk():
    inp = tf_keras.Input((128, 128, 3), name="input")
    x = inp
    for i, f in enumerate([32, 64, 128]):
        for s in "ab":
            x = L.Conv2D(f, 3, padding="same", use_bias=False, name=f"conv{i+1}{s}")(x)
            x = L.BatchNormalization(momentum=0.9)(x)
            x = L.ReLU()(x)
        x = L.MaxPooling2D()(x)
        x = L.Dropout(0.2)(x)
    x = L.Conv2D(256, 3, padding="same", use_bias=False)(x)
    x = L.BatchNormalization(momentum=0.9)(x)
    x = L.ReLU(name="last_conv")(x)
    x = L.GlobalAveragePooling2D()(x)
    x = L.Dense(256, activation="relu")(x)
    x = L.Dropout(0.4)(x)
    out = L.Dense(N, activation="softmax", name="predictions")(x)
    return tf_keras.Model(inp, out, name="custom_cnn")

def mnet_tfk():
    inp = tf_keras.Input((128, 128, 3), name="input")
    base = tf_keras.applications.MobileNetV2(include_top=False, weights=None, input_tensor=inp)
    x = L.GlobalAveragePooling2D()(base.output)
    x = L.Dropout(0.3)(x)
    x = L.Dense(256, activation="relu")(x)
    x = L.Dropout(0.3)(x)
    out = L.Dense(N, activation="softmax", name="predictions")(x)
    return tf_keras.Model(inp, out, name="mobilenetv2_transfer")

rng = np.random.default_rng(0)
uji = rng.uniform(0, 255, (4, 128, 128, 3)).astype("float32")
hasil = {}
for nama, buat, pre in [("cnn", cnn_tfk, lambda x: x / 255.0), ("mobilenetv2", mnet_tfk, lambda x: x / 127.5 - 1)]:
    asli = keras.models.load_model(f"{MDIR}/{nama}.keras", compile=False)
    baru = buat()
    wa, wb = asli.get_weights(), baru.get_weights()
    assert len(wa) == len(wb), (nama, len(wa), len(wb))
    for a, b in zip(wa, wb):
        assert a.shape == b.shape, (nama, a.shape, b.shape)
    baru.set_weights(wa)
    pa = asli(pre(uji), training=False).numpy()
    pb = baru(pre(uji), training=False).numpy()
    print(nama, "selisih maks:", float(np.abs(pa - pb).max()), "| layer last_conv ada:",
          any(l.name == ("last_conv" if nama == "cnn" else "out_relu") for l in baru.layers))
    hasil[nama] = baru

import tensorflowjs as tfjs
import os
for nama, m in hasil.items():
    d = f"{OUT}/{nama}"
    os.makedirs(d, exist_ok=True)
    tfjs.converters.save_keras_model(m, d)
    print(nama, "->", sorted(os.listdir(d)))
