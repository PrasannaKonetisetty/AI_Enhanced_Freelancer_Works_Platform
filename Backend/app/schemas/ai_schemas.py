
from pydantic import BaseModel, Field
from typing import Literal


class GenerateIn(BaseModel):
    kind: Literal[
        "proposal",
        "profile_summary",
        "project_description",
        "client_message",
        "portfolio_description",
    ]
    context: dict = Field(default_factory=dict)


class AgentRequest(BaseModel):
    request: str = "Find projects matching my skills and prepare a proposal."


class AgentReviewIn(BaseModel):
    proposal: str = Field(min_length=10)


class AgentSubmitIn(BaseModel):
    proposal: str = Field(min_length=10)
    approved: bool
    review_token: str = Field(min_length=20)
