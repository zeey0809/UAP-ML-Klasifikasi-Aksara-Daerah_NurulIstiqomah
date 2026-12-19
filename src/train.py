"""Tahap 2: training kedua model.

    python -m src.train --model cnn
    python -m src.train --model mobilenetv2
    python -m src.train --model all        # dua-duanya berurutan

Hyperparameter bisa diubah lewat argumen, contoh: --epochs 40 --lr 0.001
"""
import argparse
import json
import time

import tensorflow as tf
from tensorflow import keras

from .config import LABELS_PATH, MODEL_DIR, MODELS, REPORT_DIR, SEED, IMG_SIZE
from .data import class_weights, make_dataset, read_split
from .models import build_cnn, build_mobilenetv2
from .preprocess import apply_model_preprocess


def callbacks(name):
    return [
        keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=6, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=3, min_lr=1e-6, verbose=1),
        keras.callbacks.ModelCheckpoint(str(MODEL_DIR / f"{name}.keras"), monitor="val_accuracy",
                                        save_best_only=True),
    ]


def merge_history(*histories):
    out = {}
    for h in histories:
        if h is None:
            continue
        for k, v in h.history.items():
            out.setdefault(k, []).extend(float(x) for x in v)
    return out


def train_one(name, class_names, train_df, val_df, args):
    cfg = MODELS[name]
    pre = lambda x: apply_model_preprocess(x, cfg["preprocess"])
    train_ds = make_dataset(train_df, class_names, pre, training=True)
    val_ds = make_dataset(val_df, class_names, pre)
    cw = class_weights(train_df, class_names)
    n = len(class_names)
    start = time.time()

    if name == "cnn":
        model = build_cnn(n, IMG_SIZE)
        model.compile(optimizer=keras.optimizers.Adam(args.lr or 1e-3),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        model.summary()
        h = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs,
                      class_weight=cw, callbacks=callbacks(name))
        history = merge_history(h)
    else:
        weights = None if args.no_pretrained else "imagenet"
        model, base = build_mobilenetv2(n, IMG_SIZE, weights=weights)
        # Fase 1: base di-freeze, hanya melatih classifier di atasnya
        base.trainable = False
        model.compile(optimizer=keras.optimizers.Adam(args.lr or 1e-3),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        model.summary(show_trainable=True)
        warm = max(1, args.epochs // 3)
        h1 = model.fit(train_ds, validation_data=val_ds, epochs=warm,
                       class_weight=cw, callbacks=callbacks(name))
        # Fase 2: fine-tuning, buka 40 layer terakhir MobileNetV2 dengan learning rate kecil
        base.trainable = True
        for layer in base.layers[:-40]:
            layer.trainable = False
        for layer in base.layers:
            if isinstance(layer, keras.layers.BatchNormalization):
                layer.trainable = False  # BN tetap beku agar stabil saat fine-tuning
        model.compile(optimizer=keras.optimizers.Adam(1e-5 if args.lr is None else args.lr / 100),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        h2 = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs,
                       initial_epoch=len(h1.history["loss"]),
                       class_weight=cw, callbacks=callbacks(name))
        history = merge_history(h1, h2)

    duration = time.time() - start
    # Pastikan yang tersimpan adalah bobot terbaik (EarlyStopping sudah restore best weights)
    model.save(cfg["file"])
    with open(REPORT_DIR / f"{name}_history.json", "w") as f:
        json.dump({"history": history, "train_seconds": duration,
                   "params": int(model.count_params())}, f, indent=2)
    print(f"\n[{cfg['display_name']}] selesai dalam {duration/60:.1f} menit -> {cfg['file']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["cnn", "mobilenetv2", "all"], default="all")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--no-pretrained", action="store_true",
                    help="MobileNetV2 tanpa bobot ImageNet (hanya untuk tes tanpa internet)")
    args = ap.parse_args()

    tf.keras.utils.set_random_seed(SEED)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    train_df, val_df = read_split("train"), read_split("val")
    class_names = sorted(train_df["label"].unique().tolist())
    with open(LABELS_PATH, "w") as f:
        json.dump(class_names, f, indent=2)
    print(f"{len(class_names)} kelas: {class_names}")

    names = ["cnn", "mobilenetv2"] if args.model == "all" else [args.model]
    for name in names:
        train_one(name, class_names, train_df, val_df, args)


if __name__ == "__main__":
    main()
