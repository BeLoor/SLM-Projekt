# Umgebung für die OCR-Tests aus ADR 002.
# Ubuntu 22.04 wie auf dem Host (ADR 003). Damit hat Tesseract dieselbe
# Version (4.1.1) wie im ersten Testlauf ohne Container.
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 python3-pip \
        tesseract-ocr tesseract-ocr-deu tesseract-ocr-osd \
        poppler-utils \
        libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Feste Version, damit die Testergebnisse reproduzierbar bleiben
RUN pip3 install --no-cache-dir --upgrade pip \
    && pip3 install --no-cache-dir docling==2.152.0

# Docling lädt seine Modelle beim ersten Lauf nach $HOME.
# /cache liegt in einem Volume, damit das nur einmal passiert.
RUN mkdir /cache && chmod 777 /cache
ENV HOME=/cache \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Das Repository wird nach /app gemountet (siehe docker-compose.yml).
# Pfade wie data/raw gelten deshalb im Container genauso wie auf dem Host.
WORKDIR /app
ENTRYPOINT ["python3", "-m", "experiments.ocr.run_ocr"]
