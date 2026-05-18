from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import aiosqlite

from database.models import DEFAULT_STATUS, CollaborationRequest, UserProfile

logger = logging.getLogger(__name__)


class Database:
    """SQLite repository layer.

    The public methods deliberately hide SQL details from handlers so the storage
    can be replaced by PostgreSQL later with minimal changes in business logic.
    """

    def __init__(self, path: str) -> None:
        self.path = path

    async def init(self) -> None:
        db_path = Path(self.path)
        if db_path.parent != Path("."):
            db_path.parent.mkdir(parents=True, exist_ok=True)

        async with aiosqlite.connect(self.path) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY,
                    username TEXT,
                    channel_name TEXT NOT NULL,
                    channel_link TEXT NOT NULL,
                    description TEXT NOT NULL,
                    subscribers INTEGER NOT NULL CHECK (subscribers >= 0),
                    audience_range TEXT NOT NULL DEFAULT 'custom',
                    tags TEXT NOT NULL,
                    content_type TEXT NOT NULL CHECK (content_type IN ('SFW', 'NSFW')),
                    content_tags TEXT NOT NULL DEFAULT 'sfw',
                    art_examples TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'collaboration',
                    donation_total INTEGER NOT NULL DEFAULT 0,
                    browsing_position INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await self._ensure_user_extra_columns(db)
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER NOT NULL,
                    receiver_id INTEGER NOT NULL,
                    request_type TEXT NOT NULL CHECK (request_type IN ('promo', 'activity')),
                    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'declined')),
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(sender_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
                    FOREIGN KEY(receiver_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_requests_receiver_status
                ON requests(receiver_id, status)
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_users_subscribers
                ON users(subscribers)
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS reputation_votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER NOT NULL,
                    voter_id INTEGER NOT NULL,
                    target_id INTEGER NOT NULL,
                    value INTEGER NOT NULL CHECK (value IN (-1, 1)),
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(request_id, voter_id, target_id),
                    FOREIGN KEY(request_id) REFERENCES requests(id) ON DELETE CASCADE,
                    FOREIGN KEY(voter_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
                    FOREIGN KEY(target_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_reputation_target
                ON reputation_votes(target_id, value)
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS donations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount INTEGER NOT NULL CHECK (amount > 0),
                    currency TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_donations_user
                ON donations(user_id)
                """
            )
            await db.commit()
        logger.info("Database initialized at %s", self.path)

    @staticmethod
    async def _ensure_user_extra_columns(db: aiosqlite.Connection) -> None:
        cursor = await db.execute("PRAGMA table_info(users)")
        columns = {row[1] for row in await cursor.fetchall()}
        if "status" not in columns:
            await db.execute(
                "ALTER TABLE users ADD COLUMN status TEXT NOT NULL DEFAULT 'collaboration'"
            )
        if "audience_range" not in columns:
            await db.execute("ALTER TABLE users ADD COLUMN audience_range TEXT NOT NULL DEFAULT 'custom'")
        if "content_tags" not in columns:
            await db.execute("ALTER TABLE users ADD COLUMN content_tags TEXT NOT NULL DEFAULT 'sfw'")
        if "donation_total" not in columns:
            await db.execute(
                "ALTER TABLE users ADD COLUMN donation_total INTEGER NOT NULL DEFAULT 0"
            )
        if "browsing_position" not in columns:
            await db.execute("ALTER TABLE users ADD COLUMN browsing_position INTEGER NOT NULL DEFAULT 0")

    async def upsert_user(self, profile: UserProfile) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO users (
                    telegram_id, username, channel_name, channel_link, description,
                    subscribers, audience_range, tags, content_type, content_tags, art_examples, status, donation_total, browsing_position
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    username = excluded.username,
                    channel_name = excluded.channel_name,
                    channel_link = excluded.channel_link,
                    description = excluded.description,
                    subscribers = excluded.subscribers,
                    audience_range = excluded.audience_range,
                    tags = excluded.tags,
                    content_type = excluded.content_type,
                    content_tags = excluded.content_tags,
                    art_examples = excluded.art_examples,
                    status = excluded.status,
                    donation_total = MAX(users.donation_total, excluded.donation_total),
                    browsing_position = users.browsing_position,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    profile.telegram_id,
                    profile.username,
                    profile.channel_name,
                    profile.channel_link,
                    profile.description,
                    profile.subscribers,
                    profile.audience_range,
                    profile.tags,
                    profile.content_type,
                    profile.content_tags,
                    profile.art_examples,
                    profile.status,
                    profile.donation_total,
                    profile.browsing_position,
                ),
            )
            await db.execute(
                """
                UPDATE users
                SET donation_total = MAX(
                    donation_total,
                    COALESCE((SELECT SUM(amount) FROM donations WHERE user_id = ?), 0)
                )
                WHERE telegram_id = ?
                """,
                (profile.telegram_id, profile.telegram_id),
            )
            await db.commit()

    async def get_user(self, telegram_id: int) -> UserProfile | None:
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
            row = await cursor.fetchone()
            return self._row_to_profile(row) if row else None

    async def list_users_except(self, telegram_id: int) -> list[UserProfile]:
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM users WHERE telegram_id != ?", (telegram_id,))
            rows = await cursor.fetchall()
            return [self._row_to_profile(row) for row in rows]

    async def create_request(self, sender_id: int, receiver_id: int, request_type: str) -> int:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                INSERT INTO requests(sender_id, receiver_id, request_type)
                VALUES (?, ?, ?)
                """,
                (sender_id, receiver_id, request_type),
            )
            await db.commit()
            return int(cursor.lastrowid)

    async def get_request(self, request_id: int) -> CollaborationRequest | None:
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM requests WHERE id = ?", (request_id,))
            row = await cursor.fetchone()
            return self._row_to_request(row) if row else None

    async def update_request_status(self, request_id: int, status: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("UPDATE requests SET status = ? WHERE id = ?", (status, request_id))
            await db.commit()

    async def update_user_status(self, telegram_id: int, status: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE telegram_id = ?",
                (status, telegram_id),
            )
            await db.commit()

    async def update_browsing_position(self, telegram_id: int, position: int) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET browsing_position = ?, updated_at = CURRENT_TIMESTAMP WHERE telegram_id = ?",
                (max(position, 0), telegram_id),
            )
            await db.commit()

    async def delete_user_profile(self, telegram_id: int) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            await db.execute(
                """
                DELETE FROM reputation_votes
                WHERE voter_id = ? OR target_id = ? OR request_id IN (
                    SELECT id FROM requests WHERE sender_id = ? OR receiver_id = ?
                )
                """,
                (telegram_id, telegram_id, telegram_id, telegram_id),
            )
            await db.execute("DELETE FROM requests WHERE sender_id = ? OR receiver_id = ?", (telegram_id, telegram_id))
            await db.execute("DELETE FROM users WHERE telegram_id = ?", (telegram_id,))
            await db.commit()

    async def create_donation(self, user_id: int, amount: int, currency: str) -> int:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "INSERT INTO donations(user_id, amount, currency) VALUES (?, ?, ?)",
                (user_id, amount, currency),
            )
            await db.execute(
                "UPDATE users SET donation_total = donation_total + ? WHERE telegram_id = ?",
                (amount, user_id),
            )
            await db.commit()
            return int(cursor.lastrowid)

    async def get_donation_supporters_count(self) -> int:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute("SELECT COUNT(DISTINCT user_id) FROM donations")
            row = await cursor.fetchone()
            return int(row[0])

    async def add_reputation_vote(self, request_id: int, voter_id: int, target_id: int, value: int) -> bool:
        """Create or update a reputation vote after an accepted collaboration.

        Returns False when the request is not accepted or the vote is not between
        the two request participants.
        """
        if value not in (-1, 1):
            return False

        request = await self.get_request(request_id)
        if not request or request.status != "accepted":
            return False

        participants = {request.sender_id, request.receiver_id}
        if voter_id not in participants or target_id not in participants or voter_id == target_id:
            return False

        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO reputation_votes(request_id, voter_id, target_id, value)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(request_id, voter_id, target_id) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (request_id, voter_id, target_id, value),
            )
            await db.commit()
        return True

    async def get_reputation(self, telegram_id: int) -> tuple[int, int]:
        """Return likes and dislikes for a user profile."""
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN value = 1 THEN 1 ELSE 0 END), 0) AS likes,
                    COALESCE(SUM(CASE WHEN value = -1 THEN 1 ELSE 0 END), 0) AS dislikes
                FROM reputation_votes
                WHERE target_id = ?
                """,
                (telegram_id,),
            )
            row = await cursor.fetchone()
            return int(row[0]), int(row[1])

    @staticmethod
    def normalize_tags(tags: Iterable[str] | str) -> str:
        raw_tags = tags.split(",") if isinstance(tags, str) else tags
        cleaned: list[str] = []
        seen: set[str] = set()
        for tag in raw_tags:
            value = tag.strip().lower().lstrip("#")
            if value and value not in seen:
                cleaned.append(value)
                seen.add(value)
        return ", ".join(cleaned)

    @staticmethod
    def _row_to_profile(row: aiosqlite.Row) -> UserProfile:
        return UserProfile(
            telegram_id=row["telegram_id"],
            username=row["username"],
            channel_name=row["channel_name"],
            channel_link=row["channel_link"],
            description=row["description"],
            subscribers=row["subscribers"],
            audience_range=row["audience_range"] if "audience_range" in row.keys() else "custom",
            tags=row["tags"],
            content_type=row["content_type"],
            content_tags=row["content_tags"] if "content_tags" in row.keys() else "sfw",
            art_examples=row["art_examples"],
            status=row["status"] if "status" in row.keys() else DEFAULT_STATUS,
            donation_total=row["donation_total"] if "donation_total" in row.keys() else 0,
            browsing_position=row["browsing_position"] if "browsing_position" in row.keys() else 0,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_request(row: aiosqlite.Row) -> CollaborationRequest:
        return CollaborationRequest(
            id=row["id"],
            sender_id=row["sender_id"],
            receiver_id=row["receiver_id"],
            request_type=row["request_type"],
            status=row["status"],
            created_at=row["created_at"],
        )
