from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    #response returned after successful login
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class FreelancerProfileIn(BaseModel):
    headline: str = ""
    bio: str = ""
    skills: str = ""
    experience_years: int = Field(default=0, ge=0, le=80)
    availability: str = "Available"
    hourly_rate: Optional[float] = Field(default=None, ge=0)
    preferred_categories: str = ""
    budget_min: Optional[float] = Field(default=None, ge=0)
    budget_max: Optional[float] = Field(default=None, ge=0)

class ClientProfileIn(BaseModel):
    company_name: str = ""
    about: str = ""

class PortfolioIn(BaseModel):
    title: str
    description: str = ""
    project_url: str = ""
    technologies: str = ""

class ProjectIn(BaseModel):
    title: str
    description: str
    category: str = "General"
    required_skills: str = ""
    budget_min: Optional[float] = Field(default=None, ge=0)
    budget_max: Optional[float] = Field(default=None, ge=0)
    duration: str = ""

class ApplicationIn(BaseModel):
    proposal: str = Field(min_length=10)

class ApplicationStatusIn(BaseModel):
    status: str
