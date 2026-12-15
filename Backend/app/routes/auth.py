from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.models import User, FreelancerProfile, ClientProfile
from app.schemas.schemas import RegisterIn, LoginIn, TokenOut, UserOut
from app.services.security import hash_password, verify_password, create_token, decode_token

router = APIRouter(tags=["Authentication"])
security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Bearer token required")

    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True),
    ).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def require_role(role: str):
    def role_checker(user: User = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"{role} access required",
            )
        return user
    return role_checker


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    role = data.role.strip().lower()
    if role not in {"freelancer", "client"}:
        raise HTTPException(status_code=400, detail="Role must be freelancer or client")

    email = str(data.email).lower()
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=role,
    )
    db.add(user)
    db.flush()

    if role == "freelancer":
        db.add(FreelancerProfile(user_id=user.id))
    else:
        db.add(ClientProfile(user_id=user.id))

    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user.id, user.role), "user": user}


@router.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_token(user.id, user.role), "user": user}


@router.get("/auth/me", response_model=UserOut)
def read_current_user(user: User = Depends(get_current_user)):
    return user
