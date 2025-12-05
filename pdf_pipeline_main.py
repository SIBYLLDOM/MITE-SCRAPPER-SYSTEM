#!/usr/bin/env python3
"""
Scheduler entrypoint for Docker: runs the existing scheduler loop that
fetches pending tenders, downloads PDFs and enqueues extraction jobs.
This file is meant to be run inside the scheduler container.
"""
import logging
import signal
import sys
from pdf_pipeline import process_tenders

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("pdf_pipeline_main")


def main():
    logger.info("Starting scheduler (pdf_pipeline_main). Press CTRL+C to stop.")
    try:
        process_tenders()
    except KeyboardInterrupt:
        logger.info("Scheduler interrupted by user, exiting.")
    except Exception as e:
        logger.exception("Scheduler crashed: %s", e)
        # exit with non-zero so Docker can restart based on policy
        sys.exit(1)


if __name__ == "__main__":
    main()
