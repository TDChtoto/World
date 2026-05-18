from __future__ import annotations

from database.models import DEFAULT_STATUS, UserProfile
from keyboards.audience import AUDIENCE_RANGES

INACTIVE_STATUS = "inactive"


def _audience_index(profile: UserProfile) -> int:
    keys = list(AUDIENCE_RANGES)
    if profile.audience_range in AUDIENCE_RANGES:
        return keys.index(profile.audience_range)
    value = profile.subscribers
    if value < 50:
        return 0
    if value < 100:
        return 1
    if value < 300:
        return 2
    if value < 1000:
        return 3
    if value < 5000:
        return 4
    return 5


def find_matches(profile: UserProfile, candidates: list[UserProfile], limit: int = 5) -> list[UserProfile]:
    """Rank candidates by tag similarity, goals, content safety and audience range proximity."""
    source_tags = profile.tag_set
    source_status = profile.status or DEFAULT_STATUS
    source_audience_index = _audience_index(profile)

    filtered = [
        candidate
        for candidate in candidates
        if candidate.status != INACTIVE_STATUS or source_status == INACTIVE_STATUS
    ]

    def score(candidate: UserProfile) -> tuple[float, int]:
        common_tags = len(source_tags & candidate.tag_set)
        audience_distance = abs(source_audience_index - _audience_index(candidate))
        audience_score = max(0, 1.5 - audience_distance * 0.35)
        status_score = 2.5 if candidate.status == source_status else 0
        content_score = 1.0 if candidate.content_tags == profile.content_tags else 0
        supporter_score = 0.15 if candidate.donation_total > 0 else 0
        return (common_tags * 3 + status_score + content_score + audience_score + supporter_score, candidate.subscribers)

    ranked = sorted(filtered, key=score, reverse=True)
    return ranked[:limit]
