#!/usr/bin/env python3
"""
Merge all JSON files in ./data/OUTPUT into ./data/FULLDATA/data.json
Run this manually (docker compose run --rm merger) or locally.
"""
import os
import json
from glob import glob
from app import queue_config as qc
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("merge_full_data")

OUT_DIR = getattr(qc, "OUTPUT_DIR", os.path.join(os.environ.get("DATA_DIR","/data"), "OUTPUT"))
FULLDATA_DIR = getattr(qc, "FULLDATA_DIR", os.path.join(os.environ.get("DATA_DIR","/data"), "FULLDATA"))
FULLDATA_FILE = os.path.join(FULLDATA_DIR, "data.json")


def build_fulldata(output_folder=OUT_DIR, fulldata_folder=FULLDATA_DIR, fulldata_filename="data.json"):
    os.makedirs(fulldata_folder, exist_ok=True)
    files = sorted(glob(os.path.join(output_folder, "*.json")))
    if not files:
        logger.info("No JSON files found in %s", output_folder)
        return None

    merged = {}
    skipped = []

    for fp in files:
        fname = os.path.basename(fp)
        try:
            with open(fp, "r", encoding="utf-8") as f:
                parsed = json.load(f)
            merged[fname] = parsed
        except Exception as e:
            logger.warning("Skipping unreadable JSON %s : %s", fp, e)
            skipped.append((fname, str(e)))

    out_path = os.path.join(fulldata_folder, fulldata_filename)
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
        msg = f"merged {len(merged)} files"
        if skipped:
            msg += f", skipped {len(skipped)}"
        logger.info("FULLDATA created: %s (%s)", out_path, msg)
        return out_path
    except Exception as e:
        logger.exception("Failed to write FULLDATA: %s", e)
        return None


if __name__ == "__main__":
    build_fulldata()
