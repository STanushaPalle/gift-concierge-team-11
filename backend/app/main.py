import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from . import db
from .config import USE_QUALITY, WEIGHTS
from .quality import catalog_quality_prior
from .schemas import (
    ChatRequest,
    ChatResponse,
    Consent,
    ConsentUpdate,
    GiftMessageRequest,
    GiftMessageResponse,
    RecommendationRequest,
    RecommendationResponse,
    RecipientWrite,
    RecipientWriteResult,
    canonicalize,
)
from .service import database_path, open_db, run_recommendations

app = FastAPI(title="Gift Concierge API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/config")
def config():
    from .agents import chat_mode

    prior = None
    if Path(database_path()).exists():
        connection = db.connect()
        try:
            prior = catalog_quality_prior(connection)
        except sqlite3.OperationalError:
            prior = None
        finally:
            connection.close()
    return {
        "chat_mode": chat_mode(),
        "use_quality": USE_QUALITY,
        "weights": WEIGHTS,
        "database_path": database_path(),
        "quality_prior": prior,
    }


@app.get("/categories")
def categories():
    connection = open_db()
    try:
        return {"categories": db.list_categories(connection)}
    finally:
        connection.close()


@app.get("/interest-tags")
def interest_tags():
    connection = open_db()
    try:
        return {"interest_tags": db.list_interest_tags(connection)}
    finally:
        connection.close()


@app.post("/recommendations", response_model=RecommendationResponse)
def recommendations(body: RecommendationRequest):
    return run_recommendations(body)


@app.get("/users/{user_id}/consent", response_model=Consent)
def read_consent(user_id: str):
    connection = open_db()
    try:
        return db.get_consent(connection, user_id)
    finally:
        connection.close()


@app.put("/users/{user_id}/consent", response_model=Consent)
def write_consent(user_id: str, body: ConsentUpdate):
    connection = open_db()
    try:
        return db.put_consent(connection, user_id, body.save_preferences, body.share_location)
    finally:
        connection.close()


@app.delete("/users/{user_id}", status_code=204)
def remove_user(user_id: str):
    connection = open_db()
    try:
        try:
            db.delete_user(connection, user_id)
        except db.NotFound:
            raise HTTPException(status_code=404, detail="user not found")
    finally:
        connection.close()
    return Response(status_code=204)


@app.get("/users/{user_id}/recipients")
def read_recipients(user_id: str):
    connection = open_db()
    try:
        return {"recipients": [item.model_dump() for item in db.list_recipients(connection, user_id)]}
    finally:
        connection.close()


def _store_lists(connection, body: RecipientWrite):
    interests, ignored_interests = canonicalize(body.interests, db.tag_index(connection))
    categories, ignored_categories = canonicalize(body.exclude_categories, db.category_index(connection))
    stored = body.model_copy(update={"interests": interests, "exclude_categories": categories})
    return stored, ignored_interests, ignored_categories


@app.post("/users/{user_id}/recipients", response_model=RecipientWriteResult)
def add_recipient(user_id: str, body: RecipientWrite):
    connection = open_db()
    try:
        stored, ignored_interests, ignored_categories = _store_lists(connection, body)
        try:
            recipient = db.create_recipient(connection, user_id, stored)
        except db.ConsentRequired:
            raise HTTPException(
                status_code=409,
                detail="Turn on save_preferences before saving a recipient.",
            )
        return RecipientWriteResult(
            recipient=recipient,
            ignored_interests=ignored_interests,
            ignored_categories=ignored_categories,
        )
    finally:
        connection.close()


@app.get("/recipients/{recipient_id}")
def read_recipient(recipient_id: str):
    connection = open_db()
    try:
        try:
            return db.get_recipient(connection, recipient_id)
        except db.NotFound:
            raise HTTPException(status_code=404, detail="recipient not found")
    finally:
        connection.close()


@app.put("/recipients/{recipient_id}", response_model=RecipientWriteResult)
def change_recipient(recipient_id: str, body: RecipientWrite):
    connection = open_db()
    try:
        stored, ignored_interests, ignored_categories = _store_lists(connection, body)
        try:
            recipient = db.update_recipient(connection, recipient_id, stored)
        except db.NotFound:
            raise HTTPException(status_code=404, detail="recipient not found")
        except db.ConsentRequired:
            raise HTTPException(
                status_code=409,
                detail="Turn on save_preferences before saving a recipient.",
            )
        return RecipientWriteResult(
            recipient=recipient,
            ignored_interests=ignored_interests,
            ignored_categories=ignored_categories,
        )
    finally:
        connection.close()


@app.delete("/recipients/{recipient_id}", status_code=204)
def remove_recipient(recipient_id: str):
    connection = open_db()
    try:
        try:
            db.delete_recipient(connection, recipient_id)
        except db.NotFound:
            raise HTTPException(status_code=404, detail="recipient not found")
    finally:
        connection.close()
    return Response(status_code=204)


@app.post("/chat")
def chat(body: ChatRequest):
    try:
        from app.agents import copilot_turn

        raw = copilot_turn(body.model_dump())
    except NotImplementedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    try:
        return ChatResponse.model_validate(raw).model_dump()
    except ValidationError as exc:
        raise HTTPException(status_code=502, detail="copilot_turn returned an unexpected payload") from exc


@app.post("/gift-messages", response_model=GiftMessageResponse)
def gift_messages(body: GiftMessageRequest):
    connection = open_db()
    try:
        try:
            name = db.product_name(connection, body.product_id, body.product_category)
        except db.NotFound:
            raise HTTPException(status_code=404, detail="product not found")
        payload = body.model_dump()
        payload["product_name"] = name
        try:
            from app.agents import draft_gift_message

            message = draft_gift_message(payload)
        except NotImplementedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if not isinstance(message, str) or not message.strip():
            raise HTTPException(status_code=502, detail="draft_gift_message must return a non-empty string")
        return GiftMessageResponse(message=message.strip(), product_name=name)
    finally:
        connection.close()
