"""Publishing: Telegram channel (platform 1) and Gmail (platform 2)."""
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


def split_subject(email_text: str) -> tuple[str, str]:
    """Split 'Subject: ...' from the first line of a generated email."""
    lines = email_text.strip().splitlines()
    if lines and lines[0].lower().startswith("subject:"):
        return lines[0].split(":", 1)[1].strip(), "\n".join(lines[1:]).strip()
    return "A message from our team", email_text.strip()


def send_email(to: str, subject: str, body: str, image: bytes | None = None) -> str:
    sender = secret("GMAIL_ADDRESS")
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if image:
        msg.add_attachment(image, maintype="image", subtype="png", filename="image.png")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(sender, secret("GMAIL_APP_PASSWORD").replace(" ", ""))
        smtp.send_message(msg)
    return f"Email sent to {to}"
