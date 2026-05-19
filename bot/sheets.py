"""
CleanOps — Google Sheets Database
====================================
All reads and writes to Google Sheets go through here.

Sheet structure expected:
  Tab "Staff"    → columns: phone | name | role | site | active
  Tab "ClockIns" → columns: timestamp | phone | name | site | lat | lng | address
  Tab "Jobs"     → columns: job_id | phone | site | service_type | status | assigned_at
  Tab "Feedback" → columns: timestamp | job_id | client_phone | score | comment

Setup:
  1. Create a Google Service Account at console.cloud.google.com
  2. Share your Google Sheet with the service account email
  3. Download the credentials JSON and save as credentials.json
  4. Set GOOGLE_SHEET_ID in your .env file
"""

import os
import json
import logging
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

logger = logging.getLogger(__name__)

SHEET_ID     = os.getenv("GOOGLE_SHEET_ID")
CREDS_FILE   = os.getenv("GOOGLE_CREDS_FILE", "credentials.json")
SCOPES       = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly"
]

_client: gspread.Client | None = None
_sheet:  gspread.Spreadsheet | None = None


def _get_sheet() -> gspread.Spreadsheet:
    """Lazy-initialise the Sheets client and return the spreadsheet."""
    global _client, _sheet
    if _sheet is None:
        creds_json = os.getenv("GOOGLE_CREDENTIALS")
        if creds_json:
            try:
                creds_info = json.loads(creds_json)
                creds = Credentials.from_service_account_info(creds_info, scopes=SCOPES)
            except Exception as e:
                logger.error(f"Failed to parse GOOGLE_CREDENTIALS env var: {e}")
                raise e
        else:
            creds = Credentials.from_service_account_file(CREDS_FILE, scopes=SCOPES)
            
        _client = gspread.authorize(creds)
        _sheet  = _client.open_by_key(SHEET_ID)
        logger.info("Connected to Google Sheet.")
    return _sheet


def get_staff_by_phone(phone: str) -> dict | None:
    """
    Look up a staff member by their WhatsApp number.
    Returns a dict with keys: phone, name, role, site, active.
    Returns None if the number is not registered.
    """
    try:
        ws      = _get_sheet().worksheet("Staff")
        records = ws.get_all_records()
        # Normalise phone numbers for comparison
        for row in records:
            stored = str(row.get("phone", "")).strip().lstrip("+")
            incoming = phone.strip().lstrip("+")
            if stored == incoming and str(row.get("active", "")).lower() == "yes":
                return row
        return None
    except Exception as e:
        logger.error(f"get_staff_by_phone error: {e}")
        return None


def log_clock_in(phone: str, name: str, site: str,
                 lat: float, lng: float, address: str) -> bool:
    """Append a clock-in record to the ClockIns tab."""
    try:
        ws  = _get_sheet().worksheet("ClockIns")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append_row([now, phone, name, site, lat, lng, address])
        logger.info(f"Clock-in logged: {name} at {site} ({lat}, {lng})")
        return True
    except Exception as e:
        logger.error(f"log_clock_in error: {e}")
        return False


def log_clock_out(phone: str, name: str, site: str) -> bool:
    """Append a clock-out record to the ClockIns tab (negative lat flags it)."""
    try:
        ws  = _get_sheet().worksheet("ClockIns")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append_row([now, phone, name, site, "CLOCK-OUT", "", ""])
        logger.info(f"Clock-out logged: {name} at {site}")
        return True
    except Exception as e:
        logger.error(f"log_clock_out error: {e}")
        return False


def get_active_job(phone: str) -> dict | None:
    """Return the most recent active job assigned to this staff member."""
    try:
        ws      = _get_sheet().worksheet("Jobs")
        records = ws.get_all_records()
        # Return the last matching active job
        matches = [r for r in records
                   if str(r.get("phone", "")).strip() == phone.strip()
                   and str(r.get("status", "")).lower() == "assigned"]
        return matches[-1] if matches else None
    except Exception as e:
        logger.error(f"get_active_job error: {e}")
        return None


def update_job_status(job_id: str, status: str) -> bool:
    """Update the status column for a job row."""
    try:
        ws      = _get_sheet().worksheet("Jobs")
        records = ws.get_all_records()
        for i, row in enumerate(records, start=2):   # row 1 is the header
            if str(row.get("job_id", "")) == str(job_id):
                # Find the 'status' column index
                header = ws.row_values(1)
                col    = header.index("status") + 1
                ws.update_cell(i, col, status)
                logger.info(f"Job {job_id} status → {status}")
                return True
        return False
    except Exception as e:
        logger.error(f"update_job_status error: {e}")
        return False


def log_feedback(job_id: str, client_phone: str, score: int, comment: str = "") -> bool:
    """Append a client satisfaction response to the Feedback tab."""
    try:
        ws  = _get_sheet().worksheet("Feedback")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append_row([now, job_id, client_phone, score, comment])
        logger.info(f"Feedback logged: job={job_id} score={score}")
        return True
    except Exception as e:
        logger.error(f"log_feedback error: {e}")
        return False
