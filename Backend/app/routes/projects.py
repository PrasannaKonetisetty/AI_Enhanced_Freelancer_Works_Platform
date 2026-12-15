from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.models import User, Project
from app.schemas.schemas import ProjectIn
from app.routes.auth import get_current_user, require_role

router = APIRouter(tags=["Projects"])


@router.post("/projects", status_code=201)
def create_project(
    data: ProjectIn,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    if data.budget_min is not None and data.budget_max is not None and data.budget_min > data.budget_max:
        raise HTTPException(status_code=400, detail="Minimum budget cannot exceed maximum budget")

    project = Project(client_id=user.id, **data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects")
def list_projects(
    q: Optional[str] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = "open",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Project)
    if status_filter:
        query = query.filter(Project.status == status_filter)
    if category:
        query = query.filter(Project.category.ilike(f"%{category}%"))
    if q:
        search = f"%{q}%"
        query = query.filter(
            Project.title.ilike(search)
            | Project.description.ilike(search)
            | Project.required_skills.ilike(search)
        )
    return query.order_by(Project.created_at.desc()).all()


@router.get("/projects/{project_id}")
def get_project(
    project_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(id=project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/clients/me/projects")
def list_my_projects(
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    return (
        db.query(Project)
        .filter_by(client_id=user.id)
        .order_by(Project.created_at.desc())
        .all()
    )


@router.patch("/projects/{project_id}/close")
def close_project(
    project_id: int,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(id=project_id, client_id=user.id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    project.status = "closed"
    db.commit()
    db.refresh(project)
    return project
