"""Ranking from the Data and Model Spec.

Four steps: eligibility filters (AND), preference (exact tags and occasion
keywords, 80/20), trend lookup, then S = weight_P * P + weight_T * T + weight_Q * Q.

P and Q are on a 0–5 scale. T is the catalog S_score stretched onto that same
0–5 scale, so the published weights are comparable. The spec stores one
precomputed score per product; this uses that row.
"""
import sqlite3
from datetime import date, datetime, timedelta, timezone

from app.config import WEIGHTS
from app.quality import catalog_quality_prior, quality_score

TOP_N = 20


def _today() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/Los_Angeles")).date()
    except Exception:
        return (datetime.now(timezone.utc) - timedelta(hours=8)).date()


def _keywords(occasion: str | None) -> list[str]:
    if not occasion or not str(occasion).strip():
        return []
    text = str(occasion).strip().lower()
    words = []
    for raw in text.replace("-", " ").replace("'", " ").split():
        word = "".join(ch for ch in raw if ch.isalnum())
        if len(word) >= 3 and word not in words:
            words.append(word)
    return words


def _load(connection):
    products = connection.execute(
        """
        SELECT p.product_id, p.product_category, p.product_name, p.price, p.trend_topic,
               p.delivery_zip_code, p.estimated_delivery_days, p.customer_rating, p.review_count,
               t.s_score, t.growth_pct
        FROM products p
        LEFT JOIN trend_scores t
          ON t.product_id = p.product_id AND t.product_category = p.product_category
        WHERE p.availability = 'in_stock' AND p.is_giftable = 1 AND p.price > 0
        """
    ).fetchall()
    tags: dict[tuple, set[str]] = {}
    tag_text: dict[tuple, dict[str, str]] = {}
    for row in connection.execute("SELECT product_id, product_category, tag FROM product_interest_tags"):
        key = (row["product_id"], row["product_category"])
        tags.setdefault(key, set()).add(row["tag"].lower())
        tag_text.setdefault(key, {})[row["tag"].lower()] = row["tag"]
    scores = [float(row["s_score"]) for row in products if row["s_score"] is not None]
    return products, tags, tag_text, (min(scores) if scores else 0.0), (max(scores) if scores else 0.0)


def _passes(row, request, today: date, ignore_budget: bool) -> bool:
    price = row["price"]
    if not ignore_budget:
        if request.get("budget_min") is not None and (price is None or price < request["budget_min"]):
            return False
        if request.get("budget_max") is not None and (price is None or price > request["budget_max"]):
            return False
    zip_code = request.get("delivery_zip_code")
    if zip_code:
        stored = "".join(ch for ch in str(row["delivery_zip_code"] or "") if ch.isdigit())[:5]
        if stored != zip_code:
            return False
    arrival = request.get("desired_arrival_date")
    if arrival and zip_code:
        days_left = (date.fromisoformat(arrival) - today).days
        delivery = row["estimated_delivery_days"]
        if delivery is None or int(delivery) > days_left:
            return False
    name = (row["product_name"] or "").lower()
    for keyword in request.get("exclude_keywords") or []:
        if keyword and keyword.lower() in name:
            return False
    excluded = {item.lower() for item in (request.get("exclude_categories") or [])}
    if (row["product_category"] or "").lower() in excluded:
        return False
    return True


def _trend(raw_score, low: float, high: float) -> float:
    if raw_score is None or high <= low:
        return 0.0
    return 5.0 * (float(raw_score) - low) / (high - low)


def _score_row(row, request, tags, tag_text, low, high, prior):
    key = (row["product_id"], row["product_category"])
    wanted = [str(tag) for tag in (request.get("interests") or [])]
    owned = tags.get(key, set())
    matched = [tag_text.get(key, {}).get(tag.lower(), tag) for tag in wanted if tag.lower() in owned]
    interest = (len(matched) / len(wanted)) if wanted else 1.0
    haystack = f"{row['product_name'] or ''} {row['trend_topic'] or ''}".lower()
    found = [word for word in _keywords(request.get("occasion")) if word in haystack]
    keywords = _keywords(request.get("occasion"))
    occasion = (len(found) / len(keywords)) if keywords else 1.0
    preference = 5.0 * (0.8 * interest + 0.2 * occasion)
    trend = _trend(row["s_score"], low, high)
    quality = quality_score(row["customer_rating"], row["review_count"], prior["C"], prior["m"])
    final = (
        WEIGHTS["preference"] * preference
        + WEIGHTS["trend"] * trend
        + WEIGHTS["quality"] * quality
    )
    reason_parts = []
    if matched:
        reason_parts.append("Matches " + ", ".join(matched) + ".")
    if found:
        reason_parts.append("Matches occasion.")
    if 3.0 <= trend <= 5.0:
        reason_parts.append("High trend score.")
    if not reason_parts:
        reason_parts.append("Recommended for you.")
    budget_max = request.get("budget_max")
    excess = None
    if budget_max is not None and row["price"] is not None and row["price"] > budget_max:
        excess = round(float(row["price"]) - float(budget_max), 2)
    return {
        "product_id": row["product_id"],
        "product_category": row["product_category"],
        "scores": {
            "preference": round(preference, 4),
            "trend": round(trend, 4),
            "quality": round(quality, 4),
            "final": round(final, 4),
        },
        "reason": " ".join(reason_parts),
        "matched_interests": matched,
        "matched_occasion_keywords": found,
        "trend_growth_pct": (round(float(row["growth_pct"]), 1) if row["growth_pct"] is not None else None),
        "budget_excess": excess,
        "_sort": (final, row["review_count"] or 0),
    }


def recommend_gifts(request: dict, db_path: str) -> dict:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        products, tags, tag_text, low, high = _load(connection)
        prior = catalog_quality_prior(connection)
    finally:
        connection.close()
    today = _today()
    chosen = [row for row in products if _passes(row, request, today, ignore_budget=False)]
    expanded = False
    has_budget = request.get("budget_min") is not None or request.get("budget_max") is not None
    if not chosen and has_budget:
        chosen = [row for row in products if _passes(row, request, today, ignore_budget=True)]
        expanded = bool(chosen)
    ranked = [
        _score_row(row, request, tags, tag_text, low, high, prior)
        for row in chosen
    ]
    ranked.sort(key=lambda item: item["_sort"], reverse=True)
    results = []
    for item in ranked[:TOP_N]:
        item.pop("_sort", None)
        if not expanded:
            item["budget_excess"] = None
        results.append(item)
    return {"budget_expanded": expanded, "results": results}
