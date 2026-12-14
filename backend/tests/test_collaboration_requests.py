
"""Focused tests for collaboration request operations and validation."""

import unittest
from datetime import datetime

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import CollaborationRequest, Creator
from app.routes.collaboration_requests import (
    _create_collaboration_request,
    _decide_request,
    _list_creator_requests,
)
from app.schemas import CollaborationRequestCreate, CollaborationRequestResponse


def make_creator(username):
    return Creator(
        name=username.replace("_", " ").title(),
        username=username,
        city="Delhi",
        locality="Hauz Khas",
        niche="Photography",
        platform="Instagram",
        follower_count=1000,
        bio="Fictional test creator.",
        collaboration_goals="community_building",
        availability="weekend_mornings",
        content_style="aesthetic",
    )


class CollaborationRequestTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

        self.sender = make_creator("sender_demo")
        self.recipient = make_creator("recipient_demo")
        self.other = make_creator("other_demo")

        self.session.add_all([self.sender, self.recipient, self.other])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def send(self, sender=None, recipient=None, message="Let's collaborate!"):
        sender = sender or self.sender
        recipient = recipient or self.recipient

        request_data = CollaborationRequestCreate(
            recipient_id=recipient.id,
            message=message,
        )

        return _create_collaboration_request(
            sender.id,
            request_data,
            self.session,
        )

    def decide(self, creator, request_id, decision):
        return _decide_request(
            creator.id,
            request_id,
            decision,
            creator,
            self.session,
        )

    def list_requests(
        self,
        creator,
        direction,
        status=None,
        offset=0,
        limit=20,
    ):
        return _list_creator_requests(
            creator.id,
            direction,
            status,
            offset,
            limit,
            self.session,
        )

    def test_create_returns_pending_request_and_creator_summaries(self):
        result = self.send(message="  Let's collaborate!  ")
        parsed = CollaborationRequestResponse.model_validate(result)

        self.assertEqual(parsed.status, "pending")
        self.assertEqual(parsed.message, "Let's collaborate!")
        self.assertEqual(parsed.sender.id, self.sender.id)
        self.assertEqual(parsed.recipient.id, self.recipient.id)
        self.assertIsInstance(parsed.created_at, datetime)
        self.assertIsNone(parsed.responded_at)

    def test_self_request_and_invalid_creator_ids_are_rejected(self):
        with self.assertRaises(HTTPException) as self_request:
            self.send(recipient=self.sender)

        self.assertEqual(self_request.exception.status_code, 400)

        request_data = CollaborationRequestCreate(
            recipient_id=self.recipient.id,
            message="A valid message",
        )

        with self.assertRaises(HTTPException) as invalid_sender:
            _create_collaboration_request(999, request_data, self.session)

        self.assertEqual(invalid_sender.exception.status_code, 404)

        invalid_recipient_data = CollaborationRequestCreate(
            recipient_id=999,
            message="A valid message",
        )

        with self.assertRaises(HTTPException) as invalid_recipient:
            _create_collaboration_request(
                self.sender.id,
                invalid_recipient_data,
                self.session,
            )

        self.assertEqual(invalid_recipient.exception.status_code, 404)

        with self.assertRaises(ValidationError):
            CollaborationRequestCreate(
                recipient_id=0,
                message="A valid message",
            )

    def test_empty_and_overlong_messages_are_rejected(self):
        for message in ("", "   ", "x" * 1001):
            with self.subTest(message_length=len(message)):
                with self.assertRaises(ValidationError):
                    CollaborationRequestCreate(
                        recipient_id=self.recipient.id,
                        message=message,
                    )

    def test_pending_duplicate_is_blocked_in_either_direction(self):
        self.send()

        with self.assertRaises(HTTPException) as duplicate:
            self.send(sender=self.recipient, recipient=self.sender)

        self.assertEqual(duplicate.exception.status_code, 409)

    def test_database_index_blocks_reverse_pending_pair(self):
        self.send()

        pair_low_id, pair_high_id = sorted(
            (self.sender.id, self.recipient.id)
        )

        reverse_request = CollaborationRequest(
            sender=self.recipient,
            recipient=self.sender,
            pair_low_id=pair_low_id,
            pair_high_id=pair_high_id,
            message="Reverse direction",
        )

        self.session.add(reverse_request)

        with self.assertRaises(IntegrityError):
            self.session.commit()

        self.session.rollback()

    def test_only_recipient_can_accept_and_repeat_decision_is_rejected(self):
        request = self.send()

        with self.assertRaises(HTTPException) as forbidden:
            self.decide(self.sender, request["id"], "accepted")

        self.assertEqual(forbidden.exception.status_code, 403)

        accepted = self.decide(
            self.recipient,
            request["id"],
            "accepted",
        )

        self.assertEqual(accepted["status"], "accepted")
        self.assertIsNotNone(accepted["responded_at"])

        with self.assertRaises(HTTPException) as repeated:
            self.decide(
                self.recipient,
                request["id"],
                "accepted",
            )

        self.assertEqual(repeated.exception.status_code, 409)

    def test_only_recipient_can_reject_and_repeated_rejection_is_rejected(self):
        request = self.send(recipient=self.other)

        with self.assertRaises(HTTPException) as forbidden:
            self.decide(self.sender, request["id"], "rejected")

        self.assertEqual(forbidden.exception.status_code, 403)

        rejected = self.decide(
            self.other,
            request["id"],
            "rejected",
        )

        self.assertEqual(rejected["status"], "rejected")
        self.assertIsNotNone(rejected["responded_at"])

        with self.assertRaises(HTTPException) as repeated:
            self.decide(
                self.other,
                request["id"],
                "rejected",
            )

        self.assertEqual(repeated.exception.status_code, 409)

    def test_sent_and_received_lists_support_status_filters(self):
        received_pending = self.send()

        self.send(sender=self.other, recipient=self.recipient)

        sent_pending = self.send(recipient=self.other)

        self.decide(
            self.recipient,
            received_pending["id"],
            "accepted",
        )

        received = self.list_requests(
            self.recipient,
            "received",
        )

        received_by_status = self.list_requests(
            self.recipient,
            "received",
            "accepted",
        )

        sent = self.list_requests(
            self.sender,
            "sent",
        )

        sent_pending_only = self.list_requests(
            self.sender,
            "sent",
            "pending",
        )

        self.assertEqual(len(received), 2)

        self.assertEqual(
            [item["status"] for item in received_by_status],
            ["accepted"],
        )

        self.assertEqual(len(sent), 2)

        self.assertEqual(
            [item["id"] for item in sent_pending_only],
            [sent_pending["id"]],
        )

    def test_terminal_request_allows_new_request_between_same_pair(self):
        accepted_request = self.send()

        self.decide(
            self.recipient,
            accepted_request["id"],
            "accepted",
        )

        reverse_after_accept = self.send(
            sender=self.recipient,
            recipient=self.sender,
        )

        self.assertEqual(reverse_after_accept["status"], "pending")

        rejected_request = self.send(
            sender=self.other,
            recipient=self.recipient,
        )

        self.decide(
            self.recipient,
            rejected_request["id"],
            "rejected",
        )

        new_after_reject = self.send(
            sender=self.recipient,
            recipient=self.other,
        )

        self.assertEqual(new_after_reject["status"], "pending")

    def test_unknown_creator_and_request_ids_return_not_found(self):
        with self.assertRaises(HTTPException) as missing_creator:
            _list_creator_requests(
                999,
                "received",
                None,
                0,
                20,
                self.session,
            )

        self.assertEqual(missing_creator.exception.status_code, 404)

        with self.assertRaises(HTTPException) as missing_request:
            _decide_request(
                self.recipient.id,
                999,
                "accepted",
                self.recipient,
                self.session,
            )

        self.assertEqual(missing_request.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
