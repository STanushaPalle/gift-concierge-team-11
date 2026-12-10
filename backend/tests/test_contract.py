import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import score_weights
from app.main import app
from app.quality import catalog_quality_prior, percentile_25, quality_score, round_half_up

SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"


def test_quality_weights():
    assert score_weights(True) == {"preference": 0.5, "trend": 0.3, "quality": 0.2}
    assert abs(sum(score_weights(False).values()) - 1.0) < 1e-9


def test_quality_score_formula():
    assert percentile_25([10, 30]) == pytest.approx(15)
    assert round_half_up(1.5) == 2
    assert quality_score(5, 10, 4, 10) == pytest.approx(4.5)
    assert quality_score(None, 0, 4, 10) == 4


def _seed(path: Path) -> None:
    connection = sqlite3.connect(path)
    connection.executescript(SCHEMA.read_text(encoding="utf-8"))
    connection.execute(
        """
        INSERT INTO products (
            product_id, product_category, product_name, price, url, availability,
            customer_rating, review_count, interest_tags, trend_topic, delivery_zip_code,
            estimated_delivery_days, retrieved_at, is_giftable
        ) VALUES
            (1, 'Toys', 'Block Set', 19.99, 'https://example.com/blocks', 'in_stock',
             4.0, 10, '["blocks"]', 'building toys', '94704', 3, '2026-12-06', 1),
            (2, 'Food', 'Milk', 3.5, 'https://example.com/milk', 'in_stock',
             NULL, 0, '[]', NULL, '94704', 2, '2026-12-06', 0)
        """
    )
    connection.execute(
        "INSERT INTO product_interest_tags (product_id, product_category, tag) VALUES (1, 'Toys', 'blocks')"
    )
    connection.execute(
        """
        INSERT INTO product_variant_options (
            product_id, product_category, option_type, option_value, linked_item_id, linked_item_url
        ) VALUES (1, 'Toys', 'actual_color', 'Red', 55, 'https://example.com/red')
        """
    )
    connection.commit()
    prior = catalog_quality_prior(connection)
    connection.close()
    assert prior["C"] == pytest.approx(4.0)
    assert prior["m"] == 10
    assert prior["valid_products"] == 1


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "t.db"
    _seed(db_path)
    monkeypatch.setattr("app.config.DATABASE_PATH", str(db_path))
    return TestClient(app)


def test_catalog_lists_and_consent(client):
    assert client.get("/categories").json() == {"categories": ["Food", "Toys"]}
    assert client.get("/interest-tags").json() == {"interest_tags": ["blocks"]}
    assert client.get("/users/demo/consent").json()["save_preferences"] is False
    saved = client.put("/users/demo/consent", json={"save_preferences": True, "share_location": False})
    assert saved.status_code == 200
    assert saved.json()["save_preferences"] is True


def test_unpriced_items_are_not_free_gifts(client):
    from app.service import database_path
    with sqlite3.connect(database_path()) as connection:
        connection.execute("UPDATE products SET price = 0 WHERE product_id = 1")
    response = client.post("/recommendations", json={"budget_max": 50})
    assert response.status_code == 200
    assert response.json()["results"] == []


def test_config_reports_mode_without_credentials(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    assert client.get("/config").json()["chat_mode"] == "demo"
    monkeypatch.setenv("LLM_API_KEY", "private-test-value")
    response = client.get("/config")
    assert response.json()["chat_mode"] == "model"
    assert "private-test-value" not in response.text


def test_recipient_requires_consent_and_known_tags(client):
    rejected = client.post("/users/demo/recipients", json={"display_name": "Dad", "interests": ["blocks"]})
    assert rejected.status_code == 409
    client.put("/users/demo/consent", json={"save_preferences": True, "share_location": False})
    created = client.post(
        "/users/demo/recipients",
        json={
            "display_name": "Dad",
            "relationship": "Dad",
            "interests": ["blocks", "not-a-tag"],
            "exclude_categories": ["Food"],
            "previous_gifts": [{"product_name": "socks", "occasion": "Birthday", "given_year": 2025}],
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["ignored_interests"] == ["not-a-tag"]
    assert body["recipient"]["interests"] == ["blocks"]
    assert body["recipient"]["previous_gifts"][0]["product_name"] == "socks"
    assert client.delete(f"/users/demo").status_code == 204
    assert client.get("/users/demo/recipients").json() == {"recipients": []}


def test_recommendations_keep_real_products_only(client, monkeypatch):
    captured = {}

    def fake(request, db_path):
        captured["request"] = request
        return {
            "budget_expanded": True,
            "results": [
                {
                    "product_id": 1,
                    "product_category": "Toys",
                    "product_name": "NOT THE DB NAME",
                    "scores": {"preference": 0.8, "trend": 0.2, "quality": 4.0, "final": 1.4},
                    "reason": "Matches blocks.",
                    "matched_interests": ["blocks"],
                    "matched_occasion_keywords": ["Birthday"],
                    "budget_excess": None,
                },
                {
                    "product_id": 2,
                    "product_category": "Food",
                    "reason": "grocery",
                    "scores": {},
                    "matched_interests": [],
                    "matched_occasion_keywords": [],
                },
                {
                    "product_id": 999,
                    "product_category": "Toys",
                    "reason": "invented",
                    "scores": {},
                    "matched_interests": [],
                    "matched_occasion_keywords": [],
                },
            ],
        }

    monkeypatch.setattr("app.ranking.recommend_gifts", fake)
    response = client.post(
        "/recommendations",
        json={
            "occasion": "Birthday",
            "interests": ["blocks", "not-a-tag", "Blocks"],
            "budget_min": 10,
            "budget_max": 50,
            "delivery_zip_code": "94704.0",
            "desired_arrival_date": "2026-12-20",
            "exclude_keywords": [" socks ", ""],
            "exclude_categories": ["Nope"],
            "relationship": "Dad",
            "save_preferences": False,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert captured["request"]["delivery_zip_code"] == "94704"
    assert captured["request"]["interests"] == ["blocks"]
    assert captured["request"]["exclude_keywords"] == ["socks"]
    assert "relationship" not in captured["request"]
    assert payload["ignored_interests"] == ["not-a-tag"]
    assert payload["ignored_categories"] == ["Nope"]
    assert payload["budget_expanded"] is True
    assert len(payload["results"]) == 1
    assert payload["results"][0]["product_name"] == "Block Set"
    assert payload["results"][0]["variant_options"][0]["option_value"] == "Red"
    assert payload["results"][0]["reason"] == "Matches blocks. Matches occasion."


def test_unimplemented_hooks_and_validation(client, monkeypatch):
    def missing(*_args, **_kwargs):
        raise NotImplementedError("not ready")

    monkeypatch.setattr("app.ranking.recommend_gifts", missing)
    monkeypatch.setattr("app.agents.copilot_turn", missing)
    monkeypatch.setattr("app.agents.draft_gift_message", missing)
    assert client.post("/recommendations", json={"interests": ["blocks"]}).status_code == 503
    assert client.post("/chat", json={"messages": [{"role": "user", "content": "hi"}], "request": {}}).status_code == 503
    assert client.post("/gift-messages", json={"product_id": 999, "product_category": "Toys"}).status_code == 404
    assert client.post("/gift-messages", json={"product_id": 1, "product_category": "Toys"}).status_code == 503
    assert client.post("/recommendations", json={"budget_min": 40, "budget_max": 10}).status_code == 422


def test_spec_ranking_filters_and_expands_budget(client):
    matched = client.post(
        "/recommendations",
        json={"interests": ["blocks"], "budget_max": 50, "delivery_zip_code": "94704", "desired_arrival_date": "2099-01-01"},
    )
    assert matched.status_code == 200
    body = matched.json()
    assert body["budget_expanded"] is False
    assert [row["product_id"] for row in body["results"]] == [1]
    assert body["results"][0]["product_name"] == "Block Set"
    assert body["results"][0]["matched_interests"] == ["blocks"]
    assert "Matches blocks" in body["results"][0]["reason"]

    widened = client.post("/recommendations", json={"interests": ["blocks"], "budget_max": 5})
    assert widened.status_code == 200
    wide = widened.json()
    assert wide["budget_expanded"] is True
    assert wide["results"][0]["budget_excess"] == pytest.approx(14.99)

    blocked = client.post("/recommendations", json={"interests": ["blocks"], "exclude_keywords": ["block"]})
    assert blocked.status_code == 200
    assert blocked.json()["results"] == []
    assert blocked.json()["budget_expanded"] is False


def test_save_updates_recipient(client, monkeypatch):
    def fake(request, db_path):
        return {"budget_expanded": False, "results": []}

    monkeypatch.setattr("app.ranking.recommend_gifts", fake)
    client.put("/users/demo/consent", json={"save_preferences": True, "share_location": False})
    created = client.post("/users/demo/recipients", json={"display_name": "Dad", "interests": ["blocks"]}).json()
    recipient_id = created["recipient"]["recipient_id"]
    saved = client.post(
        "/recommendations",
        json={
            "user_id": "demo",
            "recipient_id": recipient_id,
            "save_preferences": True,
            "interests": [],
            "relationship": "Father",
            "delivery_zip_code": "94704",
        },
    )
    assert saved.status_code == 200
    profile = client.get(f"/recipients/{recipient_id}").json()
    assert profile["interests"] == []
    assert profile["relationship"] == "Father"
    missing = client.post(
        "/recommendations",
        json={"save_preferences": True, "interests": ["blocks"]},
    )
    assert missing.status_code == 400
