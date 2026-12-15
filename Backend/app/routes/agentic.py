
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.models import (
    User,
    Project,
    Application,
    FreelancerProfile,
    Portfolio,
)
from app.routes.auth import require_role
from app.schemas.ai_schemas import (
    AgentRequest,
    AgentReviewIn,
    AgentSubmitIn,
)
from app.services.matching_service import match_freelancer_to_project
from app.services.genai_service import generate_content
from app.services.security import (
    create_proposal_review_token,
    verify_proposal_review_token,
)

router = APIRouter(tags=["Agentic AI"])


# 1. Recommend projects to freelancers

@router.post("/agentic/recommendations")
def recommend_projects(
    request: AgentRequest,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = db.query(FreelancerProfile).filter_by(
        user_id=user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Complete your freelancer profile first",
        )

    projects = (
        db.query(Project)
        .filter(Project.status == "open")
        .order_by(Project.created_at.desc())
        .all()
    )

    portfolio = db.query(Portfolio).filter_by(
        freelancer_id=profile.id
    ).all()

    results = []

    for project in projects:
        match = match_freelancer_to_project(
            profile, project, portfolio
        )

        results.append({
            "project": {
                "id": project.id,
                "title": project.title,
                "description": project.description,
                "category": project.category,
                "required_skills": project.required_skills,
                "budget_min": float(project.budget_min)
                if project.budget_min is not None else None,
                "budget_max": float(project.budget_max)
                if project.budget_max is not None else None,
                "duration": project.duration,
            },
            **match,
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return {
        "agent": "FreelancerProjectMatchingAgent",
        "request_understood": request.request,
        "recommendations": results,
    }


# 2. Prepare an AI-generated application proposal

@router.post("/agentic/prepare-application/{project_id}")
def prepare_application(
    project_id: int,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    profile = db.query(FreelancerProfile).filter_by(
        user_id=user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Complete your freelancer profile first",
        )

    project = db.query(Project).filter_by(
        id=project_id,
        status="open",
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Open project not found",
        )

    portfolio = db.query(Portfolio).filter_by(
        freelancer_id=profile.id
    ).all()

    portfolio_context = [
        {
            "title": item.title,
            "description": item.description,
            "technologies": item.technologies,
        }
        for item in portfolio
    ]

    match = match_freelancer_to_project(
        profile, project, portfolio
    )

    context = {
        "freelancer_name": user.full_name,
        "headline": profile.headline,
        "skills": profile.skills,
        "bio": profile.bio,
        "experience_years": profile.experience_years,
        "availability": profile.availability,
        "portfolio": portfolio_context,

        "project_id": project.id,
        "project_title": project.title,
        "project_description": project.description,
        "project_category": project.category,
        "required_skills": project.required_skills,
        "project_budget_min": float(project.budget_min)
        if project.budget_min is not None else None,
        "project_budget_max": float(project.budget_max)
        if project.budget_max is not None else None,
        "project_duration": project.duration,

        "matched_skills": match["matched_skills"],
        "skill_gaps": match["skill_gaps"],
        "match_score": match["score"],
        "match_explanation": match["explanation"],
    }

    draft = generate_content("proposal", context)

    return {
        "project_id": project.id,
        "project_title": project.title,
        "match": match,
        "proposal": draft["content"],
        "generation_provider": draft["provider"],
        "requires_user_review_and_approval": True,
        "submission_status": "not_submitted",
    }


# 3. Create a review token for the freelancer's edited proposal

@router.post("/agentic/review-proposal/{project_id}")
def review_proposal(
    project_id: int,
    data: AgentReviewIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    if not data.proposal.strip():
        raise HTTPException(
            status_code=400,
            detail="Proposal cannot be empty",
        )

    project = db.query(Project).filter_by(
        id=project_id,
        status="open",
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Open project not found",
        )

    existing = db.query(Application).filter_by(
        project_id=project_id,
        freelancer_id=user.id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You have already applied to this project",
        )

    review_token = create_proposal_review_token(
        user_id=user.id,
        project_id=project.id,
        proposal=data.proposal,
    )

    return {
        "message": "Proposal is ready for final approval",
        "project_id": project.id,
        "proposal": data.proposal,
        "review_token": review_token,
        "token_expires_in_seconds": 1800,
        "approved": False,
        "submission_status": "not_submitted",
    }


# 4. Submit only the exact proposal that was reviewed and approved

@router.post(
    "/agentic/submit-application/{project_id}",
    status_code=201,
)
def submit_approved_application(
    project_id: int,
    data: AgentSubmitIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    if not data.approved:
        raise HTTPException(
            status_code=400,
            detail="Explicit user approval is required",
        )

    if not data.proposal.strip():
        raise HTTPException(
            status_code=400,
            detail="Proposal cannot be empty",
        )

    project = db.query(Project).filter_by(
        id=project_id,
        status="open",
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Open project not found",
        )

    valid_token = verify_proposal_review_token(
        token=data.review_token,
        user_id=user.id,
        project_id=project_id,
        proposal=data.proposal,
    )

    if not valid_token:
        raise HTTPException(
            status_code=403,
            detail="Invalid, expired or mismatched proposal review token",
        )

    existing = db.query(Application).filter_by(
        project_id=project_id,
        freelancer_id=user.id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You have already applied to this project",
        )

    application = Application(
        project_id=project_id,
        freelancer_id=user.id,
        proposal=data.proposal,
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return {
        "message": "Application submitted after approval",
        "application_id": application.id,
        "project_id": project.id,
        "status": application.status,
    }


# 5. Recommend freelancers to clients

@router.get("/agentic/projects/{project_id}/freelancers")
def recommend_freelancers(
    project_id: int,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(
        id=project_id,
        client_id=user.id,
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    freelancers = (
        db.query(User)
        .options(joinedload(User.freelancer_profile))
        .filter(
            User.role == "freelancer",
            User.is_active.is_(True),
        )
        .all()
    )

    results = []

    for freelancer in freelancers:
        profile = freelancer.freelancer_profile

        if not profile:
            continue

        portfolio = db.query(Portfolio).filter_by(
            freelancer_id=profile.id
        ).all()

        match = match_freelancer_to_project(
            profile, project, portfolio
        )

        results.append({
            "freelancer": {
                "id": freelancer.id,
                "full_name": freelancer.full_name,
                "headline": profile.headline,
                "skills": profile.skills,
                "experience_years": profile.experience_years,
                "availability": profile.availability,
            },
            **match,
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return {
        "project_id": project.id,
        "recommendations": results,
    }
