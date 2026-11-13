FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-ara \
    tesseract-ocr-eng \
    tesseract-ocr-fra \
    tesseract-ocr-rus \
    tesseract-ocr-chi-sim \
    tesseract-ocr-spa \
    tesseract-ocr-deu \
    tesseract-ocr-jpn \
    tesseract-ocr-kor \
    tesseract-ocr-hin \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytesseract pillow opencv-python-headless

WORKDIR /app

COPY . .

CMD ["python", "ocr_server.py"]