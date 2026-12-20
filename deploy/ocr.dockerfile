FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    python3 python3-pip \
    tesseract-ocr tesseract-ocr-deu tesseract-ocr-osd \
    poppler-utils \
    libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --upgrade pip \
    && pip3 install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cu126 \
    && pip3 install --no-cache-dir docling==2.152.0 \
    && pip3 install --no-cache-dir easyocr pytesseract

RUN mkdir -p /usr/local/lib/python3.10/dist-packages/rapidocr/models \
    && chmod -R 777 /usr/local/lib/python3.10/dist-packages/rapidocr

ENV HOME=/cache \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
ENTRYPOINT ["python3", "-m", "experiments.ocr.run_ocr"]