"""SQLAlchemy database models for Stan Connect."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Creator(Base):
    """Stores emerging creator profiles with approximate city/locality only."""

    __tablename__ = "creators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)

    # Privacy: store only approximate city/locality, never exact addresses or live GPS.
    city: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    locality: Mapped[str | None] = mapped_column(String(100), nullable=True)

    niche: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    platform: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    follower_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bio: Mapped[str] = mapped_column(String(300), nullable=False)
    collaboration_goals: Mapped[str] = mapped_column(String(250), nullable=False)
    availability: Mapped[str] = mapped_column(String(60), nullable=False)
    content_style: Mapped[str] = mapped_column(String(100), nullable=False)
    instagram_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    youtube_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    other_social_links: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    sent_collaboration_requests: Mapped[list["CollaborationRequest"]] = relationship(
        back_populates="sender",
        foreign_keys="CollaborationRequest.sender_id",
    )
    received_collaboration_requests: Mapped[list["CollaborationRequest"]] = relationship(
        back_populates="recipient",
        foreign_keys="CollaborationRequest.recipient_id",
    )
    user_account: Mapped["User | None"] = relationship(
        back_populates="creator",
        uselist=False,
    )


class User(Base):
    """Login account that may be linked to one verified creator profile."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    creator_id: Mapped[int | None] = mapped_column(
        ForeignKey("creators.id", ondelete="SET NULL"),
        unique=True,
        index=True,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    creator: Mapped["Creator | None"] = relationship(back_populates="user_account")
    sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class AuthSession(Base):
    """Server-side session containing only digests of opaque browser tokens."""

    __tablename__ = "auth_sessions"
    __table_args__ = (
        Index("ix_auth_sessions_user_expiry", "user_id", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    csrf_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="sessions")


class CollaborationRequest(Base):
    """A creator's message requesting a collaboration with another creator."""

    __tablename__ = "collaboration_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected')",
            name="ck_collaboration_request_status",
        ),
        CheckConstraint(
            "pair_low_id < pair_high_id",
            name="ck_collaboration_request_pair_order",
        ),
        Index(
            "uq_collaboration_request_pending_pair",
            "pair_low_id",
            "pair_high_id",
            unique=True,
            sqlite_where=text("status = 'pending'"),
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sender_id: Mapped[int] = mapped_column(
        ForeignKey("creators.id"), nullable=False, index=True
    )
    recipient_id: Mapped[int] = mapped_column(
        ForeignKey("creators.id"), nullable=False, index=True
    )
    pair_low_id: Mapped[int] = mapped_column(Integer, nullable=False)
    pair_high_id: Mapped[int] = mapped_column(Integer, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    sender: Mapped["Creator"] = relationship(
        back_populates="sent_collaboration_requests",
        foreign_keys=[sender_id],
    )
    recipient: Mapped["Creator"] = relationship(
        back_populates="received_collaboration_requests",
        foreign_keys=[recipient_id],
    )


class ChatMessage(Base):
    """A private text message exchanged inside an accepted collaboration."""

    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_request_created", "collaboration_request_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    collaboration_request_id: Mapped[int] = mapped_column(
        ForeignKey("collaboration_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender_id: Mapped[int] = mapped_column(
        ForeignKey("creators.id", ondelete="CASCADE"), nullable=False, index=True
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
