
"""Pydantic response schemas for the Stan Connect API."""

from datetime import datetime
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class CreatorResponse(BaseModel):
    """Public creator profile returned by the API."""

    id: int
    name: str
    username: str
    city: str
    locality: str | None = None
    niche: str
    platform: str
    follower_count: int
    bio: str
    collaboration_goals: str
    availability: str
    content_style: str
    instagram_url: str | None = None
    youtube_url: str | None = None
    other_social_links: list[str] | None = None

    model_config = ConfigDict(from_attributes=True)


class CreatorCreate(BaseModel):
    """Fields required to create a new creator profile."""

    name: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=1, max_length=50)
    city: str = Field(min_length=1, max_length=80)
    locality: str | None = Field(default=None, max_length=100)
    niche: str = Field(min_length=1, max_length=60)
    platform: str = Field(min_length=1, max_length=40)
    follower_count: int = Field(default=0, ge=0)
    bio: str = Field(default="", max_length=300)
    collaboration_goals: str = Field(default="", max_length=250)
    availability: str = Field(default="", max_length=60)
    content_style: str = Field(default="", max_length=100)
    instagram_url: HttpUrl | None = None
    youtube_url: HttpUrl | None = None
    other_social_links: list[HttpUrl] | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator(
        "name", "username", "city", "niche", "platform", mode="before"
    )
    @classmethod
    def normalize_required_text(cls, value):
        if not isinstance(value, str):
            raise ValueError("This field must be text.")

        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @field_validator(
        "bio",
        "collaboration_goals",
        "availability",
        "content_style",
        mode="before",
    )
    @classmethod
    def normalize_descriptions(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("locality", mode="before")
    @classmethod
    def normalize_locality(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator("instagram_url", "youtube_url", mode="before")
    @classmethod
    def normalize_empty_url(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class CreatorUpdate(BaseModel):
    """Fields that can be changed on an existing creator profile."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    username: str | None = Field(default=None, min_length=1, max_length=50)
    bio: str | None = Field(default=None, max_length=300)
    niche: str | None = Field(default=None, min_length=1, max_length=60)
    city: str | None = Field(default=None, min_length=1, max_length=80)
    locality: str | None = Field(default=None, max_length=100)
    platform: str | None = Field(default=None, min_length=1, max_length=40)
    follower_count: int | None = Field(default=None, ge=0)
    collaboration_goals: str | None = Field(default=None, max_length=250)
    availability: str | None = Field(default=None, max_length=60)
    content_style: str | None = Field(default=None, max_length=100)
    instagram_url: HttpUrl | None = None
    youtube_url: HttpUrl | None = None
    other_social_links: list[HttpUrl] | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator(
        "name",
        "username",
        "niche",
        "city",
        "platform",
        mode="before",
    )
    @classmethod
    def normalize_required_text(cls, value):
        if value is None:
            raise ValueError("This field cannot be null.")

        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise ValueError("This field cannot be empty.")

        return value

    @field_validator(
        "bio",
        "collaboration_goals",
        "availability",
        "content_style",
        mode="before",
    )
    @classmethod
    def normalize_required_description(cls, value):
        if value is None:
            raise ValueError("This field cannot be null.")

        return value.strip() if isinstance(value, str) else value

    @field_validator("locality", mode="before")
    @classmethod
    def normalize_locality(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None

        return value

    @field_validator("instagram_url", "youtube_url", mode="before")
    @classmethod
    def normalize_empty_url(cls, value):
        if isinstance(value, str) and not value.strip():
            return None

        return value


_EMAIL_PATTERN = re.compile(
    r"^[^@\s]{1,64}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$"
)


class UserRegister(BaseModel):
    """New account details; registration does not claim a creator profile."""

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_and_validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()

        if not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Enter a valid email address.")

        return normalized


class UserLogin(BaseModel):
    """Credentials used to create an authenticated server-side session."""

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_and_validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()

        if not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Enter a valid email address.")

        return normalized


class UserResponse(BaseModel):
    """Safe user information; never includes passwords or session tokens."""

    id: int
    email: str
    creator_id: int | None = None
    created_at: datetime
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class MatchFactorScore(BaseModel):
    """One factor's normalized and weighted contribution to a match."""

    score: float
    weight: int
    weighted_score: float
    reason: str


class CreatorMatchResponse(BaseModel):
    """A creator recommendation with its compatibility explanation."""

    creator: CreatorResponse
    score: float
    match_type: Literal["similar", "complementary"]
    breakdown: dict[str, MatchFactorScore]
    reasons: list[str]


RequestStatus = Literal["pending", "accepted", "rejected"]


class CollaborationRequestCreate(BaseModel):
    """Fields required to send a collaboration request."""

    recipient_id: int = Field(gt=0)
    message: str = Field(min_length=1, max_length=1000)

    @field_validator("message", mode="before")
    @classmethod
    def trim_message(cls, value):
        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise ValueError("Message cannot be empty.")

        return value


class CreatorSummary(BaseModel):
    """Small creator profile included with collaboration requests."""

    id: int
    name: str
    username: str
    city: str
    locality: str | None = None
    niche: str
    platform: str

    model_config = ConfigDict(from_attributes=True)


class CollaborationRequestResponse(BaseModel):
    """A collaboration request and its current status."""

    id: int
    sender: CreatorSummary
    recipient: CreatorSummary
    message: str
    status: RequestStatus
    created_at: datetime
    updated_at: datetime
    responded_at: datetime | None = None


class ChatMessageCreate(BaseModel):
    """A plain-text message sent in an accepted collaboration chat."""

    body: str = Field(min_length=1, max_length=2000)

    @field_validator("body", mode="before")
    @classmethod
    def trim_body(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Message cannot be empty.")
        return value


class ChatMessageResponse(BaseModel):
    """A chat message without private account or session information."""

    id: int
    collaboration_request_id: int
    sender_id: int
    body: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
