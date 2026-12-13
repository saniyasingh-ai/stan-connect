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
    accept_collaboration_request,
    create_collaboration_request,
    list_received_requests,
    list_sent_requests,
    reject_collaboration_request,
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
        return create_collaboration_request(sender.id, request_data, self.session)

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
            create_collaboration_request(999, request_data, self.session)
        self.assertEqual(invalid_sender.exception.status_code, 404)

        invalid_recipient_data = CollaborationRequestCreate(
            recipient_id=999,
            message="A valid message",
        )
        with self.assertRaises(HTTPException) as invalid_recipient:
            create_collaboration_request(
                self.sender.id,
                invalid_recipient_data,
                self.session,
            )
        self.assertEqual(invalid_recipient.exception.status_code, 404)

        with self.assertRaises(ValidationError):
            CollaborationRequestCreate(recipient_id=0, message="A valid message")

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
        pair_low_id, pair_high_id = sorted((self.sender.id, self.recipient.id))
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
            accept_collaboration_request(
                self.sender.id, request["id"], self.session
            )
        self.assertEqual(forbidden.exception.status_code, 403)

        accepted = accept_collaboration_request(
            self.recipient.id, request["id"], self.session
        )
        self.assertEqual(accepted["status"], "accepted")
        self.assertIsNotNone(accepted["responded_at"])

        with self.assertRaises(HTTPException) as repeated:
            accept_collaboration_request(
                self.recipient.id, request["id"], self.session
            )
        self.assertEqual(repeated.exception.status_code, 409)

    def test_only_recipient_can_reject_and_repeated_rejection_is_rejected(self):
        request = self.send(recipient=self.other)

        with self.assertRaises(HTTPException) as forbidden:
            reject_collaboration_request(
                self.sender.id, request["id"], self.session
            )
        self.assertEqual(forbidden.exception.status_code, 403)

        rejected = reject_collaboration_request(
            self.other.id, request["id"], self.session
        )
        self.assertEqual(rejected["status"], "rejected")
        self.assertIsNotNone(rejected["responded_at"])

        with self.assertRaises(HTTPException) as repeated:
            reject_collaboration_request(self.other.id, request["id"], self.session)
        self.assertEqual(repeated.exception.status_code, 409)

    def test_sent_and_received_lists_support_status_filters(self):
        received_pending = self.send()
        self.send(sender=self.other, recipient=self.recipient)
        sent_pending = self.send(recipient=self.other)
        accept_collaboration_request(
            self.recipient.id, received_pending["id"], self.session
        )

        received = list_received_requests(
            self.recipient.id, None, 0, 20, self.session
        )
        received_by_status = list_received_requests(
            self.recipient.id, "accepted", 0, 20, self.session
        )
        sent = list_sent_requests(self.sender.id, None, 0, 20, self.session)
        sent_pending_only = list_sent_requests(
            self.sender.id, "pending", 0, 20, self.session
        )

        self.assertEqual(len(received), 2)
        self.assertEqual([item["status"] for item in received_by_status], ["accepted"])
        self.assertEqual(len(sent), 2)
        self.assertEqual([item["id"] for item in sent_pending_only], [sent_pending["id"]])

    def test_terminal_request_allows_new_request_between_same_pair(self):
        accepted_request = self.send()
        accept_collaboration_request(
            self.recipient.id, accepted_request["id"], self.session
        )
        reverse_after_accept = self.send(
            sender=self.recipient,
            recipient=self.sender,
        )
        self.assertEqual(reverse_after_accept["status"], "pending")

        rejected_request = self.send(sender=self.other, recipient=self.recipient)
        reject_collaboration_request(
            self.recipient.id, rejected_request["id"], self.session
        )
        new_after_reject = self.send(sender=self.recipient, recipient=self.other)
        self.assertEqual(new_after_reject["status"], "pending")

    def test_unknown_creator_and_request_ids_return_not_found(self):
        with self.assertRaises(HTTPException) as missing_creator:
            list_received_requests(999, None, 0, 20, self.session)
        self.assertEqual(missing_creator.exception.status_code, 404)

        with self.assertRaises(HTTPException) as missing_request:
            accept_collaboration_request(self.recipient.id, 999, self.session)
        self.assertEqual(missing_request.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()