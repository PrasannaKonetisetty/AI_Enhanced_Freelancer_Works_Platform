from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from app.database.connection import get_db
from app.models.models import User, Project, Application
from app.schemas.schemas import ApplicationIn, ApplicationStatusIn
from app.routes.auth import require_role

router = APIRouter(tags=["Applications"])


@router.post("/projects/{project_id}/applications", status_code=201)
def apply_to_project(
    project_id: int,
    data: ApplicationIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(id=project_id, status="open").first()
    if project is None:
        raise HTTPException(status_code=404, detail="Open project not found")

    application = Application(
        project_id=project_id,
        freelancer_id=user.id,
        proposal=data.proposal,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="You have already applied to this project")
    db.refresh(application)
    return application


@router.get("/applications/me")
def list_my_applications(
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    return (
        db.query(Application)
        .options(joinedload(Application.project))
        .filter_by(freelancer_id=user.id)
        .order_by(Application.created_at.desc())
        .all()
    )


@router.get("/projects/{project_id}/applications")
def list_project_applications(
    project_id: int,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(id=project_id, client_id=user.id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    applications = (
        db.query(Application)
        .filter_by(project_id=project_id)
        .order_by(Application.created_at.desc())
        .all()
    )
    results = []
    for application in applications:
        freelancer = (
            db.query(User)
            .options(joinedload(User.freelancer_profile))
            .filter_by(id=application.freelancer_id)
            .first()
        )
        profile = freelancer.freelancer_profile if freelancer else None
        results.append({
            "application_id": application.id,
            "status": application.status,
            "proposal": application.proposal,
            "created_at": application.created_at,
            "freelancer": {
                "id": freelancer.id,
                "full_name": freelancer.full_name,
                "email": freelancer.email,
                "profile": ({
                    "headline": profile.headline,
                    "skills": profile.skills,
                    "experience_years": profile.experience_years,
                } if profile else None),
            } if freelancer else None,
        })
    return results


@router.patch("/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    data: ApplicationStatusIn,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    if data.status not in {"reviewing", "accepted", "rejected"}:
        raise HTTPException(
            status_code=400,
            detail="Status must be reviewing, accepted, or rejected",
        )

    application = (
        db.query(Application)
        .join(Project)
        .filter(
            Application.id == application_id,
            Project.client_id == user.id,
        )
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    application.status = data.status
    if data.status == "accepted":
        application.project.status = "hired"
    db.commit()
    db.refresh(application)
    return application
