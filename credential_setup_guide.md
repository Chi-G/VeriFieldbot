# CleanOps Bot — Credential Setup Guide

This guide documents how to obtain and configure all the credentials required for the WhatsApp bot's operation.

---

## 1. Twilio API Credentials

To send messages and verify incoming webhooks, the bot needs to connect to the Twilio API.

### TWILIO_ACCOUNT_SID & TWILIO_AUTH_TOKEN
1. Log in to the [Twilio Console](https://console.twilio.com/).
2. On your main **Dashboard** home page, scroll down to the **Account Info** section.
3. Copy the **Account SID** and paste it as `TWILIO_ACCOUNT_SID` in your `.env`.
4. Click the **Show** icon next to the **Auth Token**, copy the revealed string, and paste it as `TWILIO_AUTH_TOKEN` in your `.env`.

### TWILIO_WHATSAPP_FROM
This is the phone number sending the WhatsApp messages.
1. During testing, navigate to **Messaging** ➔ **Try it out** ➔ **Send a WhatsApp message** in the Twilio Console.
2. Locate the sandbox WhatsApp number (usually `whatsapp:+14155238886`).
3. Save this value as `TWILIO_WHATSAPP_FROM` in your `.env`.
4. *For production:* Once you approve your own company number through Twilio, replace this sandbox number with your live WhatsApp business number.

---

## 2. Google Sheets Database Setup

The bot writes to and reads from a Google Sheet acting as a database.

### GOOGLE_SHEET_ID
1. Create or open your Google Sheet in your web browser.
2. Examine the URL in your browser address bar:
   `https://docs.google.com/spreadsheets/d/11ak9ezGcOkADuidV3VvG42C4t6jsYWHM9tcFgwVV9CA/edit`
3. Copy the long character string between `/d/` and `/edit` (in this case, `11ak9ezGcOkADuidV3VvG42C4t6jsYWHM9tcFgwVV9CA`).
4. Paste it as `GOOGLE_SHEET_ID` in your `.env`.

### credentials.json (Google Service Account)
To authorize the Python script to write to the spreadsheet without prompting for a Google account login:
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Search for **Google Sheets API** in the top search bar and click **Enable**.
4. Search for **Google Drive API** in the top search bar and click **Enable**.
5. In the left navigation menu, go to **APIs & Services** ➔ **Credentials**.
6. Click **+ Create Credentials** at the top and select **Service Account**.
7. Provide a name (e.g. `cleanops-bot`), click **Create and Continue**, then click **Done**.
8. In the **Service Accounts** list, click the newly created service account email.
9. Go to the **Keys** tab at the top, click **Add Key** ➔ **Create new key**, select **JSON**, and click **Create**.
10. Move the downloaded JSON file into your project folder and name it exactly `credentials.json`.
11. Open `credentials.json`, copy the value of `"client_email"`, go to your Google Sheet, and click **Share** at the top-right. Share the sheet with that email address with **Editor** permissions.
