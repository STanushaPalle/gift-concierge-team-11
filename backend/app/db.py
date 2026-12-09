"""SQLite access for the catalog, consent, and recipient profiles."""
import json
import sqlite3
import uuid
from pathlib import Path

from .schemas import Recipient, RecipientWrite


class ConsentRequired(Exception):
    pass


class NotFound(Exception):
    pass


def connect():
    from .config import DATABASE_PATH

    path = Path(DATABASE_PATH)
    if not path.exists():
        raise FileNotFoundError(DATABASE_PATH)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _index(connection, sql: str, column: str) -> dict[str, str]:
    return {row[column].lower(): row[column] for row in connection.execute(sql) if row[column]}


def tag_index(connection) -> dict[str, str]:
    return _index(connection, "SELECT DISTINCT tag FROM product_interest_tags", "tag")


def category_index(connection) -> dict[str, str]:
    return _index(connection, "SELECT DISTINCT product_category FROM products", "product_category")


def list_categories(connection) -> list[str]:
    rows = connection.execute(
        "SELECT DISTINCT product_category FROM products ORDER BY product_category"
    ).fetchall()
    return [row[0] for row in rows]


def list_interest_tags(connection) -> list[str]:
    rows = connection.execute("SELECT DISTINCT tag FROM product_interest_tags ORDER BY tag").fetchall()
    return [row[0] for row in rows]


def ensure_user(connection, user_id: str) -> None:
    connection.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))


def get_consent(connection, user_id: str) -> dict:
    row = connection.execute(
        "SELECT save_preferences, share_location FROM consent_settings WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return {"user_id": user_id, "save_preferences": False, "share_location": False}
    return {
        "user_id": user_id,
        "save_preferences": bool(row["save_preferences"]),
        "share_location": bool(row["share_location"]),
    }


def put_consent(connection, user_id: str, save_preferences: bool, share_location: bool) -> dict:
    ensure_user(connection, user_id)
    connection.execute(
        """
        INSERT INTO consent_settings (user_id, save_preferences, share_location, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            save_preferences = excluded.save_preferences,
            share_location = excluded.share_location,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_id, int(save_preferences), int(share_location)),
    )
    connection.commit()
    return get_consent(connection, user_id)


def delete_user(connection, user_id: str) -> None:
    cursor = connection.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    connection.commit()
    if cursor.rowcount == 0:
        raise NotFound(user_id)


def _gifts(connection, recipient_id: str) -> list[dict]:
    rows = connection.execute(
        """
        SELECT gift_id, product_name, occasion, given_year
        FROM previous_gifts WHERE recipient_id = ? ORDER BY gift_id
        """,
        (recipient_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def _tags_for(connection, recipient_id: str) -> list[str]:
    rows = connection.execute(
        "SELECT tag FROM recipient_interests WHERE recipient_id = ? ORDER BY tag",
        (recipient_id,),
    ).fetchall()
    return [row[0] for row in rows]


def _categories_for(connection, recipient_id: str) -> list[str]:
    rows = connection.execute(
        "SELECT category FROM recipient_excluded_categories WHERE recipient_id = ? ORDER BY category",
        (recipient_id,),
    ).fetchall()
    return [row[0] for row in rows]


def _recipient_from_row(connection, row) -> Recipient:
    return Recipient(
        recipient_id=row["recipient_id"],
        user_id=row["user_id"],
        display_name=row["display_name"],
        relationship=row["relationship"],
        age_range=row["age_range"],
        interests=_tags_for(connection, row["recipient_id"]),
        exclude_categories=_categories_for(connection, row["recipient_id"]),
        previous_gifts=_gifts(connection, row["recipient_id"]),
    )


def get_recipient(connection, recipient_id: str) -> Recipient:
    row = connection.execute("SELECT * FROM recipients WHERE recipient_id = ?", (recipient_id,)).fetchone()
    if row is None:
        raise NotFound(recipient_id)
    return _recipient_from_row(connection, row)


def list_recipients(connection, user_id: str) -> list[Recipient]:
    rows = connection.execute(
        "SELECT * FROM recipients WHERE user_id = ? ORDER BY display_name",
        (user_id,),
    ).fetchall()
    return [_recipient_from_row(connection, row) for row in rows]


def _require_save_consent(connection, user_id: str) -> None:
    consent = get_consent(connection, user_id)
    if not consent["save_preferences"]:
        raise ConsentRequired(user_id)


def _replace_children(connection, recipient_id: str, body: RecipientWrite) -> None:
    connection.execute("DELETE FROM recipient_interests WHERE recipient_id = ?", (recipient_id,))
    connection.execute("DELETE FROM recipient_excluded_categories WHERE recipient_id = ?", (recipient_id,))
    connection.execute("DELETE FROM previous_gifts WHERE recipient_id = ?", (recipient_id,))
    connection.executemany(
        "INSERT INTO recipient_interests (recipient_id, tag) VALUES (?, ?)",
        [(recipient_id, tag) for tag in body.interests],
    )
    connection.executemany(
        "INSERT INTO recipient_excluded_categories (recipient_id, category) VALUES (?, ?)",
        [(recipient_id, category) for category in body.exclude_categories],
    )
    connection.executemany(
        """
        INSERT INTO previous_gifts (recipient_id, product_name, occasion, given_year)
        VALUES (?, ?, ?, ?)
        """,
        [(recipient_id, gift.product_name, gift.occasion, gift.given_year) for gift in body.previous_gifts],
    )


def create_recipient(connection, user_id: str, body: RecipientWrite) -> Recipient:
    _require_save_consent(connection, user_id)
    ensure_user(connection, user_id)
    recipient_id = str(uuid.uuid4())
    connection.execute(
        """
        INSERT INTO recipients (recipient_id, user_id, display_name, relationship, age_range)
        VALUES (?, ?, ?, ?, ?)
        """,
        (recipient_id, user_id, body.display_name, body.relationship, body.age_range),
    )
    _replace_children(connection, recipient_id, body)
    connection.commit()
    return get_recipient(connection, recipient_id)


def update_recipient(connection, recipient_id: str, body: RecipientWrite) -> Recipient:
    current = get_recipient(connection, recipient_id)
    _require_save_consent(connection, current.user_id)
    connection.execute(
        """
        UPDATE recipients
        SET display_name = ?, relationship = ?, age_range = ?, updated_at = CURRENT_TIMESTAMP
        WHERE recipient_id = ?
        """,
        (body.display_name, body.relationship, body.age_range, recipient_id),
    )
    _replace_children(connection, recipient_id, body)
    connection.commit()
    return get_recipient(connection, recipient_id)


def delete_recipient(connection, recipient_id: str) -> None:
    cursor = connection.execute("DELETE FROM recipients WHERE recipient_id = ?", (recipient_id,))
    connection.commit()
    if cursor.rowcount == 0:
        raise NotFound(recipient_id)


def remember_search(connection, body, ranking: dict) -> None:
    """Persist this search only when the shopper opted in. Profiles are replaced by the lists they sent."""
    if not body.save_preferences:
        return
    if not body.user_id:
        raise ValueError("user_id is required to save preferences")
    ensure_user(connection, body.user_id)
    share_location = 1 if ranking.get("delivery_zip_code") else None
    existing = connection.execute(
        "SELECT share_location FROM consent_settings WHERE user_id = ?",
        (body.user_id,),
    ).fetchone()
    if existing is None:
        connection.execute(
            """
            INSERT INTO consent_settings (user_id, save_preferences, share_location)
            VALUES (?, 1, ?)
            """,
            (body.user_id, 1 if ranking.get("delivery_zip_code") else 0),
        )
    else:
        if share_location is None:
            connection.execute(
                """
                UPDATE consent_settings
                SET save_preferences = 1, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (body.user_id,),
            )
        else:
            connection.execute(
                """
                UPDATE consent_settings
                SET save_preferences = 1, share_location = 1, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (body.user_id,),
            )
    if body.recipient_id:
        owned = connection.execute(
            "SELECT recipient_id FROM recipients WHERE recipient_id = ? AND user_id = ?",
            (body.recipient_id, body.user_id),
        ).fetchone()
        if owned is None:
            raise NotFound(body.recipient_id)
        if body.relationship is not None:
            connection.execute(
                "UPDATE recipients SET relationship = ?, updated_at = CURRENT_TIMESTAMP WHERE recipient_id = ?",
                (body.relationship.strip(), body.recipient_id),
            )
        if body.age_range is not None:
            connection.execute(
                "UPDATE recipients SET age_range = ?, updated_at = CURRENT_TIMESTAMP WHERE recipient_id = ?",
                (body.age_range.strip(), body.recipient_id),
            )
        connection.execute("DELETE FROM recipient_interests WHERE recipient_id = ?", (body.recipient_id,))
        connection.execute(
            "DELETE FROM recipient_excluded_categories WHERE recipient_id = ?",
            (body.recipient_id,),
        )
        connection.executemany(
            "INSERT INTO recipient_interests (recipient_id, tag) VALUES (?, ?)",
            [(body.recipient_id, tag) for tag in ranking["interests"]],
        )
        connection.executemany(
            "INSERT INTO recipient_excluded_categories (recipient_id, category) VALUES (?, ?)",
            [(body.recipient_id, category) for category in ranking["exclude_categories"]],
        )
    payload = {
        "ranking_request": ranking,
        "relationship": body.relationship,
        "age_range": body.age_range,
        "recipient_id": body.recipient_id,
    }
    connection.execute(
        """
        INSERT INTO search_sessions (session_id, user_id, request_json, saved)
        VALUES (?, ?, ?, 1)
        """,
        (str(uuid.uuid4()), body.user_id, json.dumps(payload)),
    )
    connection.commit()


def _score_dict(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    scores = {}
    for key in ("preference", "trend", "quality", "final"):
        value = raw.get(key)
        scores[key] = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    return scores


def _string_list(raw) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


def hydrate_results(connection, raw_results) -> list[dict]:
    """Keep ranker order. Fill catalog fields from SQLite. Drop unknown, ungifted, or out-of-stock rows."""
    if not isinstance(raw_results, list):
        raise ValueError("recommend_gifts results must be a list")
    hydrated = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        product_id, category = item.get("product_id"), item.get("product_category")
        if product_id is None or not category:
            continue
        row = connection.execute(
            """
            SELECT product_id, product_category, product_name, price, url, availability,
                   customer_rating, review_count, estimated_delivery_days, is_giftable, trend_topic
            FROM products WHERE product_id = ? AND product_category = ?
            """,
            (int(product_id), category),
        ).fetchone()
        if row is None or row["availability"] != "in_stock" or not row["is_giftable"]:
            continue
        options = connection.execute(
            """
            SELECT option_type, option_value, linked_item_id, linked_item_url
            FROM product_variant_options
            WHERE product_id = ? AND product_category = ?
            ORDER BY option_id
            """,
            (row["product_id"], row["product_category"]),
        ).fetchall()
        excess = item.get("budget_excess")
        hydrated.append(
            {
                "product_id": row["product_id"],
                "product_category": row["product_category"],
                "product_name": row["product_name"],
                "price": row["price"],
                "url": row["url"],
                "availability": row["availability"],
                "customer_rating": row["customer_rating"],
                "review_count": row["review_count"] or 0,
                "estimated_delivery_days": row["estimated_delivery_days"],
                "is_giftable": bool(row["is_giftable"]),
                "trend_topic": row["trend_topic"],
                "variant_options": [dict(option) for option in options],
                "scores": _score_dict(item.get("scores")),
                "reason": "" if item.get("reason") is None else str(item.get("reason")),
                "matched_interests": _string_list(item.get("matched_interests")),
                "matched_occasion_keywords": _string_list(item.get("matched_occasion_keywords")),
                "trend_growth_pct": (float(item["trend_growth_pct"])
                                     if isinstance(item.get("trend_growth_pct"), (int, float))
                                     and not isinstance(item.get("trend_growth_pct"), bool) else None),
                "budget_excess": float(excess) if isinstance(excess, (int, float)) and not isinstance(excess, bool) else None,
            }
        )
    return hydrated


def apply_explanations(original: list[dict], explained: list[dict]) -> list[dict]:
    """Accept a new reason only when the product key and list length stay the same."""
    if not isinstance(explained, list) or len(explained) != len(original):
        return original
    merged = []
    for current, update in zip(original, explained):
        if not isinstance(update, dict):
            return original
        if update.get("product_id") != current["product_id"] or update.get("product_category") != current["product_category"]:
            return original
        nxt = dict(current)
        if update.get("reason") is not None:
            nxt["reason"] = str(update["reason"])
        merged.append(nxt)
    return merged


def product_name(connection, product_id: int, product_category: str) -> str:
    row = connection.execute(
        """
        SELECT product_name FROM products
        WHERE product_id = ? AND product_category = ? AND availability = 'in_stock' AND is_giftable = 1
        """,
        (product_id, product_category),
    ).fetchone()
    if row is None:
        raise NotFound(f"{product_id}|{product_category}")
    return row["product_name"]
