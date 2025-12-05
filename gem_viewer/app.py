import os
import json

from flask import Flask, render_template, jsonify, send_file, abort, url_for
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

# 🔧 EDIT THESE for your WAMP setup
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "tender_automation_with_ai",   # <-- CHANGE THIS
    "port": 3306
}

# Base path for your scraped files (fixed)
BASE_FILES_ROOT = r"C:\PROJECTS\MITE-Scrapper"


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def get_doc_by_bid_number(bid_number: str):
    """
    Fetch a single gem_tender_docs record by bid_number.
    Returns a dict or None.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT
                id,
                bid_number,
                detail_url,
                pdf_url,
                pdf_path,
                json_path
            FROM gem_tender_docs
            WHERE bid_number = %s
            LIMIT 1;
            """,
            (bid_number,),
        )
        row = cursor.fetchone()
        return row
    except Error as e:
        print("DB Error in get_doc_by_bid_number:", e)
        return None
    finally:
        try:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
        except:
            pass


@app.route("/")
def home():
    """
    Display ALL rows from gem_tenders ordered by match_relevency DESC,
    joined with gem_tender_docs (if exists).
    """
    tenders = []
    error_msg = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                t.id,
                t.page_no,
                t.bid_number,
                t.detail_url,
                t.items AS tender_items,
                t.quantity,
                t.department,
                t.start_date,
                t.end_date,
                t.relevance_score,
                t.match_relevency,
                t.match_count,
                t.matches_status,
                d.pdf_path,
                d.json_path
            FROM gem_tenders AS t
            LEFT JOIN gem_tender_docs AS d
                ON t.bid_number = d.bid_number
            ORDER BY t.match_relevency DESC;
        """

        cursor.execute(query)
        tenders = cursor.fetchall()

    except Error as e:
        error_msg = f"Database error: {str(e)}"
        print("DB Error:", e)

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

    return render_template("tenders.html", tenders=tenders, error_msg=error_msg)


@app.route("/api/tenders")
def tenders_api():
    """
    JSON API - same query as home(), but returns JSON.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                t.id,
                t.page_no,
                t.bid_number,
                t.detail_url,
                t.items AS tender_items,
                t.quantity,
                t.department,
                t.start_date,
                t.end_date,
                t.relevance_score,
                t.match_relevency,
                t.match_count,
                t.matches_status,
                d.pdf_path,
                d.json_path
            FROM gem_tenders AS t
            LEFT JOIN gem_tender_docs AS d
                ON t.bid_number = d.bid_number
            ORDER BY t.match_relevency DESC;
        """

        cursor.execute(query)
        tenders = cursor.fetchall()

    except Error as e:
        print("DB Error:", e)
        return jsonify({"error": str(e)}), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

    return jsonify(tenders)


# 🔴 IMPORTANT: use <path:bid_number> so it accepts slashes like GEM/2025/B/5978797
@app.route("/view/<path:bid_number>")
def view_tender(bid_number):
    """
    VIEW action:
    - Uses BASE_FILES_ROOT + json_path from gem_tender_docs
    - Example json_path in DB: /data/OUTPUT/GEM_2025_B_6927593.json
    - Renders a nice HTML page with formatted JSON.
    """
    doc = get_doc_by_bid_number(bid_number)
    if not doc or not doc.get("json_path"):
        abort(404, description="JSON document not found for this bid_number")

    json_rel_path = doc["json_path"].lstrip("\\/")  # remove leading / or \
    json_full_path = os.path.join(BASE_FILES_ROOT, json_rel_path)

    print("Resolved JSON path:", json_full_path)  # useful for debugging

    if not os.path.exists(json_full_path):
        abort(404, description=f"JSON file not found on disk: {json_full_path}")

    try:
        with open(json_full_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        abort(500, description=f"Failed to read JSON file: {e}")

    # Pretty-print JSON for display
    pretty_json = json.dumps(data, indent=2, ensure_ascii=False)

    return render_template(
        "tender_view.html",
        bid_number=bid_number,
        json_path=json_full_path,
        data=data,
        pretty_json=pretty_json,
    )


@app.route("/download/<path:bid_number>")
def download_tender(bid_number):
    """
    DOWNLOAD action:
    - Uses pdf_path from gem_tender_docs
    - Sends the PDF file to the browser as a download
    """
    doc = get_doc_by_bid_number(bid_number)
    if not doc or not doc.get("pdf_path"):
        abort(404, description="PDF document not found for this bid_number")

    pdf_path = doc["pdf_path"]

    # If pdf_path is already absolute, use as is.
    # Otherwise, treat it as relative to BASE_FILES_ROOT.
    if os.path.isabs(pdf_path):
        pdf_full_path = pdf_path
    else:
        pdf_full_path = os.path.join(BASE_FILES_ROOT, pdf_path.lstrip("\\/"))

    print("Resolved PDF path:", pdf_full_path)  # debugging

    if not os.path.exists(pdf_full_path):
        abort(404, description=f"PDF file not found on disk: {pdf_full_path}")

    try:
        return send_file(
            pdf_full_path,
            as_attachment=True,
            download_name=os.path.basename(pdf_full_path),
            mimetype="application/pdf"
        )
    except Exception as e:
        abort(500, description=f"Failed to send PDF file: {e}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
