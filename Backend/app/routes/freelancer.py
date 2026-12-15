from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database.connection import get_db
from app.models.models import User, FreelancerProfile
from app.schemas.schemas import FreelancerProfileIn
from app.routes.auth import get_current_user, require_role

router = APIRouter(tags=["Freelancers"])


@router.get("/freelancers")
def list_freelancers(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    users = (
        db.query(User)
        .options(joinedload(User.freelancer_profile))
        .filter(User.role == "freelancer", User.is_active.is_(True))
        .all()
    )
    return [
        {
            "id": item.id,
            "full_name": item.full_name,
            "email": item.email,
            "profile": (
                {
                    "headline": item.freelancer_profile.headline,
                    "bio": item.freelancer_profile.bio,
                    "skills": item.freelancer_profile.skills,
                    "experience_years": item.freelancer_profile.experience_years,
                    "availability": item.freelancer_profile.availability,
                }
                if item.freelancer_profile else None
            ),
        }
        for item in users
    ]


@router.get("/freelancers/me/profile")
def get_my_profile(
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = db.query(FreelancerProfile).filter_by(user_id=user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Freelancer profile not found")
    return profile


@router.put("/freelancers/me/profile")
def update_my_profile(
    data: FreelancerProfileIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = db.query(FreelancerProfile).filter_by(user_id=user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Freelancer profile not found")
    if data.budget_min is not None and data.budget_max is not None and data.budget_min > data.budget_max:
        raise HTTPException(status_code=400, detail="Preferred minimum budget cannot exceed maximum budget")

    for field, value in data.model_dump().items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
