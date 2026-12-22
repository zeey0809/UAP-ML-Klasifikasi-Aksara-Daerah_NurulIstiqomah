# Dockerfile untuk Hugging Face Spaces (SDK: Docker).
# Kode diambil langsung dari repo GitHub, jadi Space cukup berisi file ini dan README.md.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 HOME=/tmp TF_CPP_MIN_LOG_LEVEL=2
WORKDIR /app

# Unduh isi repo GitHub (otomatis terunduh ulang kalau ada commit baru)
ADD https://github.com/zeey0809/UAP-ML-Klasifikasi-Aksara-Daerah_NurulIstiqomah/archive/refs/heads/main.zip /tmp/repo.zip
RUN python -m zipfile -e /tmp/repo.zip /tmp/ \
 && cp -r /tmp/UAP-ML-Klasifikasi-Aksara-Daerah_NurulIstiqomah-main/. /app/ \
 && rm -rf /tmp/repo.zip /tmp/UAP-ML-Klasifikasi-Aksara-Daerah_NurulIstiqomah-main

RUN pip install --no-cache-dir -r requirements-flask.txt

EXPOSE 7860
CMD ["gunicorn", "-b", "0.0.0.0:7860", "-w", "1", "--threads", "4", "--timeout", "180", "flask_app:app"]
