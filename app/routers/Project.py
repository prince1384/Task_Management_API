from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database.database import get_db
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut
from app.core.auth import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])

def _get_owned_project_or_404(db: Session, project_id: int, owner_id: int) -> Project:
    project = (
        db.query(Project)
        .options(joinedload(Project.tasks))
        .filter(Project.id == project_id, Project.owner_id == owner_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.post("/", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(title=payload.title, description=payload.description, owner_id=current_user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get("/", response_model=list[ProjectOut])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    q: str | None = Query(default=None, description="search in title"),
):
    query = (
        db.query(Project)
        .options(joinedload(Project.tasks))
        .filter(Project.owner_id == current_user.id)
    )
    if q:
        query = query.filter(Project.title.ilike(f"%{q}%"))
    return query.order_by(Project.id.desc()).all()

@router.get("/{project_id}", response_model=ProjectOut)
def project_detail(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _get_owned_project_or_404(db, project_id, current_user.id)

@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project_or_404(db, project_id, current_user.id)
    if payload.title is not None:
        project.title = payload.title
    if payload.description is not None:
        project.description = payload.description
    db.commit()
    db.refresh(project)
    return project

@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project_or_404(db, project_id, current_user.id)
    db.delete(project)
    db.commit()
    return None
