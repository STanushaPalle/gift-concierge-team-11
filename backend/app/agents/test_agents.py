"""Regressions for the public AI hooks and their real FastAPI routes.

The small catalog is a test fixture. Only the ranking callback or remote model
transport is replaced, so route validation and SQLite hydration stay exercised.
"""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import sqlite3

import httpx
import pytest
from fastapi.testclient import TestClient

from app import agents
from app.main import app
from app.schemas import RecommendationRequest

SCHEMA = Path(__file__).resolve().parents[2] / "schema.sql"


@pytest.fixture
def client(tmp_path, monkeypatch):
    database = tmp_path / "agents.db"
    connection = sqlite3.connect(database)
    connection.executescript(SCHEMA.read_text(encoding="utf-8"))
    connection.executemany(
        """INSERT INTO products
        (product_id, product_category, product_name, price, availability,
         interest_tags, delivery_zip_code, estimated_delivery_days, is_giftable)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (1, "Toys", "Block Set", 19.99, "in_stock", '["blocks"]', "94704", 3, 1),
            (2, "Food", "Milk", 3.50, "in_stock", "[]", "94704", 2, 0),
            (3, "Kitchen", "Cooking Set", 16.61, "in_stock", '["cooking"]', "94704", 4, 1),
        ],
    )
    connection.executemany(
        "INSERT INTO product_interest_tags (product_id, product_category, tag) VALUES (?, ?, ?)",
        [(1, "Toys", "blocks"), (1, "Toys", "gaming"), (3, "Kitchen", "cooking")],
    )
    connection.commit()
    connection.close()
    monkeypatch.setattr("app.config.DATABASE_PATH", str(database))
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.setattr(agents, "_today", lambda: date(2026, 12, 8))
    with TestClient(app) as test_client:
        yield test_client


def form(**changes):
    return RecommendationRequest(**changes).model_dump()


def chat(client, message, request=None, history=()):
    return client.post(
        "/chat",
        json={
            "messages": [*history, {"role": "user", "content": message}],
            "request": request or form(),
            "user_id": "demo",
        },
    )


def model_response(patch=None, search=False, clarification=None, *, tool_name="update_gift_preferences"):
    return httpx.Response(
        200,
        request=httpx.Request("POST", "https://model.invalid/v1/chat/completions"),
        json={"choices": [{"message": {"tool_calls": [{
            "id": "call_fixture",
            "type": "function",
            "function": {
                "name": tool_name,
                "arguments": json.dumps({"patch": patch or {}, "search": search, "clarification": clarification}),
            },
        }]}}]},
    )


def enable_model(monkeypatch, response):
    monkeypatch.setenv("LLM_API_KEY", "test-credential")
    monkeypatch.setattr(agents.httpx, "post", lambda *args, **kwargs: response)


def test_offline_cooking_request_fills_contract_fields(client):
    response = chat(
        client,
        "A Christmas gift for a friend who loves cooking. Under $50, delivered to 94704 by December 20.",
    )
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"assistant_message", "request", "results"}
    assert payload["request"]["interests"] == ["cooking"]
    assert payload["request"]["budget_max"] == 50
    assert payload["request"]["delivery_zip_code"] == "94704"
    assert payload["request"]["desired_arrival_date"] == "2026-12-20"
    assert "offline" in payload["assistant_message"].lower()


def test_budget_edit_preserves_current_form_and_manual_changes(client):
    current = form(
        occasion="Birthday", interests=["cooking"], budget_max=50,
        delivery_zip_code="94704", desired_arrival_date="2026-12-20",
        exclude_keywords=["knife"], exclude_categories=["Food"],
        relationship="Neighbor", age_range="adult", recipient_id="selected-person",
        user_id="demo", save_preferences=False,
    )
    response = chat(client, "Actually, keep it under $20.", current, history=[
        {"role": "user", "content": "A Christmas gift for Dad who likes blocks, under $50."},
        {"role": "assistant", "content": "I updated your gift preferences."},
    ])
    assert response.status_code == 200
    assert response.json()["request"] == {**current, "budget_max": 20}
    assert response.json()["results"] is None


def test_explicit_clear_changes_only_requested_field(client):
    current = form(interests=["cooking"], budget_min=5, budget_max=50, exclude_keywords=["knife"])
    response = chat(client, "Clear budget", current)
    assert response.status_code == 200
    assert response.json()["request"] == {**current, "budget_min": None, "budget_max": None}


def test_unrecognized_interest_preserves_existing_selection(client):
    current = form(interests=["blocks"], relationship="Dad")
    response = chat(client, "He likes astrophotography", current)
    assert response.status_code == 200
    assert response.json()["request"]["interests"] == ["blocks"]
    assert response.json()["results"] is None
    assert response.json()["assistant_message"]


def test_search_calls_in_process_pipeline_and_hydrates_catalog(client, monkeypatch):
    captured = {}

    def rank(request, db_path):
        captured.update(request=request, db_path=db_path)
        return {"budget_expanded": False, "results": [{
            "product_id": 3, "product_category": "Kitchen", "product_name": "Untrusted supplied title",
            "scores": {"preference": 80, "trend": 50, "quality": 4.5, "final": 56},
            "reason": "original", "matched_interests": ["cooking"], "matched_occasion_keywords": [],
        }]}

    monkeypatch.setattr("app.ranking.recommend_gifts", rank)
    monkeypatch.setattr(agents.httpx, "post", lambda *_args, **_kwargs: pytest.fail("Offline search made an HTTP call"))
    response = chat(client, "Show me gifts", form(interests=["cooking"], budget_max=20))
    assert response.status_code == 200
    payload = response.json()
    assert captured["request"]["budget_max"] == 20
    assert captured["request"]["interests"] == ["cooking"]
    assert set(captured["request"]) == {
        "occasion", "interests", "budget_min", "budget_max", "delivery_zip_code",
        "desired_arrival_date", "exclude_keywords", "exclude_categories",
    }
    assert payload["results"]["results"][0]["product_name"] == "Cooking Set"
    assert payload["results"]["results"][0]["reason"] == "Matches cooking."
    assert payload["results"]["results"][0]["scores"]["final"] == 56
    with sqlite3.connect(captured["db_path"]) as connection:
        assert connection.execute("SELECT COUNT(*) FROM search_sessions").fetchone()[0] == 0


def test_missing_ranker_preserves_edited_form_for_frontend(client, monkeypatch):
    def unavailable(*_args):
        raise NotImplementedError("recommend_gifts is not implemented yet")

    monkeypatch.setattr("app.ranking.recommend_gifts", unavailable)
    current = form(interests=["cooking"], budget_max=50)
    response = chat(client, "Show me gifts under $20", current)
    assert response.status_code == 200
    assert response.json()["request"]["budget_max"] == 20
    assert response.json()["results"] is None
    assert "not" in response.json()["assistant_message"].lower() or "unavailable" in response.json()["assistant_message"].lower()


def test_explanations_preserve_order_scores_and_input():
    products = [
        {"product_id": 3, "product_category": "Kitchen", "product_name": "Cooking Set", "price": 16.61,
         "scores": {"final": 75}, "matched_interests": ["cooking"],
         "matched_occasion_keywords": ["Christmas"], "reason": "old"},
        {"product_id": 1, "product_category": "Toys", "scores": {"final": 50},
         "matched_interests": [], "matched_occasion_keywords": [], "reason": "old"},
        {"product_id": 9, "product_category": "Toys", "scores": {"trend": 5.0},
         "matched_interests": [], "matched_occasion_keywords": [], "reason": "old"},
    ]
    before = deepcopy(products)
    result = agents.explain_results({}, products)
    assert products == before
    assert len(result) == len(before)
    for original, updated in zip(before, result):
        assert {key: value for key, value in updated.items() if key != "reason"} == {
            key: value for key, value in original.items() if key != "reason"
        }
    assert result[0]["reason"] == "Matches cooking. Matches occasion."
    assert result[1]["reason"] == "Recommended for you."
    assert "cooking" not in result[1]["reason"].lower()
    assert "popular" not in result[1]["reason"].lower()
    assert result[2]["reason"] == "High trend score."


def test_gift_message_uses_validated_database_product(client):
    response = client.post("/gift-messages", json={
        "product_id": 3, "product_category": "Kitchen", "recipient_name": "Sam",
        "occasion": "Birthday", "tone": "warm", "product_name": "Wrong client title",
    })
    assert response.status_code == 200
    assert response.json()["product_name"] == "Cooking Set"
    assert "Cooking Set" in response.json()["message"]
    assert "Wrong client title" not in response.json()["message"]
    assert client.post("/gift-messages", json={"product_id": 3, "product_category": "Toys"}).status_code == 404


def test_model_tool_updates_contract_and_preserves_authoritative_form(client, monkeypatch):
    sent = {}
    monkeypatch.setenv("LLM_API_KEY", "test-credential")

    def post(url, **kwargs):
        sent.update(url=url, body=kwargs["json"])
        return model_response({"budget_max": 20})

    monkeypatch.setattr(agents.httpx, "post", post)
    current = form(interests=["cooking"], relationship="Neighbor", recipient_id="selected",
                   user_id="demo", save_preferences=False, exclude_keywords=["knife"])
    response = chat(client, "Keep it under twenty dollars", current)
    assert response.status_code == 200
    assert response.json()["request"] == {**current, "budget_max": 20}
    assert sent["body"]["tool_choice"]["function"]["name"] == "update_gift_preferences"
    assert "Neighbor" in json.dumps(sent["body"]["messages"])
    assert response.json()["results"] is None


def test_model_clarification_leaves_form_untouched(client, monkeypatch):
    enable_model(monkeypatch, model_response(clarification="Which catalog interest would you like?"))
    current = form(interests=["cooking"], budget_max=50)
    response = chat(client, "Something different", current)
    assert response.status_code == 200
    assert response.json()["request"] == current
    assert response.json()["results"] is None


def test_explicit_no_search_after_previous_search_only_updates_form(client, monkeypatch):
    enable_model(monkeypatch, model_response({"budget_max": 20}, search=False))
    monkeypatch.setattr("app.ranking.recommend_gifts", lambda *_args: pytest.fail("Unexpected search"))
    current = form(interests=["cooking"], budget_max=50)
    response = chat(client, "Set the budget to $20 but do not search yet", current, history=[
        {"role": "user", "content": "Show gift ideas"},
        {"role": "assistant", "content": "Here are the matching gift ideas."},
    ])
    assert response.status_code == 200
    assert response.json()["request"] == {**current, "budget_max": 20}
    assert response.json()["results"] is None


@pytest.mark.parametrize("patch", [
    {"budget_max": -20},
    {"budget_max": True},
    {"budget_max": "cheap"},
    {"budget_max": float("nan")},
    {"budget_max": float("inf")},
    {"desired_arrival_date": "2026-02-30"},
    {"delivery_zip_code": "123"},
])
def test_invalid_model_field_never_enters_form(client, monkeypatch, patch):
    enable_model(monkeypatch, model_response(patch))
    current = form(budget_max=50, interests=["cooking"])
    response = chat(client, "Please update my preferences", current)
    assert response.status_code in (200, 422, 502)
    if response.status_code == 200:
        assert response.json()["request"] == current
        assert response.json()["results"] is None


@pytest.mark.parametrize("patch", [
    {"user_id": "someone-else"}, {"recipient_id": "someone-else"}, {"save_preferences": True},
])
def test_model_cannot_change_identity_or_save_consent(client, monkeypatch, patch):
    enable_model(monkeypatch, model_response(patch))
    current = form(user_id="demo", recipient_id="selected", save_preferences=False)
    response = chat(client, "Update this search", current)
    assert response.status_code in (200, 502)
    if response.status_code == 200:
        assert response.json()["request"] == current


def test_unknown_model_tag_is_not_silently_accepted(client, monkeypatch):
    enable_model(monkeypatch, model_response({"interests": ["astrophotography"]}))
    current = form(interests=["cooking"])
    response = chat(client, "Change the interest", current)
    assert response.status_code == 200
    assert response.json()["request"]["interests"] == ["cooking"]
    assert response.json()["results"] is None


def test_malformed_provider_reply_falls_back_to_local_parser(client, monkeypatch):
    enable_model(monkeypatch, httpx.Response(200,
        request=httpx.Request("POST", "https://model.invalid/v1/chat/completions"),
        json={"choices": []}))
    response = chat(client, "He likes gaming", form(interests=["cooking"]))
    assert response.status_code == 200
    assert response.json()["request"]["interests"] == ["gaming"]
    assert response.json()["assistant_message"].startswith("Offline demo mode. ")
    assert "test-credential" not in response.text


@pytest.mark.parametrize("status", [401, 429, 500])
def test_provider_failure_has_controlled_response(client, monkeypatch, status):
    enable_model(monkeypatch, httpx.Response(status,
        request=httpx.Request("POST", "https://model.invalid/v1/chat/completions"),
        json={"error": {"message": "private provider diagnostic"}}))
    response = chat(client, "Show me gifts", form(interests=["gaming"]))
    assert response.status_code == 200
    assert response.json()["assistant_message"].startswith("Offline demo mode. ")
    assert response.json()["results"]["ranking_request"]["interests"] == ["gaming"]
    assert "private provider diagnostic" not in response.text
    assert "test-credential" not in response.text


def test_follow_up_search_uses_new_budget_and_keeps_other_filters(client, monkeypatch):
    captured = []

    def rank(request, _db_path):
        captured.append(request)
        return {"budget_expanded": False, "results": []}

    monkeypatch.setattr("app.ranking.recommend_gifts", rank)
    current = form(interests=["cooking"], budget_max=50, exclude_keywords=["knife"])
    response = chat(client, "Actually, keep it under $20.", current, history=[
        {"role": "user", "content": "Show me gifts"},
        {"role": "assistant", "content": "Here are the matching gifts."},
    ])
    assert response.status_code == 200
    assert len(captured) == 1
    assert captured[0]["budget_max"] == 20
    assert captured[0]["exclude_keywords"] == ["knife"]
    assert response.json()["results"]["results"] == []


def test_provider_timeout_preserves_form_for_ambiguous_input(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-credential")

    def timeout(*_args, **_kwargs):
        raise httpx.ReadTimeout("private transport diagnostic")

    monkeypatch.setattr(agents.httpx, "post", timeout)
    current = form(interests=["cooking"])
    response = chat(client, "Something different", current)
    assert response.status_code == 200
    assert response.json()["assistant_message"].startswith("Offline demo mode. ")
    assert response.json()["request"] == current
    assert response.json()["results"] is None
    assert "private transport diagnostic" not in response.text


@pytest.mark.parametrize("configured", [False, True])
def test_gaming_quick_reply_then_search_uses_updated_interest(client, monkeypatch, configured):
    if configured:
        monkeypatch.setenv("LLM_API_KEY", "test-credential")
    monkeypatch.setattr(agents.httpx, "post", lambda *_args, **_kwargs: pytest.fail("Shortcut used a provider"))
    current = form(occasion="Christmas", interests=["cooking"], budget_max=50,
                   relationship="Friend", delivery_zip_code="94704", desired_arrival_date="2099-12-24")
    edit = chat(client, "Likes gaming", current).json()
    assert edit["request"] == {**current, "interests": ["gaming"]}
    assert "gaming" in edit["assistant_message"]
    response = chat(client, "show gift ideas", edit["request"], [
        {"role": "user", "content": "Likes gaming"},
        {"role": "assistant", "content": edit["assistant_message"]},
    ]).json()
    assert response["request"] == edit["request"]
    assert response["results"]["ranking_request"]["interests"] == ["gaming"]
    assert response["results"]["results"][0]["matched_interests"] == ["gaming"]
    assert "gaming" in response["assistant_message"]


def test_interest_edits_preserve_unrelated_fields(client):
    current = form(interests=["cooking"], budget_max=25)
    for message, expected in [
        ("Also likes gaming", ["cooking", "gaming"]),
        ("Remove cooking", ["gaming"]),
        ("Switch interests to blocks", ["blocks"]),
        ("Clear interests", []),
        ("gaming", ["gaming"]),
    ]:
        reply = chat(client, message, current).json()
        assert reply["request"] == {**current, "interests": expected}
        current = reply["request"]


def test_birthday_shortcut_searches_without_a_zip(client):
    current = form(occasion="Christmas", interests=["cooking"], desired_arrival_date="2099-12-20")
    response = chat(client, "Birthday under $50", current)
    assert response.status_code == 200
    body = response.json()
    assert body["request"]["occasion"] == "Birthday"
    assert body["request"]["budget_max"] == 50
    assert body["request"]["desired_arrival_date"] == "2099-12-20"
    assert body["results"]["results"]
    assert "ZIP" in body["assistant_message"]
    color = chat(client, "if their favorite color is white, what items are good", current)
    assert color.json()["results"] is None
    assert "color" in color.json()["assistant_message"].lower()


def test_local_card_tones_are_distinct_and_use_catalog_name():
    tones = ["Warm", "Funny", "Short & sweet", "Heartfelt", "Formal"]
    cards = [agents.draft_gift_message(dict(product_name="Cooking Set", recipient_name="Jo",
                                            occasion="Birthday", tone=tone)) for tone in tones]
    assert len(set(cards)) == len(tones)
    assert all("Jo" in card and "Cooking Set" in card and "Happy birthday!" in card for card in cards)
    assert len(cards[2]) < len(cards[0])


@pytest.mark.parametrize(("key", "mode"), [("", "demo"), ("your-key-here", "demo"), ("configured", "model")])
def test_chat_mode_reports_configuration_without_network(monkeypatch, key, mode):
    monkeypatch.setenv("LLM_API_KEY", key)
    monkeypatch.setattr(agents.httpx, "post", lambda *_args, **_kwargs: pytest.fail("Unexpected provider call"))
    assert agents.chat_mode() == mode
