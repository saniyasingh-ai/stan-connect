
"""Creator discovery API endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Creator
from app.routes.auth import get_current_creator, require_csrf
from app.schemas import (
    CreatorMatchResponse,
    CreatorResponse,
    CreatorUpdate,
)
from app.services.matching import score_creators


router = APIRouter(prefix="/api/creators", tags=["creators"])


@router.get("", response_model=list[CreatorResponse])
def list_creators(
    city: str | None = Query(
        default=None,
        description="Filter by approximate city",
    ),
    niche: str | None = Query(
        default=None,
        description="Filter by content niche",
    ),
    platform: str | None = Query(
        default=None,
        description="Filter by social platform",
    ),
    min_followers: int | None = Query(
        default=None,
        ge=0,
        description="Minimum followers",
    ),
    max_followers: int | None = Query(
        default=None,
        ge=0,
        description="Maximum followers",
    ),
    db: Session = Depends(get_db),
):
    """List creator profiles with optional filters."""

    if (
        min_followers is not None
        and max_followers is not None
        and min_followers > max_followers
    ):
        raise HTTPException(
            status_code=400,
            detail="min_followers cannot be greater than max_followers.",
        )

    query = select(Creator)

    if city and city.strip():
        query = query.where(Creator.city.ilike(f"%{city.strip()}%"))

    if niche and niche.strip():
        query = query.where(Creator.niche.ilike(f"%{niche.strip()}%"))

    if platform and platform.strip():
        query = query.where(
            Creator.platform.ilike(f"%{platform.strip()}%")
        )

    if min_followers is not None:
        query = query.where(Creator.follower_count >= min_followers)

    if max_followers is not None:
        query = query.where(Creator.follower_count <= max_followers)

    return db.scalars(query.order_by(Creator.id.asc())).all()


@router.get("/{creator_id}", response_model=CreatorResponse)
def get_creator(
    creator_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve a single creator profile by ID."""

    creator = db.get(Creator, creator_id)

    if creator is None:
        raise HTTPException(
            status_code=404,
            detail="Creator not found.",
        )

    return creator


def list_creator_matches(
    creator_id: int,
    match_type: Literal["all", "similar", "complementary"],
    min_score: float | None,
    limit: int,
    db: Session,
):
    """Find and rank compatible creators for a creator profile."""

    creator = db.get(Creator, creator_id)

    if creator is None:
        raise HTTPException(
            status_code=404,
            detail="Creator not found.",
        )

    candidates = db.scalars(
        select(Creator)
        .where(Creator.id != creator_id)
        .order_by(Creator.id.asc())
    ).all()

    matches = []

    for candidate in candidates:
        result = score_creators(creator, candidate)

        if result is None:
            continue

        if match_type != "all" and result["match_type"] != match_type:
            continue

        if min_score is not None and result["score"] < min_score:
            continue

        matches.append({
            "creator": candidate,
            **result,
        })

    matches.sort(
        key=lambda item: (
            -item["score"],
            item["creator"].id,
        )
    )

    return matches[:limit]


@router.get(
    "/{creator_id}/matches",
    response_model=list[CreatorMatchResponse],
)
def get_creator_matches(
    creator_id: int,
    match_type: Literal["all", "similar", "complementary"] = Query(
        default="all",
    ),
    min_score: float | None = Query(
        default=None,
        ge=0,
        le=100,
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    """Return ranked creator matches with optional filters."""

    return list_creator_matches(
        creator_id,
        match_type,
        min_score,
        limit,
        db,
    )


@router.patch(
    "/{creator_id}",
    response_model=CreatorResponse,
)
def update_creator(
    creator_id: int,
    updates: CreatorUpdate,
    current_creator: Creator = Depends(get_current_creator),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    """Update only the authenticated creator's profile."""

    if current_creator.id != creator_id:
        raise HTTPException(
            status_code=403,
            detail="You can only edit your own creator profile.",
        )

    return _update_creator_profile(
        creator_id,
        updates,
        db,
    )


def _update_creator_profile(
    creator_id: int,
    updates: CreatorUpdate,
    db: Session,
) -> Creator:
    """Update a creator profile using database logic only."""

    creator = db.get(Creator, creator_id)

    if creator is None:
        raise HTTPException(
            status_code=404,
            detail="Creator not found.",
        )

    changes = updates.model_dump(
        exclude_unset=True,
        mode="json",
    )

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="At least one profile field must be provided.",
        )

    if "username" in changes:
        existing_creator_id = db.scalar(
            select(Creator.id).where(
                Creator.username == changes["username"],
                Creator.id != creator_id,
            )
        )

        if existing_creator_id is not None:
            raise HTTPException(
                status_code=409,
                detail="That username is already in use.",
            )

    for field, value in changes.items():
        setattr(creator, field, value)

    try:
        db.commit()

    except IntegrityError as error:
        db.rollback()

        if "username" in changes:
            raise HTTPException(
                status_code=409,
                detail="That username is already in use.",
            ) from error

        raise

    db.refresh(creator)

    return creator
