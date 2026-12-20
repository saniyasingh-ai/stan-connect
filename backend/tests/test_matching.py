"""Focused tests for creator matching and demo seeding."""

import unittest
from collections import Counter
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Creator
from app.routes.creators import list_creator_matches
from app.schemas import CreatorMatchResponse
from app.seed import DEMO_CREATORS, seed_creators
from app.services.matching import MATCH_WEIGHTS, canonical_niche, score_creators


def make_creator(**overrides):
    values = {
        "city": "Delhi",
        "locality": "Hauz Khas",
        "niche": "fitness",
        "collaboration_goals": "community_building",
        "availability": "weekday_evenings",
        "content_style": "educational",
        "follower_count": 100,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def make_db_creator(username, niche, **overrides):
    values = {
        "name": username.title(),
        "username": username,
        "city": "Delhi",
        "locality": "Hauz Khas",
        "niche": niche,
        "platform": "Instagram",
        "follower_count": 100,
        "bio": "Fictional test creator.",
        "collaboration_goals": "community_building",
        "availability": "weekday_evenings",
        "content_style": "educational",
    }
    values.update(overrides)
    return Creator(**values)


class MatchingScoringTests(unittest.TestCase):
    def test_weights_total_one_hundred_and_followers_do_not_change_score(self):
        self.assertEqual(sum(MATCH_WEIGHTS.values()), 100)
        first = make_creator(follower_count=1)
        second = make_creator(niche="nutrition", follower_count=2)
        changed_followers = make_creator(follower_count=999_999)

        self.assertEqual(
            score_creators(first, second)["score"],
            score_creators(changed_followers, second)["score"],
        )

    def test_similar_complementary_and_unrelated_niches(self):
        self.assertEqual(
            score_creators(make_creator(niche="Photography"), make_creator(niche="Art"))["match_type"],
            "similar",
        )
        self.assertEqual(
            score_creators(make_creator(niche="fitness"), make_creator(niche="nutrition"))["match_type"],
            "complementary",
        )
        self.assertIsNone(
            score_creators(make_creator(niche="fitness"), make_creator(niche="gaming"))
        )

    def test_motivation_aliases_match_personal_development(self):
        for niche in ("Motivation", "Self-Improvement", "Personal Growth", "Self Help", "Mindset"):
            self.assertEqual(canonical_niche(niche), "personal_development")

        motivation = make_creator(niche="Motivation", city="Gurugram")
        education = make_creator(niche="Education", city="Noida")
        result = score_creators(motivation, education)

        self.assertIsNotNone(result)
        self.assertEqual(result["match_type"], "complementary")
        self.assertGreater(result["score"], 0)

    def test_ncr_city_labels_with_country_suffix_are_normalized(self):
        gurugram = make_creator(niche="Motivation", city="Gurugram, India")
        noida = make_creator(niche="Education", city="Noida, India")

        result = score_creators(gurugram, noida)

        self.assertEqual(result["breakdown"]["location"]["score"], 45)
        self.assertEqual(
            result["breakdown"]["location"]["reason"],
            "They are in different Delhi-NCR cities.",
        )

    def test_non_overlapping_availability_scores_zero(self):
        result = score_creators(
            make_creator(availability="weekday_mornings"),
            make_creator(niche="nutrition", availability="weekend_evenings"),
        )

        self.assertEqual(result["breakdown"]["availability"]["score"], 0)


class MatchingEndpointTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.session.add_all(
            [
                make_db_creator("fitness_one", "Fitness"),
                make_db_creator("fitness_two", "fitness"),
                make_db_creator("nutrition_three", "Nutrition"),
                make_db_creator("gaming_four", "Gaming"),
            ]
        )
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_filters_exclude_self_and_return_schema_compatible_results(self):
        all_matches = list_creator_matches(1, "all", None, 10, self.session)
        similar = list_creator_matches(1, "similar", None, 10, self.session)
        complementary = list_creator_matches(1, "complementary", None, 10, self.session)
        limited = list_creator_matches(1, "all", None, 1, self.session)
        high_score = list_creator_matches(1, "all", 95, 10, self.session)

        self.assertEqual({item["creator"].id for item in all_matches}, {2, 3})
        self.assertTrue(all(item["creator"].id != 1 for item in all_matches))
        self.assertEqual([item["creator"].id for item in similar], [2])
        self.assertEqual([item["creator"].id for item in complementary], [3])
        self.assertEqual(len(limited), 1)
        self.assertEqual([item["creator"].id for item in high_score], [2])
        self.assertEqual(sum(all_matches[0]["breakdown"][key]["weight"] for key in MATCH_WEIGHTS), 100)
        CreatorMatchResponse.model_validate(all_matches[0])

    def test_missing_creator_returns_not_found(self):
        with self.assertRaises(HTTPException) as error:
            list_creator_matches(999, "all", None, 10, self.session)

        self.assertEqual(error.exception.status_code, 404)


class DemoSeedTests(unittest.TestCase):
    def test_seed_is_sixteen_profiles_distributed_and_idempotent(self):
        self.assertEqual(len(DEMO_CREATORS), 16)
        self.assertEqual(
            len({profile["username"] for profile in DEMO_CREATORS}),
            16,
        )
        self.assertEqual(
            Counter(profile["city"] for profile in DEMO_CREATORS),
            {"Delhi": 4, "Gurugram": 4, "Noida": 4, "Faridabad": 4},
        )

        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            self.assertEqual(seed_creators(session), 16)
            self.assertEqual(seed_creators(session), 0)
            creators = session.scalars(select(Creator)).all()
            self.assertEqual(len(creators), 16)
            self.assertEqual(
                Counter(creator.city for creator in creators),
                {"Delhi": 4, "Gurugram": 4, "Noida": 4, "Faridabad": 4},
            )

            ananya = session.scalar(
                select(Creator).where(Creator.username == "ananyatech_demo")
            )
            similar = list_creator_matches(ananya.id, "similar", None, 100, session)
            complementary = list_creator_matches(
                ananya.id, "complementary", None, 100, session
            )

            self.assertIn("aashitech_demo", {match["creator"].username for match in similar})

            motivation_profile = make_db_creator(
                "motivation_creator",
                "Motivation",
                city="Gurugram",
                locality="",
            )
            session.add(motivation_profile)
            session.commit()
            motivation_matches = list_creator_matches(
                motivation_profile.id, "all", None, 100, session
            )
            self.assertIn(
                "vikramexplains_demo",
                {match["creator"].username for match in motivation_matches},
            )
            self.assertIn(
                "vikramexplains_demo",
                {match["creator"].username for match in complementary},
            )
            for match in similar + complementary:
                weighted_total = sum(
                    factor["weighted_score"]
                    for factor in match["breakdown"].values()
                )
                self.assertAlmostEqual(match["score"], weighted_total)
        engine.dispose()


if __name__ == "__main__":
    unittest.main()