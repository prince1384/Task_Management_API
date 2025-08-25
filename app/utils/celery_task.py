from datetime import date
from sqlalchemy.orm import Session
from collections import defaultdict
from app.utils.celery import celery
from app.database import SessionLocal
from app.models.task import Task, TaskStatus
from app.models.project import Project
from app.models.user import User
from app.utils.emailer import _send_email

@celery.task(name="app.utils.celery_tasks.send_email_task")
def send_email_task(subject: str, to_email: str, body: str):
    _send_email(subject, to_email, body)

@celery.task(name="app.utils.celery_tasks.send_daily_overdue_summary")
def send_daily_overdue_summary():
    db: Session = SessionLocal()
    try:
        
        today = date.today()
        rows = (
            db.query(Task)
            .join(Project, Task.project_id == Project.id)
            .join(User, Project.owner_id == User.id)
            .filter(Task.due_date.isnot(None))
            .filter(Task.due_date < today)
            .filter(Task.status != TaskStatus.completed)
            .all()
        )
        by_owner = defaultdict(list)
        for t in rows:
            by_owner[t.project.owner_id].append(t)

        for owner_id, tasks in by_owner.items():
            owner = db.query(User).filter(User.id == owner_id).first()
            if not owner or not owner.email:
                continue
            body_lines = ["Your overdue tasks:\n"]
            for t in tasks:
                body_lines.append(f"- {t.title} (Project {t.project.title}) due {t.due_date} [{t.status}]")
            body_lines.append("\n— Task Management System")
            _send_email("Daily Overdue Task Summary", owner.email, "\n".join(body_lines))
    finally:
        db.close()
