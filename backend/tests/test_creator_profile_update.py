
"""Tests for creator profile updates and the additive SQLite migration."""

import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.database import Base
from app.migrations import migrate_creator_profile_columns
from app.models import Creator
from app.routes.creators import _update_creator_profile
from app.schemas import CreatorResponse, CreatorUpdate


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


class CreatorProfileUpdateTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

        self.creator = make_creator("profile_one")
        self.other_creator = make_creator("profile_two")

        self.session.add_all([self.creator, self.other_creator])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_updates_existing_fields_and_social_links(self):
        updates = CreatorUpdate(
            name="Updated Creator",
            username="updated_creator",
            bio="Updated bio.",
            niche="Technology",
            city="Noida",
            locality="Sector 18",
            platform="YouTube",
            follower_count=2500,
            collaboration_goals="audience_growth",
            availability="weekday_evenings",
            content_style="tutorials",
            instagram_url="https://instagram.com/updated.creator",
            youtube_url="https://youtube.com/@updatedcreator",
            other_social_links=["https://example.com/creator"],
        )

        updated = _update_creator_profile(
            self.creator.id, updates, self.session
        )
        response = CreatorResponse.model_validate(updated)

        self.assertEqual(response.name, "Updated Creator")
        self.assertEqual(response.username, "updated_creator")
        self.assertEqual(response.city, "Noida")
        self.assertEqual(response.follower_count, 2500)
        self.assertEqual(
            response.instagram_url,
            "https://instagram.com/updated.creator",
        )
        self.assertEqual(
            response.youtube_url,
            "https://youtube.com/@updatedcreator",
        )
        self.assertEqual(
            response.other_social_links,
            ["https://example.com/creator"],
        )

    def test_partial_update_preserves_unsupplied_fields(self):
        original_username = self.creator.username
        original_city = self.creator.city

        updated = _update_creator_profile(
            self.creator.id,
            CreatorUpdate(bio="Only the bio changed."),
            self.session,
        )

        self.assertEqual(updated.bio, "Only the bio changed.")
        self.assertEqual(updated.username, original_username)
        self.assertEqual(updated.city, original_city)

    def test_empty_update_is_rejected(self):
        with self.assertRaises(HTTPException) as error:
            _update_creator_profile(
                self.creator.id,
                CreatorUpdate(),
                self.session,
            )

        self.assertEqual(error.exception.status_code, 400)

    def test_invalid_urls_and_negative_followers_fail_validation(self):
        invalid_inputs = (
            {"instagram_url": "not a url"},
            {"youtube_url": "ftp://youtube.com/channel"},
            {"other_social_links": ["not a url"]},
            {"follower_count": -1},
        )

        for values in invalid_inputs:
            with self.subTest(values=values):
                with self.assertRaises(ValidationError):
                    CreatorUpdate(**values)

    def test_duplicate_username_returns_conflict(self):
        updates = CreatorUpdate(
            username=self.other_creator.username
        )

        with self.assertRaises(HTTPException) as error:
            _update_creator_profile(
                self.creator.id,
                updates,
                self.session,
            )

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.creator.username, "profile_one")

    def test_unknown_creator_returns_not_found(self):
        with self.assertRaises(HTTPException) as error:
            _update_creator_profile(
                999,
                CreatorUpdate(name="No such creator"),
                self.session,
            )

        self.assertEqual(error.exception.status_code, 404)


class CreatorProfileMigrationTests(unittest.TestCase):
    def test_migration_adds_social_columns_idempotently_and_preserves_rows(self):
        engine = create_engine("sqlite://")

        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE creators ("
                    "id INTEGER PRIMARY KEY, "
                    "name VARCHAR(100) NOT NULL, "
                    "username VARCHAR(50) NOT NULL UNIQUE, "
                    "city VARCHAR(80) NOT NULL, "
                    "locality VARCHAR(100), "
                    "niche VARCHAR(60) NOT NULL, "
                    "platform VARCHAR(40) NOT NULL, "
                    "follower_count INTEGER NOT NULL, "
                    "bio VARCHAR(300) NOT NULL, "
                    "collaboration_goals VARCHAR(250) NOT NULL, "
                    "availability VARCHAR(60) NOT NULL, "
                    "content_style VARCHAR(100) NOT NULL"
                    ")"
                )
            )

            connection.execute(
                text(
                    "INSERT INTO creators (id, name, username, city, niche, platform, "
                    "follower_count, bio, collaboration_goals, availability, content_style) "
                    "VALUES (1, 'Existing Creator', 'existing_demo', 'Delhi', 'Art', "
                    "'Instagram', 100, 'Existing bio', 'community', 'weekends', 'visual')"
                )
            )

        migrate_creator_profile_columns(engine)
        migrate_creator_profile_columns(engine)

        columns = {
            column["name"]
            for column in inspect(engine).get_columns("creators")
        }

        self.assertTrue(
            {
                "instagram_url",
                "youtube_url",
                "other_social_links",
            }.issubset(columns)
        )

        with engine.connect() as connection:
            existing = connection.execute(
                text(
                    "SELECT id, username, bio "
                    "FROM creators WHERE id = 1"
                )
            ).one()

            self.assertEqual(
                existing,
                (1, "existing_demo", "Existing bio"),
            )

        engine.dispose()


if __name__ == "__main__":
    unittest.main()
