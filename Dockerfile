FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    build-essential \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgl1 \
 && apt-get clean \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# copy app code will be mounted in compose during development; still include default files
COPY app /app/app
COPY extractor /app/extractor
COPY pdf_pipeline.py /app/pdf_pipeline.py
COPY worker_main.py /app/worker_main.py
COPY merge_full_data.py /app/merge_full_data.py

CMD ["python", "/app/pdf_pipeline.py"]
