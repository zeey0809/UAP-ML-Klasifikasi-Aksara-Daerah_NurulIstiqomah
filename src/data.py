"""Pipeline tf.data untuk training dan evaluasi."""
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras import layers

from .config import BATCH_SIZE, IMG_SIZE, SEED, SPLIT_DIR


def read_split(name: str) -> pd.DataFrame:
    path = SPLIT_DIR / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"{path} tidak ada. Jalankan dulu: python -m src.prepare_data")
    return pd.read_csv(path)


def _load(path, label, img_size):
    raw = tf.io.read_file(path)
    img = tf.io.decode_image(raw, channels=3, expand_animations=False)
    img = tf.image.resize_with_pad(img, img_size, img_size)
    # resize_with_pad mengisi tepi dengan 0 (hitam); diganti putih agar sesuai latar tulisan
    mask = tf.image.resize_with_pad(tf.ones_like(img[..., :1], dtype=tf.float32), img_size, img_size)
    img = tf.cast(img, tf.float32) * mask + 255.0 * (1.0 - mask)
    return img, label


# Augmentasi on-the-fly (tidak menambah jumlah file, hanya variasi saat training).
# Tanpa flip horizontal/vertikal karena membalik huruf bisa mengubah makna karakter.
augmenter = tf.keras.Sequential([
    layers.RandomRotation(0.04, fill_mode="constant", fill_value=255.0),
    layers.RandomZoom(0.1, fill_mode="constant", fill_value=255.0),
    layers.RandomTranslation(0.08, 0.08, fill_mode="constant", fill_value=255.0),
    layers.RandomContrast(0.2),
], name="augmenter")


def make_dataset(df: pd.DataFrame, class_names, preprocess_fn, training=False,
                 img_size=IMG_SIZE, batch_size=BATCH_SIZE):
    index = {c: i for i, c in enumerate(class_names)}
    labels = df["label"].map(index).values.astype(np.int32)
    ds = tf.data.Dataset.from_tensor_slices((df["path"].values, labels))
    if training:
        ds = ds.shuffle(len(df), seed=SEED, reshuffle_each_iteration=True)
    ds = ds.map(lambda p, y: _load(p, y, img_size), num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.batch(batch_size)
    if training:
        ds = ds.map(lambda x, y: (augmenter(x, training=True), y), num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.map(lambda x, y: (preprocess_fn(x), y), num_parallel_calls=tf.data.AUTOTUNE)
    return ds.prefetch(tf.data.AUTOTUNE)


def class_weights(df: pd.DataFrame, class_names):
    """Bobot kelas untuk mengatasi data tidak seimbang."""
    counts = df["label"].value_counts()
    total, n = len(df), len(class_names)
    return {i: total / (n * counts.get(c, 1)) for i, c in enumerate(class_names)}
