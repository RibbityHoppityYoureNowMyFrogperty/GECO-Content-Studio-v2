"""Publishing: Telegram channel (platform 1) and Gmail (platform 2)."""
import base64
import json
import smtplib
from email.message import EmailMessage

import requests

from config import secret

TELEGRAM_CAPTION_LIMIT = 1024   # Telegram's limit for a photo caption
TELEGRAM_TEXT_LIMIT = 4096      # Telegram's limit for a text message


def _telegram(method: str, **kwargs) -> dict:
    url = f"https://api.telegram.org/bot{secret('TELEGRAM_BOT_TOKEN')}/{method}"
    r = requests.post(url, timeout=30, **kwargs)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram error: {data.get('description', r.text)}")
    return data["result"]


def post_to_telegram(text: str, image: bytes | None = None) -> str:
    """Post text (and an optional image) to the channel. Returns a short success message."""
    chat_id = secret("TELEGRAM_CHANNEL_ID")
    if image and len(text) <= TELEGRAM_CAPTION_LIMIT:
        _telegram("sendPhoto", data={"chat_id": chat_id, "caption": text},
                  files={"photo": ("image.png", image)})
    else:
        if image:  # caption too long: send the photo first, then the full text
            _telegram("sendPhoto", data={"chat_id": chat_id}, files={"photo": ("image.png", image)})
        _telegram("sendMessage", data={"chat_id": chat_id, "text": text[:TELEGRAM_TEXT_LIMIT]})
    return f"Posted to Telegram channel {chat_id}"


DISCORD_TEXT_LIMIT = 2000  # Discord's limit per message


def post_to_discord(text: str, image: bytes | None = None) -> str:
    """Post text (and an optional image) to a Discord channel through its webhook link."""
    url = secret("DISCORD_WEBHOOK_URL")
    chunks = [text[i:i + DISCORD_TEXT_LIMIT] for i in range(0, len(text), DISCORD_TEXT_LIMIT)] or [""]
    for i, chunk in enumerate(chunks):
        if image and i == 0:  # first message carries the image
            r = requests.post(url, timeout=30, data={"payload_json": json.dumps({"content": chunk})},
                              files={"files[0]": ("image.png", image, "image/png")})
        else:
            r = requests.post(url, timeout=30, json={"content": chunk})
        if r.status_code >= 300:
            raise RuntimeError(f"Discord error {r.status_code}: {r.text[:300]}")
    return "Posted to the Discord channel"


def split_subject(email_text: str) -> tuple[str, str]:
    """Split 'Subject: ...' from the first line of a generated email."""
    lines = email_text.strip().splitlines()
    if lines and lines[0].lower().startswith("subject:"):
        return lines[0].split(":", 1)[1].strip(), "\n".join(lines[1:]).strip()
    return "A message from our team", email_text.strip()


def _send_via_resend(to: str, subject: str, body: str, image: bytes | None) -> str:
    """Send through Resend's web API (HTTPS). Without your own domain, Resend's free test sender
    can only deliver to the email address you signed up to Resend with."""
    payload = {
        "from": f"{secret('EMAIL_SENDER_NAME') or 'GECO Content Studio'} <onboarding@resend.dev>",
        "to": [to],
        "subject": subject,
        "text": body,
    }
    if image:
        payload["attachments"] = [{"filename": "image.png", "content": base64.b64encode(image).decode()}]
    r = requests.post("https://api.resend.com/emails", json=payload, timeout=30,
                      headers={"Authorization": f"Bearer {secret('RESEND_API_KEY')}"})
    if r.status_code == 403 and "own email" in r.text:
        raise RuntimeError("Resend's free test sender can only send to the email you signed up to Resend with. "
                           "Put that address in 'Send to'.")
    if r.status_code >= 300:
        raise RuntimeError(f"Resend error {r.status_code}: {r.text[:300]}")
    return f"Email sent to {to} (via Resend)"


def _send_via_brevo(to: str, subject: str, body: str, image: bytes | None) -> str:
    """Send through Brevo's web API (HTTPS, port 443). Works on networks that block email ports."""
    payload = {
        "sender": {"name": secret("EMAIL_SENDER_NAME") or "GECO Content Studio",
                   "email": secret("BREVO_SENDER_EMAIL") or secret("GMAIL_ADDRESS")},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": body,
    }
    if image:
        payload["attachment"] = [{"name": "image.png", "content": base64.b64encode(image).decode()}]
    r = requests.post("https://api.brevo.com/v3/smtp/email", json=payload, timeout=30,
                      headers={"api-key": secret("BREVO_API_KEY"), "accept": "application/json"})
    if r.status_code >= 300:
        raise RuntimeError(f"Brevo error {r.status_code}: {r.text[:300]}")
    return f"Email sent to {to} (via Brevo)"


def send_email(to: str, subject: str, body: str, image: bytes | None = None) -> str:
    """Use Resend or Brevo if their key is set; otherwise send through Gmail's mail server."""
    if secret("RESEND_API_KEY"):
        return _send_via_resend(to, subject, body, image)
    if secret("BREVO_API_KEY"):
        return _send_via_brevo(to, subject, body, image)
    sender = secret("GMAIL_ADDRESS")
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if image:
        msg.add_attachment(image, maintype="image", subtype="png", filename="image.png")
    password = secret("GMAIL_APP_PASSWORD").replace(" ", "")

    def via_ssl():  # port 465: encrypted from the start
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)

    def via_starttls():  # port 587: starts plain, then switches to encryption
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(sender, password)
            smtp.send_message(msg)

    errors = []
    for port, attempt in ((465, via_ssl), (587, via_starttls)):
        try:
            attempt()
            return f"Email sent to {to} (port {port})"
        except smtplib.SMTPAuthenticationError:
            raise RuntimeError("Gmail rejected the login. Check GMAIL_ADDRESS and the 16-letter "
                               "GMAIL_APP_PASSWORD (2-Step Verification must be on).")
        except (smtplib.SMTPException, OSError) as e:  # connection closed, timeout, blocked port...
            errors.append(f"port {port}: {e or type(e).__name__}")
    raise RuntimeError("Could not reach Gmail (" + "; ".join(errors) + "). The network or an antivirus "
                       "'email shield' may be blocking email. Try another network, e.g. a phone hotspot.")
