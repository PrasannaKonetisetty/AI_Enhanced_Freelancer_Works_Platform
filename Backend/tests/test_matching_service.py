from types import SimpleNamespace
from app.services.matching_service import match_freelancer_to_project

def test_matching_reports_skill_overlap_and_gap():
    profile = SimpleNamespace(
        skills="Python, FastAPI", experience_years=2, availability="Available",
        preferred_categories="", budget_min=None, budget_max=None,
    )
    project = SimpleNamespace(
        required_skills="Python, FastAPI, PostgreSQL", category="Web Development",
        budget_min=100, budget_max=500,
    )
    result = match_freelancer_to_project(profile, project, [])
    assert result["matched_skills"] == ["fastapi", "python"]
    assert result["skill_gaps"] == ["postgresql"]
    assert 0 <= result["score"] <= 100
    assert "Skill gaps" in result["explanation"]
