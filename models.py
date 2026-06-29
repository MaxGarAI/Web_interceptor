from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class LeadCreate(BaseModel):
    name: str = Field(..., max_length=255)
    contact: str = Field(..., max_length=50)
    source: str = Field(..., max_length=100)
    comment: Optional[str] = Field(None, max_length=2000)

    @field_validator('contact')
    @classmethod
    def contact_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('contact cannot be empty')
        return v.strip()

    @field_validator('name')
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('name cannot be empty')
        return v.strip()

    @field_validator('source')
    @classmethod
    def source_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('source cannot be empty')
        return v.strip()

    @field_validator('comment')
    @classmethod
    def comment_strip(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip() if v.strip() else None
        return None


class LeadResponse(BaseModel):
    id: int
    created_at: datetime
    name: str
    contact: str
    source: str
    comment: Optional[str] = None

    class Config:
        from_attributes = True