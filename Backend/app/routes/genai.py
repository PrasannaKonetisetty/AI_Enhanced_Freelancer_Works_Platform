from fastapi import APIRouter, Depends, HTTPException
from app.models.models import User
from app.routes.auth import get_current_user
from app.schemas.ai_schemas import GenerateIn
from app.services.genai_service import generate_content

router = APIRouter(tags=["Generative AI"])

@router.post("/genai/generate")
def generate(data: GenerateIn, user: User = Depends(get_current_user)):
    freelancer_only = {"proposal", "profile_summary", "portfolio_description"}
    client_only = {"project_description", "client_message"}
    if data.kind in freelancer_only and user.role != "freelancer":
        raise HTTPException(status_code=403, detail="Freelancer account required")
    if data.kind in client_only and user.role != "client":
        raise HTTPException(status_code=403, detail="Client account required")
    context = dict(data.context)
    if data.kind in freelancer_only:
        profile = user.freelancer_profile
        if not profile:
            raise HTTPException(status_code=404, detail="Complete your freelancer profile first")
        # Saved profile facts override supplied values to prevent fabricated credentials.
        context.update({
            "headline": profile.headline, "bio": profile.bio, "skills": profile.skills,
            "experience_years": profile.experience_years,
        })
    try:
        return {"kind": data.kind, **generate_content(data.kind, context)}
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=str(exc))
