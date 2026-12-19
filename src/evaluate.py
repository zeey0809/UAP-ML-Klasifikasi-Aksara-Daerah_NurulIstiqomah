"""Tahap 3: evaluasi kedua model pada data test dan membuat perbandingan.

    python -m src.evaluate

Output di folder reports/:
- <model>_classification_report.csv  : precision, recall, F1 per kelas
- <model>_confusion_matrix.png
- <model>_training_curve.png
- <model>_gradcam_samples.png         : contoh Grad-CAM pada data test
- model_comparison.csv / .md / .png  : tabel & grafik perbandingan dua model
"""
import json
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)

from .config import LABELS_PATH, MODELS, REPORT_DIR
from .data import make_dataset, read_split
from .gradcam import make_gradcam_heatmap, overlay_heatmap
from .preprocess import apply_model_preprocess, load_image


def plot_history(name, display):
    path = REPORT_DIR / f"{name}_history.json"
    if not path.exists():
        return
    h = json.load(open(path))["history"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    for key, a, title in [("accuracy", ax[0], "Accuracy"), ("loss", ax[1], "Loss")]:
        a.plot(h[key], label="train")
        a.plot(h[f"val_{key}"], label="validation")
        a.set_title(f"{display} - {title}")
        a.set_xlabel("Epoch")
        a.legend()
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / f"{name}_training_curve.png", dpi=120)
    plt.close(fig)


def plot_confusion(name, display, y_true, y_pred, class_names):
    cm = confusion_matrix(y_true, y_pred, labels=range(len(class_names)))
    size = max(6, len(class_names) * 0.6)
    fig, ax = plt.subplots(figsize=(size + 2, size))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=class_names,
                yticklabels=class_names, ax=ax, cbar=False)
    ax.set_xlabel("Prediksi")
    ax.set_ylabel("Label Asli")
    ax.set_title(f"Confusion Matrix - {display}")
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / f"{name}_confusion_matrix.png", dpi=120)
    plt.close(fig)


def gradcam_samples(name, model, cfg, test_df, class_names, n=6):
    sample = test_df.groupby("label").head(1).head(n)
    fig, axes = plt.subplots(2, len(sample), figsize=(3 * len(sample), 6.5))
    axes = np.array(axes).reshape(2, -1)
    for i, (_, row) in enumerate(sample.iterrows()):
        raw = load_image(row["path"])
        x = apply_model_preprocess(raw[None, ...], cfg["preprocess"])
        probs = model.predict(x, verbose=0)[0]
        idx = int(np.argmax(probs))
        heat = make_gradcam_heatmap(model, x, cfg["last_conv"], idx)
        axes[0, i].imshow(raw.astype(np.uint8))
        axes[0, i].set_title(f"Asli: {row['label']}", fontsize=9)
        axes[1, i].imshow(overlay_heatmap(raw.astype(np.uint8), heat))
        axes[1, i].set_title(f"Pred: {class_names[idx]} ({probs[idx]:.0%})", fontsize=9)
        axes[0, i].axis("off")
        axes[1, i].axis("off")
    fig.suptitle(f"Grad-CAM - {cfg['display_name']}")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / f"{name}_gradcam_samples.png", dpi=110)
    plt.close(fig)


def main():
    class_names = json.load(open(LABELS_PATH))
    test_df = read_split("test")
    rows = []
    for name, cfg in MODELS.items():
        if not cfg["file"].exists():
            print(f"[!] {cfg['file']} belum ada, dilewati.")
            continue
        print(f"\nEvaluasi {cfg['display_name']} ...")
        model = tf.keras.models.load_model(cfg["file"])
        ds = make_dataset(test_df, class_names, lambda x: apply_model_preprocess(x, cfg["preprocess"]))
        y_true = np.concatenate([y.numpy() for _, y in ds])
        t0 = time.time()
        probs = model.predict(ds, verbose=0)
        infer_ms = (time.time() - t0) / len(y_true) * 1000
        y_pred = probs.argmax(1)

        report = classification_report(y_true, y_pred, labels=range(len(class_names)),
                                       target_names=class_names, output_dict=True, zero_division=0)
        pd.DataFrame(report).T.round(4).to_csv(REPORT_DIR / f"{name}_classification_report.csv")
        print(classification_report(y_true, y_pred, labels=range(len(class_names)),
                                    target_names=class_names, zero_division=0))

        plot_history(name, cfg["display_name"])
        plot_confusion(name, cfg["display_name"], y_true, y_pred, class_names)
        gradcam_samples(name, model, cfg, test_df, class_names)

        hist_path = REPORT_DIR / f"{name}_history.json"
        meta = json.load(open(hist_path)) if hist_path.exists() else {}
        rows.append({
            "Model": cfg["display_name"],
            "Accuracy": accuracy_score(y_true, y_pred),
            "Precision (macro)": precision_score(y_true, y_pred, average="macro", zero_division=0),
            "Recall (macro)": recall_score(y_true, y_pred, average="macro", zero_division=0),
            "F1-score (macro)": f1_score(y_true, y_pred, average="macro", zero_division=0),
            "Parameter": meta.get("params", model.count_params()),
            "Waktu training (menit)": round(meta.get("train_seconds", 0) / 60, 1),
            "Inferensi (ms/gambar)": round(infer_ms, 2),
        })

    if not rows:
        raise SystemExit("Belum ada model. Jalankan dulu: python -m src.train")
    comp = pd.DataFrame(rows)
    comp.to_csv(REPORT_DIR / "model_comparison.csv", index=False)
    with open(REPORT_DIR / "model_comparison.md", "w") as f:
        f.write(comp.round(4).to_markdown(index=False))
    print("\n=== PERBANDINGAN MODEL ===")
    print(comp.round(4).to_string(index=False))

    metrics = ["Accuracy", "Precision (macro)", "Recall (macro)", "F1-score (macro)"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    comp.set_index("Model")[metrics].T.plot(kind="bar", ax=ax, rot=0)
    ax.set_ylim(0, 1.05)
    ax.set_title("Perbandingan Performa Model pada Data Test")
    ax.grid(axis="y", alpha=0.3)
    for c in ax.containers:
        ax.bar_label(c, fmt="%.3f", fontsize=8)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "model_comparison.png", dpi=120)
    plt.close(fig)
    print(f"\nSemua laporan tersimpan di {REPORT_DIR}")


if __name__ == "__main__":
    main()
