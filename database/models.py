from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

DEFAULT_STATUS = "collaboration"

ContentType = Literal["SFW", "NSFW"]
RequestType = Literal["promo", "activity"]
RequestStatus = Literal["pending", "accepted", "declined"]


@dataclass(frozen=True)
class UserProfile:
    telegram_id: int
    username: str | None
    channel_name: str
    channel_link: str
    description: str
    subscribers: int
    tags: str
    content_type: ContentType
    art_examples: str
    status: str = DEFAULT_STATUS
    audience_range: str = "custom"
    content_tags: str = "sfw"
    donation_total: int = 0
    browsing_position: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def tag_set(self) -> set[str]:
        return {tag.strip().lower().lstrip("#") for tag in self.tags.split(",") if tag.strip()}


@dataclass(frozen=True)
class CollaborationRequest:
    id: int
    sender_id: int
    receiver_id: int
    request_type: RequestType
    status: RequestStatus
    created_at: datetime | None = None
