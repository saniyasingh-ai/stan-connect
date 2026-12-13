"""Idempotent fictional demo creator profiles for local development and testing."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.models import Creator

# All 16 profiles are fictional and use approximate Delhi-NCR city/locality only.
DEMO_CREATORS: list[dict] = [
    {
        "name": "Ananya Verma",
        "username": "ananyatech_demo",
        "city": "Gurugram",
        "locality": "Cyber City",
        "niche": "Tech",
        "platform": "YouTube",
        "follower_count": 18500,
        "bio": "Fictional demo creator reviewing budget studio gear and desk setups for students.",
        "collaboration_goals": "Co-host a budget creator studio tour series.",
        "availability": "Weekends",
        "content_style": "Crisp studio tutorials",
    },
    {
        "name": "Rohan Khanna",
        "username": "rohanplays_demo",
        "city": "Gurugram",
        "locality": "DLF Phase 4",
        "niche": "Gaming",
        "platform": "Twitch",
        "follower_count": 42000,
        "bio": "Fictional demo streamer sharing indie game playtests and beginner game-dev logs.",
        "collaboration_goals": "Run co-op indie game streams with nearby creators.",
        "availability": "Evenings",
        "content_style": "Interactive livestreams",
    },
    {
        "name": "Meera Kapoor",
        "username": "meeracooks_demo",
        "city": "Gurugram",
        "locality": "Sohna Road",
        "niche": "Food",
        "platform": "Instagram",
        "follower_count": 12400,
        "bio": "Fictional demo food creator making 15-minute PG and apartment recipes on a budget.",
        "collaboration_goals": "Film street-food taste tests with local creators.",
        "availability": "Weekdays",
        "content_style": "Fast-paced overhead Reels",
    },
    {
        "name": "Kabir Malhotra",
        "username": "kabirframes_demo",
        "city": "Delhi",
        "locality": "Hauz Khas",
        "niche": "Photography",
        "platform": "Instagram",
        "follower_count": 6800,
        "bio": "Fictional demo street photographer sharing composition breakdowns and editing presets.",
        "collaboration_goals": "Organize weekend photo walks and portrait swaps.",
        "availability": "Weekends",
        "content_style": "Moody visual carousels",
    },
    {
        "name": "Diya Sharma",
        "username": "diyaflow_demo",
        "city": "Delhi",
        "locality": "Connaught Place",
        "niche": "Fitness",
        "platform": "TikTok",
        "follower_count": 64500,
        "bio": "Fictional demo wellness creator posting low-impact mobility routines for desk workers.",
        "collaboration_goals": "Film outdoor park workout challenges with wellness creators.",
        "availability": "Mornings",
        "content_style": "Upbeat voiceover shorts",
    },
    {
        "name": "Arjun Nair",
        "username": "arjunbeats_demo",
        "city": "Delhi",
        "locality": None,
        "niche": "Music",
        "platform": "YouTube",
        "follower_count": 9500,
        "bio": "Fictional demo beatmaker turning everyday ambient sounds into lo-fi tracks.",
        "collaboration_goals": "Produce custom intro music for local video creators.",
        "availability": "Flexible",
        "content_style": "Behind-the-scenes studio clips",
    },
    {
        "name": "Sana Siddiqui",
        "username": "sanathrifts_demo",
        "city": "Noida",
        "locality": "Sector 18",
        "niche": "Fashion",
        "platform": "TikTok",
        "follower_count": 112000,
        "bio": "Fictional demo stylist documenting thrift flips and sustainable capsule wardrobes.",
        "collaboration_goals": "Host budget thrift-swap styling challenges in person.",
        "availability": "Weekends",
        "content_style": "High-energy lookbooks",
    },
    {
        "name": "Vikram Joshi",
        "username": "vikramexplains_demo",
        "city": "Noida",
        "locality": "Sector 62",
        "niche": "Education",
        "platform": "LinkedIn",
        "follower_count": 3100,
        "bio": "Fictional demo educator creating visual explainers on study workflows and career prep.",
        "collaboration_goals": "Record Q&A discussion clips with tech and design creators.",
        "availability": "Evenings",
        "content_style": "Clean whiteboard carousels",
    },
    {
        "name": "Ishita Sen",
        "username": "ishitasketch_demo",
        "city": "Faridabad",
        "locality": "Sector 15",
        "niche": "Art",
        "platform": "Instagram",
        "follower_count": 27400,
        "bio": "Fictional demo illustrator sharing watercolor sketchbooks and cafe drawing vlogs.",
        "collaboration_goals": "Create sketchbook-swap and speed-painting collab reels.",
        "availability": "Weekdays",
        "content_style": "Cozy ASMR art reels",
    },
    {
        "name": "Karan Bansal",
        "username": "karanlaughs_demo",
        "city": "Faridabad",
        "locality": None,
        "niche": "Comedy",
        "platform": "TikTok",
        "follower_count": 150000,
        "bio": "Fictional demo comedy creator writing relatable roommate skits and NCR metro humor.",
        "collaboration_goals": "Film two-person comedy sketches with local creators.",
        "availability": "Flexible",
        "content_style": "Punchy two-character skits",
    },
    {
        "name": "Aarav Mehta",
        "username": "aaravfuel_demo",
        "city": "Noida",
        "locality": "Sector 50",
        "niche": "Nutrition",
        "platform": "Instagram",
        "follower_count": 8700,
        "bio": "Fictional demo nutrition creator sharing practical meal-prep ideas for active students.",
        "collaboration_goals": "Create meal-prep guides with local fitness creators.",
        "availability": "Weekday Evenings",
        "content_style": "Educational meal-prep Reels",
    },
    {
        "name": "Naina Kapoor",
        "username": "nainatravels_demo",
        "city": "Faridabad",
        "locality": "Sector 21C",
        "niche": "Travel",
        "platform": "YouTube",
        "follower_count": 14600,
        "bio": "Fictional demo travel creator documenting accessible day trips and local photo walks.",
        "collaboration_goals": "Build a community through local photo walks.",
        "availability": "Weekend Mornings",
        "content_style": "Cinematic travel vlogs",
    },
    {
        "name": "Aashi Gupta",
        "username": "aashitech_demo",
        "city": "Delhi",
        "locality": "Saket",
        "niche": "Technology",
        "platform": "YouTube",
        "follower_count": 13200,
        "bio": "Fictional demo technology creator reviewing affordable cameras and desk gear for new creators.",
        "collaboration_goals": "Co-host a budget creator studio tour series.",
        "availability": "Weekends",
        "content_style": "Crisp studio tutorials",
    },
    {
        "name": "Nikhil Rao",
        "username": "nikhilplays_demo",
        "city": "Gurugram",
        "locality": "Sector 56",
        "niche": "Gaming",
        "platform": "Twitch",
        "follower_count": 19700,
        "bio": "Fictional demo streamer covering indie game playtests and relaxed co-op sessions.",
        "collaboration_goals": "Run co-op indie game streams with nearby creators.",
        "availability": "Evenings",
        "content_style": "Interactive livestreams",
    },
    {
        "name": "Ira Khanna",
        "username": "irafitness_demo",
        "city": "Noida",
        "locality": "Sector 76",
        "niche": "Fitness",
        "platform": "Instagram",
        "follower_count": 15800,
        "bio": "Fictional demo fitness creator sharing beginner-friendly mobility and strength routines.",
        "collaboration_goals": "Film outdoor park workout challenges with wellness creators.",
        "availability": "Mornings",
        "content_style": "Upbeat voiceover shorts",
    },
    {
        "name": "Tara Menon",
        "username": "taratastes_demo",
        "city": "Faridabad",
        "locality": "Sector 16",
        "niche": "Food",
        "platform": "Instagram",
        "follower_count": 10300,
        "bio": "Fictional demo food creator making quick neighborhood food guides and budget recipes.",
        "collaboration_goals": "Film street-food taste tests with local creators.",
        "availability": "Weekdays",
        "content_style": "Fast-paced overhead Reels",
    },
]


def seed_creators(db: Session) -> int:
    """Insert missing demo creators without duplicating existing usernames."""
    existing_usernames = set(db.scalars(select(Creator.username)).all())
    new_creators = [
        Creator(**profile)
        for profile in DEMO_CREATORS
        if profile["username"] not in existing_usernames
    ]
    if not new_creators:
        return 0

    db.add_all(new_creators)
    db.commit()
    return len(new_creators)


if __name__ == "__main__":
    init_db()
    session = SessionLocal()
    try:
        added = seed_creators(session)
        total = len(session.scalars(select(Creator.id)).all())
        print(f"Seeded {added} new demo creators (total creators in DB: {total}).")
    finally:
        session.close()
