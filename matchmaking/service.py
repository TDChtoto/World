from __future__ import annotations

from database.models import UserProfile


def find_matches(profile: UserProfile, candidates: list[UserProfile], limit: int = 5) -> list[UserProfile]:
    """Rank candidates by tag similarity and audience size proximity."""
    source_tags = profile.tag_set

    def score(candidate: UserProfile) -> tuple[float, int]:
        common_tags = len(source_tags & candidate.tag_set)
        max_audience = max(profile.subscribers, candidate.subscribers, 1)
        distance = abs(profile.subscribers - candidate.subscribers) / max_audience
        audience_score = 1 - distance
        # Higher total score first; stable tie-breaker by larger audience.
        return (common_tags * 3 + audience_score, candidate.subscribers)

    ranked = sorted(candidates, key=score, reverse=True)
    return ranked[:limit]
