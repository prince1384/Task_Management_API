import os
import smtplib
from email.message import EmailMessage
from sqlalchemy.orm import Session
from app.models.task import Task
from app.models.user import User

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", SMTP_USERNAME or "noreply@example.com")

def _send_email(subject: str, to_email: str, body: str):
    if not to_email:
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        if SMTP_USERNAME and SMTP_PASSWORD:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)

def notify_task_assigned_or_status_change(db: Session, task: Task, assigned_changed: bool, status_changed: bool):
    if task.assigned_to:
        user: User | None = db.query(User).filter(User.id == task.assigned_to).first()
        if user:
            subject = f"Task Update: {task.title}"
            parts = []
            if assigned_changed:
                parts.append("You have been assigned to this task.")
            if status_changed:
                parts.append(f"Status changed to: {task.status}.")
            body = (
                f"Hello {user.full_name or user.email},\n\n"
                f"Project Task: {task.title}\n"
                f"Description: {task.description or '-'}\n"
                f"Due: {task.due_date or '-'}\n"
                f"{' '.join(parts)}\n\n"
                "— Task Management System"
            )
            _send_email(subject, user.email, body)
