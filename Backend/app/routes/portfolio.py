from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.models import User, FreelancerProfile, Portfolio
from app.schemas.schemas import PortfolioIn
from app.routes.auth import require_role

router = APIRouter(tags=["Portfolio"])


def get_freelancer_profile(user_id: int, db: Session):
    profile = db.query(FreelancerProfile).filter_by(user_id=user_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Freelancer profile not found")
    return profile


@router.post("/freelancers/me/portfolio", status_code=status.HTTP_201_CREATED)
def add_portfolio_item(
    data: PortfolioIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = get_freelancer_profile(user.id, db)
    item = Portfolio(freelancer_id=profile.id, **data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/freelancers/me/portfolio")
def list_my_portfolio(
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = get_freelancer_profile(user.id, db)
    return db.query(Portfolio).filter_by(freelancer_id=profile.id).all()


@router.delete("/freelancers/me/portfolio/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio_item(
    item_id: int,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = get_freelancer_profile(user.id, db)
    item = db.query(Portfolio).filter_by(id=item_id, freelancer_id=profile.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Portfolio item not found")
    db.delete(item)
    db.commit()
    return None
