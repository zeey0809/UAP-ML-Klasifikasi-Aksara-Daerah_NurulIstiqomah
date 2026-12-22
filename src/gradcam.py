"""Grad-CAM: menunjukkan bagian gambar yang paling memengaruhi keputusan model (XAI)."""
import cv2
import numpy as np
import tensorflow as tf


def make_gradcam_heatmap(model, img_batch, last_conv_name: str, class_index=None) -> np.ndarray:
    """Menghasilkan heatmap 2D (0..1) untuk gambar pertama di batch.

    Skor kelas diambil dari LOGIT (sebelum softmax), sesuai paper Grad-CAM. Kalau memakai
    probabilitas softmax, gradien hampir nol saat model sangat yakin (misal 100%) sehingga
    heatmap menjadi kosong.
    """
    lapis_akhir = model.layers[-1]                      # Dense(..., activation="softmax")
    grad_model = tf.keras.Model(model.inputs, [model.get_layer(last_conv_name).output, lapis_akhir.input])
    with tf.GradientTape() as tape:
        conv_out, fitur = grad_model(img_batch, training=False)
        logit = tf.matmul(fitur, lapis_akhir.kernel) + lapis_akhir.bias
        if class_index is None:
            class_index = int(tf.argmax(logit[0]))
        score = logit[:, class_index]
    grads = tape.gradient(score, conv_out)
    weights = tf.reduce_mean(grads, axis=(0, 1, 2))
    heatmap = tf.reduce_sum(conv_out[0] * weights, axis=-1)
    heatmap = tf.nn.relu(heatmap)
    heatmap = heatmap / (tf.reduce_max(heatmap) + 1e-8)
    return heatmap.numpy()


def overlay_heatmap(image_rgb: np.ndarray, heatmap: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    """Menumpuk heatmap berwarna di atas gambar asli. image_rgb: uint8 (H, W, 3)."""
    h, w = image_rgb.shape[:2]
    hm = cv2.resize(heatmap, (w, h))
    hm = np.uint8(255 * hm)
    color = cv2.applyColorMap(hm, cv2.COLORMAP_JET)
    color = cv2.cvtColor(color, cv2.COLOR_BGR2RGB)
    return cv2.addWeighted(image_rgb.astype(np.uint8), 1 - alpha, color, alpha, 0)
