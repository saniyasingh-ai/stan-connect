
"""Tests for authenticated creator profile creation and linking."""

import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Creator, User
from app.routes.creators import (
    create_my_creator_profile,
    get_my_creator_profile,
)
from app.schemas import CreatorCreate
from app.services.auth import hash_password


def make_profile(username="new_creator"):
    return CreatorCreate(
        name="New Creator",
        username=username,
        city="Gurugram",
        locality="Sector 14",
        niche="Technology",
        platform="Instagram",
        follower_count=500,
        bio="A fictional test creator.",
        collaboration_goals="Find collaboration partners.",
        availability="Weekends",
        content_style="Educational",
    )


class CreatorProfileLinkingTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

        self.user = User(
            email="first@example.com",
            password_hash=hash_password("test-password-123"),
        )
        self.other_user = User(
            email="second@example.com",
            password_hash=hash_password("test-password-456"),
        )

        self.session.add_all([self.user, self.other_user])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_user_can_create_and_link_own_profile(self):
        creator = create_my_creator_profile(
            make_profile(),
            self.user,
            None,
            self.session,
        )

        self.assertIsNotNone(creator.id)
        self.assertEqual(self.user.creator_id, creator.id)
        self.assertEqual(creator.username, "new_creator")

        stored_user = self.session.get(User, self.user.id)
        self.assertEqual(stored_user.creator_id, creator.id)

    def test_user_can_retrieve_own_profile(self):
        creator = create_my_creator_profile(
            make_profile(),
            self.user,
            None,
            self.session,
        )

        retrieved = get_my_creator_profile(
            self.user,
            self.session,
        )

        self.assertEqual(retrieved.id, creator.id)
        self.assertEqual(retrieved.username, "new_creator")

    def test_user_without_profile_gets_not_found(self):
        with self.assertRaises(HTTPException) as error:
            get_my_creator_profile(
                self.user,
                self.session,
            )

        self.assertEqual(error.exception.status_code, 404)

    def test_user_cannot_create_second_profile(self):
        create_my_creator_profile(
            make_profile(),
            self.user,
            None,
            self.session,
        )

        with self.assertRaises(HTTPException) as error:
            create_my_creator_profile(
                make_profile("another_creator"),
                self.user,
                None,
                self.session,
            )

        self.assertEqual(error.exception.status_code, 409)

    def test_duplicate_username_is_rejected(self):
        create_my_creator_profile(
            make_profile("taken_username"),
            self.user,
            None,
            self.session,
        )

        with self.assertRaises(HTTPException) as error:
            create_my_creator_profile(
                make_profile("taken_username"),
                self.other_user,
                None,
                self.session,
            )

        self.assertEqual(error.exception.status_code, 409)
        self.assertIsNone(self.other_user.creator_id)

    def test_second_user_cannot_retrieve_first_users_profile(self):
        creator = create_my_creator_profile(
            make_profile(),
            self.user,
            None,
            self.session,
        )

        with self.assertRaises(HTTPException) as error:
            get_my_creator_profile(
                self.other_user,
                self.session,
            )

        self.assertEqual(error.exception.status_code, 404)
        self.assertNotEqual(self.other_user.creator_id, creator.id)


if __name__ == "__main__":
    unittest.main()
