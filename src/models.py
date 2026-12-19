"""Definisi 2 model deep learning yang dibandingkan."""
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from .config import IMG_SIZE


def build_cnn(num_classes: int, img_size: int = IMG_SIZE) -> keras.Model:
    """Model 1: CNN yang dibangun dari nol (4 blok konvolusi)."""
    inputs = keras.Input(shape=(img_size, img_size, 3), name="input")
    x = inputs
    for i, filters in enumerate([32, 64, 128]):
        x = layers.Conv2D(filters, 3, padding="same", use_bias=False, name=f"conv{i+1}a")(x)
        x = layers.BatchNormalization(momentum=0.9)(x)
        x = layers.ReLU()(x)
        x = layers.Conv2D(filters, 3, padding="same", use_bias=False, name=f"conv{i+1}b")(x)
        x = layers.BatchNormalization(momentum=0.9)(x)
        x = layers.ReLU()(x)
        x = layers.MaxPooling2D()(x)
        x = layers.Dropout(0.2)(x)
    x = layers.Conv2D(256, 3, padding="same", use_bias=False)(x)
    x = layers.BatchNormalization(momentum=0.9)(x)
    x = layers.ReLU(name="last_conv")(x)          # dipakai Grad-CAM
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.4)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)
    return keras.Model(inputs, outputs, name="custom_cnn")


def build_mobilenetv2(num_classes: int, img_size: int = IMG_SIZE, weights="imagenet"):
    """Model 2: MobileNetV2 pre-trained ImageNet (transfer learning).

    Mengembalikan (model, base) supaya bagian base bisa di-freeze / unfreeze saat fine-tuning.
    Layer MobileNetV2 dibuat langsung di atas input yang sama sehingga layer 'out_relu'
    bisa diakses untuk Grad-CAM.
    """
    inputs = keras.Input(shape=(img_size, img_size, 3), name="input")
    base = keras.applications.MobileNetV2(include_top=False, weights=weights, input_tensor=inputs)
    x = layers.GlobalAveragePooling2D()(base.output)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)
    model = keras.Model(inputs, outputs, name="mobilenetv2_transfer")
    return model, base
