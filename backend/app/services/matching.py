"""Compatibility scoring for creator profiles."""

import re


MATCH_WEIGHTS = {
    "niche": 30,
    "location": 25,
    "collaboration_goals": 20,
    "availability": 15,
    "content_style": 10,
}

COMPLEMENTARY_NICHE_COMPATIBILITY: dict[str, set[str]] = {
    "fitness": {"nutrition"},
    "nutrition": {"food"},
    "fashion": {"beauty"},
    "travel": {"photography"},
    "technology": {"education"},
    "gaming": {"entertainment"},
    "education": {"personal_development"},
    "lifestyle": {"food", "fashion"},
}

NCR_CITIES = {"delhi", "gurugram", "noida", "faridabad", "ghaziabad"}

_NICHE_ALIASES = {
    "tech": "technology",
    "wellness": "fitness",
    "self_improvement": "personal_development",
    "personal_growth": "personal_development",
    "self_help": "personal_development",
    "motivation": "personal_development",
    "mindset": "personal_development",
    "personal_development": "personal_development",
    "self_development": "personal_development",
    "art": "photography",
    "comedy": "entertainment",
}
_CITY_ALIASES = {"gurgaon": "gurugram", "new_delhi": "delhi"}

_GOAL_IDS = {
    "audience_growth",
    "brand_exposure",
    "paid_collaborations",
    "community_building",
    "portfolio_building",
    "product_launch",
}

_GOAL_COMPATIBILITY: dict[str, set[str]] = {
    "audience_growth": {"community_building", "brand_exposure"},
    "brand_exposure": {"paid_collaborations", "product_launch"},
    "community_building": {"portfolio_building"},
    "portfolio_building": {"product_launch"},
}

_AVAILABILITY_IDS = {
    "weekday_mornings",
    "weekday_afternoons",
    "weekday_evenings",
    "weekend_mornings",
    "weekend_evenings",
}

_STYLE_IDS = {
    "educational",
    "tutorials",
    "storytelling",
    "aesthetic",
    "short_form",
    "vlogs",
    "reviews",
    "cinematic",
    "entertaining",
    "livestreams",
}

_STYLE_COMPATIBILITY: dict[str, set[str]] = {
    "educational": {"tutorials", "reviews"},
    "storytelling": {"vlogs", "cinematic"},
    "aesthetic": {"cinematic"},
    "short_form": {"educational", "entertaining", "reviews"},
    "livestreams": {"entertaining"},
}


def _identifier(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def canonical_niche(value: str | None) -> str:
    identifier = _identifier(value)
    return _NICHE_ALIASES.get(identifier, identifier)


def _canonical_city(value: str | None) -> str:
    # UI/imported profiles may store a display label such as "Gurugram, India".
    # Compare the city component, not the full display string.
    city = (value or "").split(",", maxsplit=1)[0]
    identifier = _identifier(city)
    return _CITY_ALIASES.get(identifier, identifier)


def _is_compatible(first: str, second: str, mapping: dict[str, set[str]]) -> bool:
    return second in mapping.get(first, set()) or first in mapping.get(second, set())


def _goal_ids(value: str | None) -> set[str]:
    identifier = _identifier(value)
    if identifier in _GOAL_IDS:
        return {identifier}

    text = (value or "").lower()
    matches = set()
    if any(term in text for term in ("audience", "growth", "nearby creator")):
        matches.add("audience_growth")
    if any(term in text for term in ("brand", "exposure", "sponsor")):
        matches.add("brand_exposure")
    if "paid" in text:
        matches.add("paid_collaborations")
    if any(
        term in text
        for term in ("community", "co-host", "co-op", "collab", "in person", "swap", "local creator", "challenge", "photo walk", "taste test")
    ):
        matches.add("community_building")
    if any(term in text for term in ("portfolio", "record", "produce", "create", "custom intro")):
        matches.add("portfolio_building")
    if any(term in text for term in ("product", "launch")):
        matches.add("product_launch")
    return matches


def _availability_slots(value: str | None) -> set[str]:
    identifier = _identifier(value)
    if identifier in _AVAILABILITY_IDS:
        return {identifier}

    text = (value or "").lower()
    slots = set()
    if "flexible" in text or "anytime" in text:
        return set(_AVAILABILITY_IDS)
    if "weekday" in text or "weekdays" in text:
        slots.update({"weekday_mornings", "weekday_afternoons", "weekday_evenings"})
    if "weekend" in text or "weekends" in text:
        slots.update({"weekend_mornings", "weekend_evenings"})
    if "morning" in text:
        slots.update({"weekday_mornings", "weekend_mornings"})
    if "afternoon" in text:
        slots.add("weekday_afternoons")
    if "evening" in text:
        slots.update({"weekday_evenings", "weekend_evenings"})
    return slots


def _style_ids(value: str | None) -> set[str]:
    identifier = _identifier(value)
    if identifier in _STYLE_IDS:
        return {identifier}

    text = (value or "").lower()
    styles = set()
    aliases = {
        "educational": ("educational", "whiteboard", "explainer"),
        "tutorials": ("tutorial", "how-to"),
        "storytelling": ("storytelling", "behind-the-scenes", "behind the scenes"),
        "aesthetic": ("aesthetic", "moody", "cozy", "lookbook", "visual carousel"),
        "short_form": ("short", "reel", "reels", "clip"),
        "vlogs": ("vlog",),
        "reviews": ("review",),
        "cinematic": ("cinematic",),
        "entertaining": ("entertaining", "comedy", "skit", "punchy", "high-energy"),
        "livestreams": ("livestream", "live stream", "stream"),
    }
    for style, terms in aliases.items():
        if any(term in text for term in terms):
            styles.add(style)
    return styles


def _similarity(first: set[str], second: set[str]) -> float:
    if not first or not second:
        return 0.0
    return len(first & second) / len(first | second)


def _goal_score(first: set[str], second: set[str]) -> tuple[float, str]:
    if first & second:
        shared = sorted(first & second)[0].replace("_", " ")
        return 1.0, f"Both creators share the {shared} collaboration goal."
    if any(_is_compatible(left, right, _GOAL_COMPATIBILITY) for left in first for right in second):
        return 0.7, "Their collaboration goals are complementary."
    if first and second:
        return 0.15, "Their stated collaboration goals have little overlap."
    return 0.0, "There is not enough standardized goal information to compare."


def _style_score(first: set[str], second: set[str]) -> tuple[float, str]:
    if first & second:
        shared = sorted(first & second)[0].replace("_", " ")
        return 1.0, f"Both creators use a {shared} content style."
    if any(_is_compatible(left, right, _STYLE_COMPATIBILITY) for left in first for right in second):
        return 0.7, "Their content styles are compatible for a joint format."
    if first and second:
        return 0.15, "Their content styles are different."
    return 0.0, "There is not enough standardized content-style information to compare."


def _location_score(first: object, second: object) -> tuple[float, str]:
    first_city = _canonical_city(getattr(first, "city", None))
    second_city = _canonical_city(getattr(second, "city", None))
    first_locality = _identifier(getattr(first, "locality", None))
    second_locality = _identifier(getattr(second, "locality", None))

    if first_city == second_city and first_locality and first_locality == second_locality:
        return 1.0, "They are in the same approximate locality."
    if first_city == second_city:
        return 0.8, "They are in the same city."
    if first_city in NCR_CITIES and second_city in NCR_CITIES:
        return 0.45, "They are in different Delhi-NCR cities."
    return 0.0, "They are outside the same city or Delhi-NCR area."


def score_creators(first: object, second: object) -> dict | None:
    """Score all creators with usable niches; unrelated niches become discovery matches."""
    first_niche = canonical_niche(getattr(first, "niche", None))
    second_niche = canonical_niche(getattr(second, "niche", None))
    if not first_niche or not second_niche:
        return None

    if first_niche == second_niche:
        match_type = "similar"
        niche_value = 1.0
        niche_reason = f"Both creators focus on {first_niche.replace('_', ' ')}."
    elif _is_compatible(first_niche, second_niche, COMPLEMENTARY_NICHE_COMPATIBILITY):
        match_type = "complementary"
        niche_value = 0.7
        niche_reason = (
            f"{first_niche.replace('_', ' ').title()} and "
            f"{second_niche.replace('_', ' ')} are complementary niches."
        )
    else:
        match_type = "discovery"
        niche_value = 0.25
        niche_reason = (
            f"{first_niche.replace('_', ' ').title()} and "
            f"{second_niche.replace('_', ' ')} are different niches; "
            "consider this an exploratory collaboration, not a close-fit match."
        )

    location_value, location_reason = _location_score(first, second)
    goal_value, goal_reason = _goal_score(
        _goal_ids(getattr(first, "collaboration_goals", None)),
        _goal_ids(getattr(second, "collaboration_goals", None)),
    )
    first_availability = _availability_slots(getattr(first, "availability", None))
    second_availability = _availability_slots(getattr(second, "availability", None))
    availability_value = _similarity(first_availability, second_availability)
    if first_availability & second_availability:
        shared_slots = sorted(first_availability & second_availability)
        availability_reason = f"They share availability in {', '.join(shared_slots).replace('_', ' ')}."
    elif first_availability and second_availability:
        availability_reason = "Their availability does not overlap."
    else:
        availability_reason = "There is not enough standardized availability information to compare."

    style_value, style_reason = _style_score(
        _style_ids(getattr(first, "content_style", None)),
        _style_ids(getattr(second, "content_style", None)),
    )

    factor_values = {
        "niche": (niche_value, niche_reason),
        "location": (location_value, location_reason),
        "collaboration_goals": (goal_value, goal_reason),
        "availability": (availability_value, availability_reason),
        "content_style": (style_value, style_reason),
    }
    breakdown = {}
    total = 0.0
    for factor, (value, reason) in factor_values.items():
        weight = MATCH_WEIGHTS[factor]
        weighted_score = value * weight
        total += weighted_score
        breakdown[factor] = {
            "score": round(value * 100, 2),
            "weight": weight,
            "weighted_score": round(weighted_score, 2),
            "reason": reason,
        }

    return {
        "score": round(total, 2),
        "match_type": match_type,
        "breakdown": breakdown,
        "reasons": [reason for _, reason in factor_values.values()],
    }