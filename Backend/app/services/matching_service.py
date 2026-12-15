import re

def tokens(value):
    return {x.strip().lower() for x in re.split(r"[,;|\n]", value or "") if x.strip()}

def match_freelancer_to_project(profile, project, portfolio_items=None):
    freelancer_skills = tokens(profile.skills)
    required = tokens(project.required_skills)
    matched = sorted(freelancer_skills & required)
    missing = sorted(required - freelancer_skills)
    skill_score = (len(matched) / len(required) * 55) if required else 27.5
    experience_score = min(max(int(profile.experience_years or 0), 0) / 5, 1) * 15
    availability_score = 10 if (profile.availability or "").lower() in {"available", "part-time"} else 0
    portfolio_text = " ".join(
        f"{p.title} {p.description} {p.technologies}" for p in (portfolio_items or [])
    ).lower()
    portfolio_score = 5 if any(skill in portfolio_text for skill in required) else 0

    preferred_categories = tokens(getattr(profile, "preferred_categories", ""))
    project_category = (project.category or "").strip().lower()
    category_match = bool(project_category and project_category in preferred_categories)
    category_score = 10 if category_match else (0 if preferred_categories else 5)

    freelancer_min = getattr(profile, "budget_min", None)
    freelancer_max = getattr(profile, "budget_max", None)
    project_min = getattr(project, "budget_min", None)
    project_max = getattr(project, "budget_max", None)
    budget_match = True
    if freelancer_min is not None and project_max is not None and float(project_max) < float(freelancer_min):
        budget_match = False
    if freelancer_max is not None and project_min is not None and float(project_min) > float(freelancer_max):
        budget_match = False
    budget_score = 5 if budget_match else 0

    score = round(min(skill_score + experience_score + availability_score +
                      portfolio_score + category_score + budget_score, 100), 1)
    reasons = []
    if matched: reasons.append("Matching skills: " + ", ".join(matched))
    if missing: reasons.append("Skill gaps: " + ", ".join(missing))
    if profile.experience_years: reasons.append(f"{profile.experience_years} year(s) of experience")
    reasons.append(f"Availability: {profile.availability or 'Not specified'}")
    if category_match: reasons.append(f"Preferred category match: {project_category}")
    elif preferred_categories: reasons.append("Project category is not in saved preferences")
    reasons.append("Budget preference match" if budget_match else "Project budget is outside saved preferences")
    if portfolio_score: reasons.append("Relevant portfolio evidence found")
    return {
        "score": score, "matched_skills": matched, "skill_gaps": missing,
        "category_match": category_match, "budget_match": budget_match,
        "explanation": "; ".join(reasons),
    }
