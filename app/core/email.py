# app/core/email.py
import smtplib
from email.mime.text import MIMEText

from app.core.config import settings


def send_email(to_email: str, subject: str, body: str) -> None:
    """
    Простая отправка письма через SMTP (Gmail).
    Вызывается в background task, поэтому лучше не кидать исключения наверх.
    """
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to_email

    try:
        # подключаемся к smtp.gmail.com:587
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        server.ehlo()
        if settings.SMTP_TLS:
            server.starttls()
            server.ehlo()

        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

        server.send_message(msg)
        server.quit()
    except Exception as e:
        # тут можешь заменить на свой логгер
        print(f"[EMAIL ERROR] failed to send email to {to_email}: {e}")
