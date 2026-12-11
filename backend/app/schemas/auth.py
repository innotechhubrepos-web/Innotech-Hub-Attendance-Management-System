from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from uuid import UUID


class LoginRequest(BaseModel):
    """Login request schema."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")


class TokenResponse(BaseModel):
    """JWT token response schema."""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in_minutes: int = Field(..., description="Token expiration time in minutes")
    user: "UserRead" = Field(..., description="User profile")


class UserRead(BaseModel):
    """User profile schema."""
    id: UUID = Field(..., description="User ID")
    full_name: str = Field(..., description="User full name")
    email: EmailStr = Field(..., description="User email")
    role: str = Field(..., description="User role (admin/member)")
    
    class Config:
        from_attributes = True


# Update forward reference
TokenResponse.model_rebuild()
