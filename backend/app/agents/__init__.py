"""Yikai owns this module. Implement the three functions. Do not change the signatures.

The request and result shapes are in docs/ai_integration_instructions.md.
explain_results may change only the reason text, and only from matched_interests
and matched_occasion_keywords. copilot_turn returns the chat reply plus the
updated form request. draft_gift_message returns the message string.
"""


def explain_results(request: dict, results: list[dict]) -> list[dict]:
    raise NotImplementedError(
        "explain_results is not implemented yet. Yikai owns backend/app/agents/."
    )


def copilot_turn(payload: dict) -> dict:
    raise NotImplementedError(
        "copilot_turn is not implemented yet. Yikai owns backend/app/agents/."
    )


def draft_gift_message(payload: dict) -> str:
    raise NotImplementedError(
        "draft_gift_message is not implemented yet. Yikai owns backend/app/agents/."
    )
