# app/tasks.py
import os
import logging
import mysql.connector
from app.queue_config import OUTPUT_DIR, DB_CONFIG
from extractor.url_pdf_extraction import process_single_pdf_file_deep

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def save_doc_record(bid_number, detail_url, pdf_url, pdf_path, json_path):
    conn = mysql.connector.connect(**DB_CONFIG)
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

def extract_pdf_job(bid_number, detail_url, pdf_path, pdf_url):
    logging.info("Job start — bid=%s pdf=%s", bid_number, pdf_path)
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        base = os.path.splitext(os.path.basename(pdf_path))[0]
        json_out = os.path.join(OUTPUT_DIR, f"{base}.json")
        # call extractor; it returns tuple (pdf_path, json_out, ok, msg)
        res = process_single_pdf_file_deep(pdf_path, json_out, use_ocr_if_needed=True)
        # process_single_pdf_file_deep returns (pdf_path, output_path, ok, msg) in earlier code
        if isinstance(res, tuple) and len(res) >= 3:
            ok = res[2]
            if not ok:
                logging.error("Extraction failed for %s : %s", bid_number, res[3] if len(res) > 3 else "")
                return False
        else:
            logging.error("Unexpected extractor result for %s: %s", bid_number, res)
            return False

        logging.info("Extraction OK for %s -> %s", bid_number, json_out)
        save_doc_record(bid_number, detail_url, pdf_url, pdf_path, json_out)
        logging.info("DB updated for bid=%s json=%s", bid_number, json_out)
        return True
    except Exception:
        logging.exception("extract_pdf_job failed for %s", bid_number)
        return False
