from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.models import User, ClientProfile
from app.schemas.schemas import ClientProfileIn
from app.routes.auth import require_role

router = APIRouter(tags=["Clients"])


@router.get("/clients/me/profile")
def get_my_profile(
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    profile = db.query(ClientProfile).filter_by(user_id=user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Client profile not found")
    return profile


@router.put("/clients/me/profile")
def update_my_profile(
    data: ClientProfileIn,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    profile = db.query(ClientProfile).filter_by(user_id=user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Client profile not found")

    for field, value in data.model_dump().items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
