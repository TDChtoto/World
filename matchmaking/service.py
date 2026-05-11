from __future__ import annotations

from database.models import DEFAULT_STATUS, UserProfile

INACTIVE_STATUS = "inactive"


def find_matches(profile: UserProfile, candidates: list[UserProfile], limit: int = 5) -> list[UserProfile]:
    """Rank candidates by tag similarity, matching goals and audience proximity."""
    source_tags = profile.tag_set
    source_status = profile.status or DEFAULT_STATUS

    # The status is also a soft filter: users who are not looking for cooperation
    # are hidden unless the current user has the same status and intentionally browses.
    filtered = [
        candidate
        for candidate in candidates
        if candidate.status != INACTIVE_STATUS or source_status == INACTIVE_STATUS
    ]

    def score(candidate: UserProfile) -> tuple[float, int]:
        common_tags = len(source_tags & candidate.tag_set)
        max_audience = max(profile.subscribers, candidate.subscribers, 1)
        distance = abs(profile.subscribers - candidate.subscribers) / max_audience
        audience_score = 1 - distance
        status_score = 2.5 if candidate.status == source_status else 0
        supporter_score = 0.15 if candidate.donation_total > 0 else 0
        # Higher total score first; stable tie-breaker by larger audience.
        return (common_tags * 3 + status_score + audience_score + supporter_score, candidate.subscribers)

    ranked = sorted(filtered, key=score, reverse=True)
    return ranked[:limit]
