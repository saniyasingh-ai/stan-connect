
"""Collaboration request API endpoints for authenticated creator accounts."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import CollaborationRequest, Creator
from app.routes.auth import get_current_creator, require_csrf
from app.schemas import CollaborationRequestCreate, CollaborationRequestResponse


router = APIRouter(
    prefix="/api/creators",
    tags=["collaboration-requests"],
)

RequestStatus = Literal["pending", "accepted", "rejected"]


def _request_query():
    return select(CollaborationRequest).options(
        selectinload(CollaborationRequest.sender),
        selectinload(CollaborationRequest.recipient),
    )


def _request_payload(request: CollaborationRequest) -> dict:
    return {
        "id": request.id,
        "sender": request.sender,
        "recipient": request.recipient,
        "message": request.message,
        "status": request.status,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
        "responded_at": request.responded_at,
    }


def _creator_or_404(db: Session, creator_id: int) -> Creator:
    creator = db.get(Creator, creator_id)
    if creator is None:
        raise HTTPException(status_code=404, detail="Creator not found.")
    return creator


def _pending_pair_query(pair_low_id: int, pair_high_id: int):
    return select(CollaborationRequest.id).where(
        CollaborationRequest.pair_low_id == pair_low_id,
        CollaborationRequest.pair_high_id == pair_high_id,
        CollaborationRequest.status == "pending",
    )


# --------------------------------------------------
# CREATE COLLABORATION REQUEST
# --------------------------------------------------

def _create_collaboration_request(
    sender_id: int,
    request_data: CollaborationRequestCreate,
    db: Session,
):
    """Create a collaboration request using an explicit database session."""

    sender = _creator_or_404(db, sender_id)
    recipient = _creator_or_404(db, request_data.recipient_id)

    if sender.id == recipient.id:
        raise HTTPException(
            status_code=400,
            detail="A creator cannot send a collaboration request to themselves.",
        )

    pair_low_id, pair_high_id = sorted((sender.id, recipient.id))

    if db.scalar(_pending_pair_query(pair_low_id, pair_high_id)) is not None:
        raise HTTPException(
            status_code=409,
            detail="A pending collaboration request already exists between these creators.",
        )

    request = CollaborationRequest(
        sender=sender,
        recipient=recipient,
        pair_low_id=pair_low_id,
        pair_high_id=pair_high_id,
        message=request_data.message,
    )

    db.add(request)

    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()

        if db.scalar(_pending_pair_query(pair_low_id, pair_high_id)) is not None:
            raise HTTPException(
                status_code=409,
                detail="A pending collaboration request already exists between these creators.",
            ) from error

        raise

    db.refresh(request)
    return _request_payload(request)


@router.post(
    "/{sender_id}/collaboration-requests",
    response_model=CollaborationRequestResponse,
    status_code=201,
)
def create_collaboration_request(
    sender_id: int,
    request_data: CollaborationRequestCreate,
    sender: Creator = Depends(get_current_creator),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    """Send a request as the creator linked to the authenticated account."""

    if sender_id != sender.id:
        raise HTTPException(
            status_code=403,
            detail="The sender path must match your linked creator profile.",
        )

    return _create_collaboration_request(sender_id, request_data, db)


# --------------------------------------------------
# LIST COLLABORATION REQUESTS
# --------------------------------------------------

def _list_creator_requests(
    creator_id: int,
    direction: Literal["sent", "received"],
    status: RequestStatus | None,
    offset: int,
    limit: int,
    db: Session,
):
    _creator_or_404(db, creator_id)

    creator_field = (
        CollaborationRequest.sender_id
        if direction == "sent"
        else CollaborationRequest.recipient_id
    )

    statement = _request_query().where(creator_field == creator_id)

    if status is not None:
        statement = statement.where(CollaborationRequest.status == status)

    requests = db.scalars(
        statement.order_by(
            CollaborationRequest.created_at.desc(),
            CollaborationRequest.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    ).all()

    return [_request_payload(request) for request in requests]


@router.get(
    "/{creator_id}/collaboration-requests/received",
    response_model=list[CollaborationRequestResponse],
)
def list_received_requests(
    creator_id: int,
    status: RequestStatus | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_creator: Creator = Depends(get_current_creator),
    db: Session = Depends(get_db),
):
    """List requests received by the authenticated creator."""

    if creator_id != current_creator.id:
        raise HTTPException(
            status_code=403,
            detail="You can only list your own requests.",
        )

    return _list_creator_requests(
        current_creator.id, "received", status, offset, limit, db
    )


@router.get(
    "/{creator_id}/collaboration-requests/sent",
    response_model=list[CollaborationRequestResponse],
)
def list_sent_requests(
    creator_id: int,
    status: RequestStatus | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_creator: Creator = Depends(get_current_creator),
    db: Session = Depends(get_db),
):
    """List requests sent by the authenticated creator."""

    if creator_id != current_creator.id:
        raise HTTPException(
            status_code=403,
            detail="You can only list your own requests.",
        )

    return _list_creator_requests(
        current_creator.id, "sent", status, offset, limit, db
    )


# --------------------------------------------------
# ACCEPT / REJECT COLLABORATION REQUESTS
# --------------------------------------------------

def _decide_request(
    creator_id: int,
    request_id: int,
    decision: Literal["accepted", "rejected"],
    current_creator: Creator,
    db: Session,
):
    if creator_id != current_creator.id:
        raise HTTPException(
            status_code=403,
            detail="You can only respond as your own creator profile.",
        )

    request = db.scalar(
        _request_query().where(CollaborationRequest.id == request_id)
    )

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Collaboration request not found.",
        )

    if request.recipient_id != current_creator.id:
        raise HTTPException(
            status_code=403,
            detail="Only the intended recipient can respond to this request.",
        )

    if request.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending collaboration requests can be processed.",
        )

    request.status = decision
    request.responded_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(request)

    return _request_payload(request)


@router.post(
    "/{creator_id}/collaboration-requests/{request_id}/accept",
    response_model=CollaborationRequestResponse,
)
def accept_collaboration_request(
    creator_id: int,
    request_id: int,
    current_creator: Creator = Depends(get_current_creator),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    """Accept a pending request as the authenticated recipient."""

    return _decide_request(
        creator_id, request_id, "accepted", current_creator, db
    )


@router.post(
    "/{creator_id}/collaboration-requests/{request_id}/reject",
    response_model=CollaborationRequestResponse,
)
def reject_collaboration_request(
    creator_id: int,
    request_id: int,
    current_creator: Creator = Depends(get_current_creator),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    """Reject a pending request as the authenticated recipient."""

    return _decide_request(
        creator_id, request_id, "rejected", current_creator, db
    )
