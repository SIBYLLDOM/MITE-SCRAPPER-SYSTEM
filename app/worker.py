# app/worker.py
from redis import Redis
from rq import Worker, Queue, Connection
from app import queue_config as config

listen = ["pdf_extract"]
redis_conn = Redis.from_url(config.REDIS_URL)

if __name__ == "__main__":
    with Connection(redis_conn):
        worker = Worker(map(Queue, listen))
        worker.work()
