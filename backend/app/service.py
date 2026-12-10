"""Recommendation pipeline shared by the HTTP route and Yikai's copilot."""
from fastapi import HTTPException

from . import db
from .images import attach_image_urls
from .schemas import RecommendationRequest, RecommendationResponse, build_ranking_request


def database_path() -> str:
    from .config import DATABASE_PATH

    return DATABASE_PATH


def open_db():
    try:
        return db.connect()
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail=f"Database not found at {database_path()}. From the repo root run: py backend\\scripts\\load_data.py",
        )


def run_recommendations(body: RecommendationRequest) -> RecommendationResponse:
    connection = open_db()
    try:
        ranking, ignored_interests, ignored_categories = build_ranking_request(
            body, db.tag_index(connection), db.category_index(connection)
        )
        try:
            from app.ranking import recommend_gifts

            raw = recommend_gifts(ranking.model_dump(), database_path())
        except NotImplementedError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if not isinstance(raw, dict):
            raise HTTPException(status_code=502, detail="recommend_gifts must return a dict")
        try:
            results = db.hydrate_results(connection, raw.get("results", []))
        except ValueError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        try:
            from app.agents import explain_results

            results = db.apply_explanations(results, explain_results(ranking.model_dump(), results))
        except NotImplementedError:
            pass
        results = attach_image_urls(results)
        try:
            db.remember_search(connection, body, ranking.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except db.NotFound:
            raise HTTPException(status_code=404, detail="recipient_id was not found for this user_id")
        return RecommendationResponse(
            results=results,
            budget_expanded=bool(raw.get("budget_expanded")),
            ignored_interests=ignored_interests,
            ignored_categories=ignored_categories,
            ranking_request=ranking,
        )
    finally:
        connection.close()
