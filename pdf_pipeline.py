# pdf_pipeline.py
import os
import time
import re
import requests
from playwright.sync_api import sync_playwright
from rq import Retry
import logging

import app.queue_config as config

def safe_name(text):
    return re.sub(r'[^A-Za-z0-9_-]', '_', text)

def db_connect():
    import mysql.connector
    return mysql.connector.connect(**config.DB_CONFIG)

def fetch_pending_tenders(limit=50):
    conn = db_connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT bid_number, detail_url
        FROM gem_tenders
        WHERE bid_number NOT IN (SELECT bid_number FROM gem_tender_docs)
        LIMIT %s
    """, (limit,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def save_doc_record(bid_number, detail_url, pdf_url, pdf_path, json_path):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO gem_tender_docs (bid_number, detail_url, pdf_url, pdf_path, json_path)
        VALUES (%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            pdf_url = VALUES(pdf_url),
            pdf_path = VALUES(pdf_path),
            json_path = VALUES(json_path)
    """, (bid_number, detail_url, pdf_url, pdf_path, json_path))
    conn.commit(); cur.close(); conn.close()

def extract_pdf_url(detail_url):
    if not detail_url:
        return None
    if detail_url.lower().endswith(".pdf"):
        return detail_url
    if "showbidDocument" in detail_url:
        return detail_url
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(detail_url, timeout=0, wait_until="domcontentloaded")
            links = page.query_selector_all("a")
            for link in links:
                href = link.get_attribute("href")
                if href and ".pdf" in href.lower():
                    if href.startswith("/"):
                        href = "https://bidplus.gem.gov.in" + href
                    browser.close()
                    return href
            browser.close()
    except Exception:
        return detail_url
    return None

def download_pdf(pdf_url, bid_number):
    safe_bid = safe_name(bid_number)
    pdf_path = os.path.join(config.PDF_DIR, f"{safe_bid}.pdf")
    if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 500:
        logging.info("PDF exists → %s", pdf_path)
        return pdf_path
    try:
        r = requests.get(pdf_url, timeout=30)
        r.raise_for_status()
        os.makedirs(os.path.dirname(pdf_path) or ".", exist_ok=True)
        with open(pdf_path, "wb") as f:
            f.write(r.content)
        return pdf_path
    except Exception as e:
        logging.exception("Download failed: %s", e)
        return None

def process_tenders():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    queue = config.queue
    tenders = fetch_pending_tenders()
    if not tenders:
        logging.info("No pending tenders.")
        return
    for row in tenders:
        bid = row["bid_number"]
        detail_url = row["detail_url"]
        logging.info("Processing BID=%s", bid)
        pdf_url = extract_pdf_url(detail_url)
        if not pdf_url:
            logging.warning("No PDF URL in tender page for %s", bid)
            continue
        logging.info("PDF URL determined: %s", pdf_url)
        pdf_path = download_pdf(pdf_url, bid)
        if not pdf_path:
            logging.warning("Failed to download PDF for %s", bid)
            continue
        logging.info("PDF saved: %s", pdf_path)
        retry_policy = Retry(max=2)
        try:
            job = queue.enqueue("app.tasks.extract_pdf_job", bid, detail_url, pdf_path, pdf_url, retry=retry_policy)
            logging.info("Enqueued job id=%s for BID=%s", job.id, bid)
        except Exception:
            logging.exception("Failed to enqueue for %s", bid)
            continue
        # insert stub row; worker will update json_path later
        save_doc_record(bid, detail_url, pdf_url, pdf_path, None)
        logging.info("Recorded stub DB row for BID=%s", bid)

if __name__ == "__main__":
    while True:
        try:
            process_tenders()
        except Exception as e:
            logging.exception("Scheduler crashed: %s", e)
        time.sleep(120)
