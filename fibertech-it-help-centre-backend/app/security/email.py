import os
import smtplib
from email.message import EmailMessage


def send_email(to_email, subject, text_body):
    host = os.environ.get("SMTP_HOST")
    username = os.environ.get("SMTP_USERNAME")
    password = os.environ.get("SMTP_PASSWORD")
    sender = os.environ.get("SMTP_FROM", username or "")

    if not all([host, username, password, sender]):
        raise RuntimeError("SMTP settings incomplete")

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(text_body)

    smtp = None

    try:
        print("[EMAIL] Connecting...")
        smtp = smtplib.SMTP_SSL(host, 465, timeout=20)

        print("[EMAIL] Connection established")
        smtp.ehlo()

        print("[EMAIL] Authenticating...")
        smtp.login(username, password)

        print("[EMAIL] Sending message...")
        result = smtp.send_message(msg)

        print(f"[EMAIL] Message sent successfully: {result}")

    except Exception as e:
        print(f"[EMAIL ERROR] {type(e).__name__}: {e}")
        raise

    finally:
        if smtp:
            try:
                print("[EMAIL] Closing SMTP connection...")
                smtp.close()
                print("[EMAIL] Connection closed")
            except Exception as e:
                print(f"[EMAIL CLOSE ERROR] {type(e).__name__}: {e}")