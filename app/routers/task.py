from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, asc, desc
from app.database.database import get_db
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.project import Project
from app.models.user import User
from app.schemas.task import TaskCreate, TaskUpdate, TaskOut
from app.core.auth import get_current_user
from app.utils.emailer import notify_task_assigned_or_status_change

router = APIRouter(prefix="/tasks", tags=["Tasks"])

def _user_can_access_project(db: Session, project_id: int, user_id: int) -> bool:
    return db.query(Project).filter(Project.id == project_id, Project.owner_id == user_id).first() is not None

def _visible_tasks_query(db: Session, user_id: int):
    return (
        db.query(Task)
        .options(joinedload(Task.project), joinedload(Task.assigned_user))
        .join(Project, Task.project_id == Project.id)
        .filter(or_(Project.owner_id == user_id, Task.assigned_to == user_id))
    )

@router.post("/", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _user_can_access_project(db, payload.project_id, current_user.id):
        raise HTTPException(status_code=403, detail="Not allowed to add tasks to this project")

    task = Task(
        title=payload.title,
        description=payload.description,
        due_date=payload.due_date,
        status=TaskStatus(payload.status),
        priority=TaskPriority(payload.priority),
        project_id=payload.project_id,
        assigned_to=payload.assigned_to,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    notify_task_assigned_or_status_change(db, task, assigned_changed=True, status_changed=False)

    return task

@router.get("/", response_model=list[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status: Optional[TaskStatus] = Query(default=None),
    priority: Optional[TaskPriority] = Query(default=None),
    due_date_from: Optional[date] = Query(default=None),
    due_date_to: Optional[date] = Query(default=None),
    project_id: Optional[int] = Query(default=None),
    sort_by: Optional[str] = Query(default="due_date", pattern="^(priority|due_date)$"),
    sort_order: Optional[str] = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    query = _visible_tasks_query(db, current_user.id)

    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if due_date_from:
        query = query.filter(Task.due_date >= due_date_from)
    if due_date_to:
        query = query.filter(Task.due_date <= due_date_to)
    if project_id:
        query = query.filter(Task.project_id == project_id)

    order_col = Task.priority if sort_by == "priority" else Task.due_date
    query = query.order_by(asc(order_col) if sort_order == "asc" else desc(order_col))

    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items

@router.get("/{task_id}", response_model=TaskOut)
def task_detail(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _visible_tasks_query(db, current_user.id).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _visible_tasks_query(db, current_user.id).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    old_assigned = task.assigned_to
    old_status = task.status

    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.due_date is not None:
        task.due_date = payload.due_date
    if payload.status is not None:
        task.status = payload.status
    if payload.priority is not None:
        task.priority = payload.priority
    if payload.assigned_to is not None:
        task.assigned_to = payload.assigned_to

    db.commit()
    db.refresh(task)

    assigned_changed = payload.assigned_to is not None and payload.assigned_to != old_assigned
    status_changed = payload.status is not None and payload.status != old_status
    if assigned_changed or status_changed:
        notify_task_assigned_or_status_change(db, task, assigned_changed, status_changed)

    return task

@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _visible_tasks_query(db, current_user.id).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return None
