from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database.connection import get_db
from app.models.models import User, Project, Application, FreelancerProfile, Portfolio
from app.routes.auth import require_role
from app.schemas.ai_schemas import AgentRequest, AgentSubmitIn
from app.services.matching_service import match_freelancer_to_project
from app.services.genai_service import generate_content

router = APIRouter(tags=["Agentic AI"])

@router.post("/agentic/recommendations")
def recommend_projects(
    request: AgentRequest,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    # Agent workflow step 1: understand request. Step 2: retrieve actual profile.
    profile = db.query(FreelancerProfile).filter_by(user_id=user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Complete your freelancer profile first")
    # Step 3: retrieve open projects. Step 4-5: compare, rank and explain.
    projects = db.query(Project).filter(Project.status == "open").order_by(Project.created_at.desc()).all()
    portfolio = db.query(Portfolio).filter_by(freelancer_id=profile.id).all()
    results = []
    for project in projects:
        match = match_freelancer_to_project(profile, project, portfolio)
        results.append({
            "project": {
                "id": project.id, "title": project.title, "description": project.description,
                "category": project.category, "required_skills": project.required_skills,
                "budget_min": project.budget_min, "budget_max": project.budget_max,
                "duration": project.duration,
            }, **match
        })
    results.sort(key=lambda item: item["score"], reverse=True)
    return {
        "agent": "FreelancerProjectMatchingAgent",
        "request_understood": request.request,
        "workflow": ["request understood", "freelancer profile retrieved", "open projects retrieved",
                     "skills and experience compared", "recommendations ranked and explained"],
        "recommendations": results,
    }

@router.post("/agentic/prepare-application/{project_id}")
def prepare_application(
    project_id: int,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    # Tool calls: get profile -> get project -> compare -> draft proposal.
    profile = db.query(FreelancerProfile).filter_by(user_id=user.id).first()
    project = db.query(Project).filter_by(id=project_id, status="open").first()
    if not profile or not project:
        raise HTTPException(status_code=404, detail="Profile or open project not found")
    portfolio = db.query(Portfolio).filter_by(freelancer_id=profile.id).all()
    match = match_freelancer_to_project(profile, project, portfolio)
    draft = generate_content("proposal", {
        "project_title": project.title, "project_description": project.description,
        "required_skills": project.required_skills, "skills": profile.skills,
        "bio": profile.bio, "experience_years": profile.experience_years,
        "matched_skills": match["matched_skills"], "skill_gaps": match["skill_gaps"],
    })
    return {
        "project_id": project.id, "project_title": project.title, "match": match,
        "proposal": draft["content"], "generation_provider": draft["provider"],
        "requires_user_review_and_approval": True,
    }

@router.post("/agentic/submit-application/{project_id}", status_code=201)
def submit_approved_application(
    project_id: int,
    data: AgentSubmitIn,
    user: User = Depends(require_role("freelancer")),
    db: Session = Depends(get_db),
):
    if not data.approved:
        raise HTTPException(status_code=400, detail="Explicit user approval is required")
    project = db.query(Project).filter_by(id=project_id, status="open").first()
    if not project:
        raise HTTPException(status_code=404, detail="Open project not found")
    existing = db.query(Application).filter_by(project_id=project_id, freelancer_id=user.id).first()
    if existing:
        raise HTTPException(status_code=409, detail="You have already applied to this project")
    application = Application(project_id=project_id, freelancer_id=user.id, proposal=data.proposal)
    db.add(application)
    db.commit()
    db.refresh(application)
    return {"message": "Application submitted after your approval", "application_id": application.id,
            "status": application.status}

@router.get("/agentic/projects/{project_id}/freelancers")
def recommend_freelancers(
    project_id: int,
    user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter_by(id=project_id, client_id=user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    # Retrieve only freelancer-role users and their real profile/portfolio details.
    freelancers = (db.query(User).options(joinedload(User.freelancer_profile))
                   .filter(User.role == "freelancer", User.is_active.is_(True)).all())
    results = []
    for freelancer in freelancers:
        profile = freelancer.freelancer_profile
        if not profile: continue
        portfolio = db.query(Portfolio).filter_by(freelancer_id=profile.id).all()
        match = match_freelancer_to_project(profile, project, portfolio)
        results.append({
            "freelancer": {"id": freelancer.id, "full_name": freelancer.full_name,
                           "headline": profile.headline, "skills": profile.skills,
                           "experience_years": profile.experience_years,
                           "availability": profile.availability},
            **match,
        })
    results.sort(key=lambda item: item["score"], reverse=True)
    return {"project_id": project.id, "recommendations": results}
