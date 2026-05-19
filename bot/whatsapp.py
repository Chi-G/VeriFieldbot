"""
CleanOps — WhatsApp Twilio API Client
======================================
All outbound messages go through this module.
Keeps Twilio API details out of the business logic.
"""

import os
import logging
import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

BASE_URL = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}/Messages.json"


def verify_webhook(mode: str, token: str, challenge: str) -> bool:
    """Twilio doesn't use the hub challenge method, but we keep this for compatibility."""
    return True


def send_text(to: str, body: str) -> bool:
    """Send a plain text message via Twilio WhatsApp API."""
    # Twilio expects 'whatsapp:+234...'
    to_formatted = to if to.startswith("whatsapp:") else f"whatsapp:+{to.lstrip('+')}"
    
    payload = {
        "To": to_formatted,
        "From": TWILIO_WHATSAPP_FROM,
        "Body": body
    }
    
    try:
        resp = requests.post(
            BASE_URL,
            auth=HTTPBasicAuth(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN),
            data=payload,
            timeout=10
        )
        resp.raise_for_status()
        return True
    except requests.RequestException as e:
        logger.error(f"Twilio API error sending text: {e}")
        return False


def send_reply_buttons(to: str, body: str, buttons: list[dict]) -> bool:
    """
    Twilio sandbox requires pre-configured templates for native buttons.
    We fall back to a structured text menu which works out-of-the-box.
    The cleaner replies by typing the command (e.g., CLOCKIN, JOB).
    """
    button_lines = []
    for btn in buttons:
        button_lines.append(f"👉 Reply *{btn['id']}* to {btn['title']}")
        
    full_body = f"{body}\n\n" + "\n".join(button_lines)
    return send_text(to, full_body)


def send_list_message(to: str, body: str, button_label: str, sections: list[dict]) -> bool:
    """Fallback for list messages using formatted text."""
    lines = [body, f"*{button_label}*"]
    for sec in sections:
        if sec.get("title"):
            lines.append(f"\n*{sec['title']}*:")
        for row in sec.get("rows", []):
            lines.append(f"👉 Reply *{row['id']}* for {row['title']}")
    return send_text(to, "\n".join(lines))


def request_location(to: str, body: str) -> bool:
    """
    Twilio doesn't support native WhatsApp location request buttons.
    We send a text message asking the user to share their location manually.
    """
    fallback_body = (
        f"{body}\n\n"
        "📍 *How to share your location manually:*\n"
        "1. Tap the paperclip 📎 or plus ➕ icon next to the chat box\n"
        "2. Select *Location*\n"
        "3. Choose *Share live location* or *Send your current location*"
    )
    return send_text(to, fallback_body)
