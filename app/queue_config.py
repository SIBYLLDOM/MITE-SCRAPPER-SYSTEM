# app/queue_config.py
import os
from redis import Redis
from rq import Queue

DATA_DIR = os.environ.get("DATA_DIR", "/data")

PDF_DIR = os.path.join(DATA_DIR, "PDF")
OUTPUT_DIR = os.path.join(DATA_DIR, "OUTPUT")
FULLDATA_DIR = os.path.join(DATA_DIR, "FULLDATA")
TEMP_DIR = os.path.join(DATA_DIR, "TEMP")

os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(FULLDATA_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
redis_conn = Redis.from_url(REDIS_URL)

PDF_EXTRACT_QUEUE = os.environ.get("PDF_EXTRACT_QUEUE", "pdf_extract")
queue = Queue(PDF_EXTRACT_QUEUE, connection=redis_conn)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "host.docker.internal"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "tender_automation_with_ai"),
}

# Backwards names
PDF_FOLDER = PDF_DIR
OUT_FOLDER = OUTPUT_DIR
FULLDATA_FOLDER = FULLDATA_DIR
