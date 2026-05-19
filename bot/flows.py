"""
CleanOps — Message Flow Handler
=================================
The brain of the bot. Every incoming WhatsApp message lands here.
We check the sender's current state and decide what to do next.

Flow diagram:
  idle
    → "HI" / "START"        → greet + show menu
    → "CLOCKIN"             → request location → awaiting_location
    → "CLOCKOUT"            → confirm clock-out → idle
    → "JOB"                 → send checklist → awaiting_job_complete
    → "HELP"                → show help menu

  awaiting_location
    → location message      → log clock-in → idle

  awaiting_job_complete
    → "DONE"                → mark job complete → ask for photo → idle
    → photo                 → acknowledge photo
"""

import logging

from bot import session, sheets, checklists
from bot.whatsapp import (
    send_text,
    send_reply_buttons,
    request_location,
)

logger = logging.getLogger(__name__)

# ── Greeting text ─────────────────────────────────────────────────────────────

WELCOME_NEW = (
    "Hello! This number is not registered in the Fieldr system.\n\n"
    "Please contact your supervisor to get added. Thank you!"
)

HELP_TEXT = (
    "*Fieldr Commands*\n\n"
    "CLOCKIN — Start your shift and share your location\n"
    "CLOCKOUT — End your shift\n"
    "JOB — Get your job checklist\n"
    "HELP — Show this menu\n\n"
    "Reply with any of these words at any time."
)


# ── Main entry point ──────────────────────────────────────────────────────────

def handle_message(phone_number: str, contact_name: str,
                   message: dict, msg_type: str) -> None:
    """Route an incoming message based on the user's current session state."""

    # 1. Check if this number is a registered staff member
    staff = sheets.get_staff_by_phone(phone_number)
    if staff is None:
        send_text(phone_number, WELCOME_NEW)
        return

    name  = staff.get("name", contact_name)
    site  = staff.get("site", "your site")
    state = session.get_state(phone_number)

    # 2. Extract the message content based on type
    text     = ""
    location = None

    if msg_type == "text":
        text = message.get("text", {}).get("body", "").strip().upper()

    elif msg_type == "location":
        location = message.get("location", {})

    elif msg_type == "image":
        _handle_photo(phone_number, name, state)
        return

    elif msg_type == "interactive":
        # Button replies come in as interactive messages
        interactive = message.get("interactive", {})
        if interactive.get("type") == "button_reply":
            text = interactive["button_reply"]["id"].upper()

    # 3. Route based on current state + content
    if state == "awaiting_location":
        if location:
            _complete_clock_in(phone_number, name, site, location)
        else:
            send_text(phone_number,
                      "Please share your location using the button below.")
            request_location(phone_number,
                             f"Hi {name}, tap the button to share your location.")
        return

    if state == "awaiting_job_complete":
        if text == "DONE":
            _complete_job(phone_number, name)
        elif text in ("CLOCKIN", "CLOCKOUT", "HELP"):
            pass  # fall through to the keyword handlers below
        else:
            send_text(phone_number,
                      "Reply *DONE* once you have finished all checklist tasks "
                      "and submitted your photos.")
            return

    # 4. Keyword commands — available from any state
    if text in ("HI", "HELLO", "START", "MENU"):
        _send_menu(phone_number, name)

    elif text == "CLOCKIN":
        _start_clock_in(phone_number, name, site)

    elif text == "CLOCKOUT":
        _handle_clock_out(phone_number, name, site)

    elif text == "JOB":
        _send_job_checklist(phone_number, name)

    elif text == "HELP":
        send_text(phone_number, HELP_TEXT)

    else:
        # Unknown input — gently redirect
        send_text(phone_number,
                  f"Hi {name}! I didn't understand that.\n\n{HELP_TEXT}")


# ── Flow handlers ─────────────────────────────────────────────────────────────

def _send_menu(phone: str, name: str) -> None:
    """Send the main menu with quick-reply buttons."""
    send_reply_buttons(
        to=phone,
        body=(
            "Welcome to Fieldr!\n\n"
            "What would you like to do?"
        ),
        buttons=[
            {"id": "CLOCKIN",  "title": "Clock In"},
            {"id": "CLOCKOUT", "title": "Clock Out"},
            {"id": "JOB",      "title": "My Job Checklist"},
        ]
    )


def _start_clock_in(phone: str, name: str, site: str) -> None:
    """Ask the cleaner to share their location to confirm arrival."""
    session.set_state(phone, "awaiting_location")
    request_location(
        to=phone,
        body=(
            f"Hi {name}! Ready to start your shift at *{site}*.\n\n"
            "Please share your location so we can confirm your arrival."
        )
    )


def _complete_clock_in(phone: str, name: str, site: str, location: dict) -> None:
    """Receive the location and write the clock-in record."""
    lat     = location.get("latitude",  0.0)
    lng     = location.get("longitude", 0.0)
    address = location.get("address",   "")

    success = sheets.log_clock_in(phone, name, site, lat, lng, address)

    if success:
        session.clear_session(phone)
        send_reply_buttons(
            to=phone,
            body=(
                f"Clocked in! Have a great shift, {name}.\n\n"
                f"Site: {site}\n"
                f"Location recorded."
            ),
            buttons=[
                {"id": "JOB",      "title": "Get Job Checklist"},
                {"id": "CLOCKOUT", "title": "Clock Out"},
            ]
        )
    else:
        send_text(phone,
                  "Sorry, there was a problem recording your clock-in. "
                  "Please try again or contact your supervisor.")


def _handle_clock_out(phone: str, name: str, site: str) -> None:
    """Log a clock-out and reset the session."""
    success = sheets.log_clock_out(phone, name, site)
    session.clear_session(phone)

    if success:
        send_text(phone,
                  f"Clocked out successfully. Well done today, {name}!\n\n"
                  "Your supervisor has been notified. See you next shift.")
    else:
        send_text(phone,
                  "Sorry, there was a problem recording your clock-out. "
                  "Please contact your supervisor.")


def _send_job_checklist(phone: str, name: str) -> None:
    """Fetch the cleaner's active job and send the appropriate checklist."""
    job = sheets.get_active_job(phone)

    if job is None:
        send_text(phone,
                  f"Hi {name}, you don't have any active jobs assigned right now.\n\n"
                  "Please check with your supervisor.")
        return

    service_type = str(job.get("service_type", "")).lower().replace(" ", "_")
    job_id       = job.get("job_id", "")
    site         = job.get("site", "your site")

    checklist_msg = checklists.format_checklist_message(service_type)

    if not checklist_msg:
        send_text(phone,
                  f"Job found at {site}, but no checklist is set up for "
                  f"'{service_type}'. Please contact your supervisor.")
        return

    # Store the job_id in session so we can update its status when done
    session.set_state(phone, "awaiting_job_complete",
                      data={"job_id": job_id, "service_type": service_type})

    send_text(phone, f"*Your Job — {site}*\n\n{checklist_msg}")


def _complete_job(phone: str, name: str) -> None:
    """Mark the job complete in Sheets and prompt for photos."""
    data   = session.get_data(phone)
    job_id = data.get("job_id", "")

    if job_id:
        sheets.update_job_status(job_id, "completed")

    session.clear_session(phone)

    send_text(phone,
              f"Great work, {name}!\n\n"
              "Please send *before and after photos* of the job now.\n\n"
              "Your supervisor will review them. Thank you!")


def _handle_photo(phone: str, name: str, state: str) -> None:
    """
    Validation: Rejects photos sent outside of an active job.
    """
    if state == "awaiting_job_complete":
        # In the future, this is where the Google Cloud Vision API 
        # call will be integrated to analyze the image content.
        send_text(phone, f"Thank you, {name}. Photo received and logged for your current job.")
    else:
        # Reject the photo and guide the user
        send_text(
            phone, 
            "I cannot accept photos right now. Please type *JOB* to start an assigned "
            "task before sending proof-of-work photos."
        )
