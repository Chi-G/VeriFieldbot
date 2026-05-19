"""
CleanOps — Client Satisfaction Scheduler
==========================================
Runs as a separate process (or cron job).
Every 15 minutes it checks for jobs completed ~24 hours ago
and sends a WhatsApp satisfaction ping to the client.

Run it with:   python scheduler.py

For production on Railway, add this as a separate service
or use a cron job trigger (Railway supports cron services).
"""

import os
import time
import logging
from datetime import datetime, timedelta

import gspread
from google.oauth2.service_account import Credentials

from bot.whatsapp import send_reply_buttons, send_text
from bot.sheets import log_feedback

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

SHEET_ID   = os.getenv("GOOGLE_SHEET_ID")
CREDS_FILE = os.getenv("GOOGLE_CREDS_FILE", "credentials.json")
SCOPES     = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly"
]
CHECK_INTERVAL_SECONDS = 900   # run every 15 minutes
PING_AFTER_HOURS       = 24    # send ping 24 hours after job completion


def get_jobs_ready_for_feedback(sheet: gspread.Spreadsheet) -> list[dict]:
    """
    Return jobs that:
    - have status = 'completed'
    - were completed ~24 hours ago
    - have not been pinged yet (feedback_sent != 'yes')
    - have a client_phone set
    """
    try:
        ws      = sheet.worksheet("Jobs")
        records = ws.get_all_records()
        ready   = []
        cutoff  = datetime.now() - timedelta(hours=PING_AFTER_HOURS)

        for row in records:
            if str(row.get("status", "")).lower() != "completed":
                continue
            if str(row.get("feedback_sent", "")).lower() == "yes":
                continue
            if not row.get("client_phone"):
                continue

            completed_at_str = str(row.get("completed_at", ""))
            if not completed_at_str:
                continue

            try:
                completed_at = datetime.strptime(completed_at_str, "%Y-%m-%d %H:%M:%S")
                if completed_at <= cutoff:
                    ready.append(row)
            except ValueError:
                continue

        return ready

    except Exception as e:
        logger.error(f"Error fetching jobs: {e}")
        return []


def mark_feedback_sent(sheet: gspread.Spreadsheet, job_id: str) -> None:
    """Mark a job as having had its feedback ping sent."""
    try:
        ws      = sheet.worksheet("Jobs")
        records = ws.get_all_records()
        header  = ws.row_values(1)
        col     = header.index("feedback_sent") + 1

        for i, row in enumerate(records, start=2):
            if str(row.get("job_id", "")) == str(job_id):
                ws.update_cell(i, col, "yes")
                return

    except Exception as e:
        logger.error(f"mark_feedback_sent error: {e}")


def send_satisfaction_ping(job: dict) -> None:
    """Send a WhatsApp satisfaction rating request to the client."""
    client_phone = str(job.get("client_phone", "")).strip()
    job_id       = str(job.get("job_id", ""))
    service      = str(job.get("service_type", "cleaning service")).replace("_", " ").title()
    site         = str(job.get("site", "your property"))

    body = (
        f"Hello! This is YLCS (Yaz Laundry & Cleaning Services).\n\n"
        f"We recently completed a *{service}* at {site}.\n\n"
        f"How satisfied are you with our service today? "
        f"Please tap a rating below:"
    )

    send_reply_buttons(
        to=client_phone,
        body=body,
        buttons=[
            {"id": f"fb_5_{job_id}", "title": "Excellent"},
            {"id": f"fb_3_{job_id}", "title": "Good"},
            {"id": f"fb_1_{job_id}", "title": "Needs Improvement"},
        ]
    )
    logger.info(f"Satisfaction ping sent for job {job_id} to {client_phone}")


def run_scheduler() -> None:
    """Main loop — checks for jobs to ping every CHECK_INTERVAL_SECONDS."""
    logger.info("CleanOps satisfaction scheduler started.")

    creds_json = os.getenv("GOOGLE_CREDENTIALS")
    if creds_json:
        import json
        creds_info = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_info, scopes=SCOPES)
    else:
        creds = Credentials.from_service_account_file(CREDS_FILE, scopes=SCOPES)
        
    client = gspread.authorize(creds)
    sheet  = client.open_by_key(SHEET_ID)

    while True:
        logger.info("Checking for jobs ready for feedback ping...")
        jobs = get_jobs_ready_for_feedback(sheet)
        logger.info(f"Found {len(jobs)} job(s) to ping.")

        for job in jobs:
            try:
                send_satisfaction_ping(job)
                mark_feedback_sent(sheet, job.get("job_id", ""))
                time.sleep(1)   # small delay between messages
            except Exception as e:
                logger.error(f"Error processing job {job.get('job_id')}: {e}")

        logger.info(f"Next check in {CHECK_INTERVAL_SECONDS // 60} minutes.")
        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    run_scheduler()
