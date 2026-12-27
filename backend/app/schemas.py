
from pydantic import BaseModel, EmailStr, Field, HttpUrl, ConfigDict
from typing import Optional, Literal
from datetime import datetime


# USER SCHEMAS

class UserRegister(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(
        min_length=8,
        max_length=128
    )


# PROJECT SCHEMAS

class ProjectCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100
    )

    description: Optional[str] = None

    source_type: Literal["github", "zip"]

    repository_url: Optional[HttpUrl] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    source_type: str
    repository_url: Optional[str]
    owner_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# PROJECT VERSION SCHEMAS

class ProjectVersionResponse(BaseModel):
    id: int
    project_id: int
    version_number: int
    upload_id: str
    source_type: str
    storage_path: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# DOCUMENTATION REVIEW SCHEMAS

class DocumentationReviewResponse(BaseModel):
    id: int
    project_version_id: int
    created_by_id: Optional[int]
    title: str
    analysis_summary: Optional[str]
    analysis_details: Optional[dict] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# DOCUMENTATION SUGGESTION SCHEMAS

class DocumentationSuggestionResponse(BaseModel):
    id: int
    review_id: int

    # Program source file supporting this suggestion.
    source_file: Optional[str] = None

    # Documentation file that needs to be updated.
    documentation_file: str

    existing_content: Optional[str]
    proposed_content: str
    related_code_component: Optional[str]
    reason: str
    code_evidence: Optional[str]
    consequence_if_not_updated: Optional[str]
    status: str
    validation_status: str
    validation_details: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentationSuggestionEdit(BaseModel):
    proposed_content: str = Field(
        min_length=1
    )
