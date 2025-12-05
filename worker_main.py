# worker_main.py
import sys
import time
import logging

# ensure /app is importable (compose sets PYTHONPATH=/app but be defensive)
if "/app" not in sys.path:
    sys.path.insert(0, "/app")

from app import queue_config
from rq import Worker, Connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s [WORKER] %(levelname)s: %(message)s")

def main():
    redis_conn = queue_config.redis_conn
    queues = [queue_config.PDF_EXTRACT_QUEUE]
    logging.info("Starting RQ worker for queues: %s", queues)
    with Connection(redis_conn):
        w = Worker(queues)
        try:
            w.work(burst=False)
        except KeyboardInterrupt:
            logging.info("Worker interrupted")
            sys.exit(0)
        except Exception:
            logging.exception("Worker crashed")
            time.sleep(1)
            raise

if __name__ == "__main__":
    main()
