from fastapi import APIRouter
from pydantic import BaseModel
import smtplib
from email.mime.text import MIMEText
from core.config import settings

router = APIRouter(tags=["Email"])


class EmailRequest(BaseModel):
    to: str
    subject: str
    body: str


@router.post("/email/send")
def send_email(data: EmailRequest):
    msg = MIMEText(data.body)
    msg["Subject"] = data.subject
    msg["From"] = settings.EMAIL_USERNAME
    msg["To"] = data.to

    with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.EMAIL_USERNAME, settings.EMAIL_PASSWORD)
        server.send_message(msg)

    return {"message": "Email sent successfully"}