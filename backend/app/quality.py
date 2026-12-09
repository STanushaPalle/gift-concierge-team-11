"""Bayesian quality score Q, from customer_rating and review_count.

Data confirmed Q stays in the prototype. recommend_gifts should call these
helpers instead of re-deriving C and m.

valid products: review_count > 0 and customer_rating between 0 and 5.
C = mean customer_rating of valid products.
m = max(1, round-half-up of the 25th percentile of their review counts).
The percentile uses linear interpolation: position = 0.25 * (n - 1).

Q = (n / (n + m)) * r + (m / (n + m)) * C
A product with no usable rating (n = 0 or rating missing) gets Q = C.
"""
import math


def percentile_25(values: list[float]) -> float:
    if not values:
        return 1.0
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    position = 0.25 * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def round_half_up(value: float) -> int:
    return int(math.floor(value + 0.5))


def catalog_quality_prior(connection) -> dict:
    rows = connection.execute(
        """
        SELECT customer_rating, review_count
        FROM products
        WHERE review_count > 0
          AND customer_rating IS NOT NULL
          AND customer_rating >= 0
          AND customer_rating <= 5
        """
    ).fetchall()
    if not rows:
        return {"C": 0.0, "m": 1, "valid_products": 0}
    ratings = [float(row[0]) for row in rows]
    counts = [float(row[1]) for row in rows]
    return {
        "C": sum(ratings) / len(ratings),
        "m": max(1, round_half_up(percentile_25(counts))),
        "valid_products": len(rows),
    }


def quality_score(customer_rating, review_count, c_value: float, m_value: int) -> float:
    count = 0 if review_count is None else int(review_count)
    if customer_rating is None or count <= 0:
        return float(c_value)
    rating = float(customer_rating)
    count = float(count)
    prior = float(m_value)
    return (count / (count + prior)) * rating + (prior / (count + prior)) * float(c_value)
