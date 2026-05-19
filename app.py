"""
CleanOps WhatsApp Bot — Main Application
=========================================
Handles incoming WhatsApp webhooks from Meta Cloud API.
Routes messages to the appropriate flow handler.
"""

import os
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv

from bot.flows import handle_message
from bot.whatsapp import verify_webhook

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


@app.route("/webhook", methods=["GET"])
def webhook_verify():
    """
    Meta sends a GET request to verify your webhook URL.
    You must echo back the hub.challenge value.
    """
    mode      = request.args.get("hub.mode")
    token     = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if verify_webhook(mode, token, challenge):
        logger.info("Webhook verified successfully.")
        return challenge, 200

    logger.warning("Webhook verification failed.")
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook_receive():
    """
    Twilio sends a form-encoded POST request for every incoming WhatsApp message.
    We parse it and hand it off to the flow handler.
    """
    data = request.form

    try:
        from_number = data.get("From", "")  # e.g., 'whatsapp:+2348012345678'
        
        # Strip the 'whatsapp:' prefix and any leading '+' sign
        phone_number = from_number.replace("whatsapp:", "").strip().lstrip("+")
        
        contact_name = data.get("ProfileName", "Cleaner")
        
        # Determine the message type
        latitude = data.get("Latitude")
        longitude = data.get("Longitude")
        num_media = int(data.get("NumMedia", 0))
        
        msg_type = "text"
        message = {}
        
        if latitude and longitude:
            msg_type = "location"
            message["location"] = {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "address": data.get("Address", "")
            }
        elif num_media > 0:
            media_url = data.get("MediaUrl0", "")
            media_type = data.get("MediaContentType0", "")
            if media_type.startswith("image/"):
                msg_type = "image"
                message["image"] = {
                    "url": media_url,
                    "mime_type": media_type
                }
            else:
                msg_type = "text"
                message["text"] = {
                    "body": data.get("Body", "")
                }
        else:
            msg_type = "text"
            message["text"] = {
                "body": data.get("Body", "")
            }

        logger.info(f"Message from {contact_name} ({phone_number}): type={msg_type}")

        handle_message(
            phone_number=phone_number,
            contact_name=contact_name,
            message=message,
            msg_type=msg_type
        )

    except Exception as e:
        logger.error(f"Failed to parse Twilio webhook payload: {e}")

    # Return valid empty TwiML response to Twilio
    return "<Response></Response>", 200, {"Content-Type": "text/xml"}


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
