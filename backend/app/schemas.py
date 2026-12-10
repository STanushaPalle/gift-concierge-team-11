"""Frozen API shapes. Field names here match docs/ai_integration_instructions.md."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


def _blank_to_none(value):
    if isinstance(value, str) and not value.strip():
        return None
    return value


def clean_str_list(values: list[str] | None) -> list[str]:
    kept, seen = [], set()
    for value in values or []:
        text = str(value).strip()
        if not text:
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        kept.append(text)
    return kept


def canonicalize(values: list[str], index: dict[str, str]) -> tuple[list[str], list[str]]:
    """Map values onto catalog spelling. An empty index means the catalog is not loaded, so keep the text."""
    cleaned = clean_str_list(values)
    if not index:
        return cleaned, []
    kept, ignored = [], []
    for text in cleaned:
        canonical = index.get(text.lower())
        if canonical is None:
            ignored.append(text)
        elif canonical.lower() not in {item.lower() for item in kept}:
            kept.append(canonical)
    return kept, ignored


def clean_zip(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    if text.endswith(".0"):
        text = text[:-2]
    digits = "".join(ch for ch in text if ch.isdigit())
    return digits[:5] if digits else None


class RankingRequest(BaseModel):
    occasion: str | None = None
    interests: list[str] = Field(default_factory=list)
    budget_min: float | None = None
    budget_max: float | None = None
    delivery_zip_code: str | None = None
    desired_arrival_date: str | None = None
    exclude_keywords: list[str] = Field(default_factory=list)
    exclude_categories: list[str] = Field(default_factory=list)


class RecommendationRequest(RankingRequest):
    relationship: str | None = None
    age_range: str | None = None
    recipient_id: str | None = None
    user_id: str | None = None
    save_preferences: bool = False

    @field_validator(
        "occasion",
        "delivery_zip_code",
        "desired_arrival_date",
        "relationship",
        "age_range",
        "recipient_id",
        "user_id",
        mode="before",
    )
    @classmethod
    def empty_string_is_null(cls, value):
        return _blank_to_none(value)

    @field_validator("desired_arrival_date")
    @classmethod
    def iso_date(cls, value: str | None):
        if value is None:
            return None
        try:
            datetime.strptime(value.strip(), "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("desired_arrival_date must be YYYY-MM-DD") from exc
        return value.strip()

    @model_validator(mode="after")
    def budget_order(self):
        if self.budget_min is not None and self.budget_max is not None and self.budget_min > self.budget_max:
            raise ValueError("budget_min cannot be greater than budget_max")
        return self


class VariantOption(BaseModel):
    option_type: str
    option_value: str
    linked_item_id: int | None = None
    linked_item_url: str | None = None


class ScoreBreakdown(BaseModel):
    preference: float | None = None
    trend: float | None = None
    quality: float | None = None
    final: float | None = None


class ProductResult(BaseModel):
    product_id: int
    product_category: str
    product_name: str
    price: float | None = None
    url: str | None = None
    image_url: str | None = None
    availability: str
    customer_rating: float | None = None
    review_count: int = 0
    estimated_delivery_days: int | None = None
    is_giftable: bool
    trend_topic: str | None = None
    variant_options: list[VariantOption] = Field(default_factory=list)
    scores: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    reason: str = ""
    matched_interests: list[str] = Field(default_factory=list)
    matched_occasion_keywords: list[str] = Field(default_factory=list)
    trend_growth_pct: float | None = None
    budget_excess: float | None = None


class RecommendationResponse(BaseModel):
    results: list[ProductResult]
    budget_expanded: bool = False
    ignored_interests: list[str] = Field(default_factory=list)
    ignored_categories: list[str] = Field(default_factory=list)
    ranking_request: RankingRequest


class Consent(BaseModel):
    user_id: str
    save_preferences: bool = False
    share_location: bool = False


class ConsentUpdate(BaseModel):
    save_preferences: bool
    share_location: bool = False


class PreviousGift(BaseModel):
    product_name: str
    occasion: str | None = None
    given_year: int | None = None

    @field_validator("product_name")
    @classmethod
    def name_required(cls, value: str):
        text = value.strip()
        if not text:
            raise ValueError("product_name is required")
        return text

    @field_validator("occasion", mode="before")
    @classmethod
    def empty_occasion(cls, value):
        return _blank_to_none(value)


class PreviousGiftRead(PreviousGift):
    gift_id: int


class RecipientWrite(BaseModel):
    display_name: str
    relationship: str | None = None
    age_range: str | None = None
    interests: list[str] = Field(default_factory=list)
    exclude_categories: list[str] = Field(default_factory=list)
    previous_gifts: list[PreviousGift] = Field(default_factory=list)

    @field_validator("display_name")
    @classmethod
    def display_name_required(cls, value: str):
        text = value.strip()
        if not text:
            raise ValueError("display_name is required")
        return text

    @field_validator("relationship", "age_range", mode="before")
    @classmethod
    def empty_optional(cls, value):
        return _blank_to_none(value)


class Recipient(BaseModel):
    recipient_id: str
    user_id: str
    display_name: str
    relationship: str | None = None
    age_range: str | None = None
    interests: list[str] = Field(default_factory=list)
    exclude_categories: list[str] = Field(default_factory=list)
    previous_gifts: list[PreviousGiftRead] = Field(default_factory=list)


class RecipientWriteResult(BaseModel):
    recipient: Recipient
    ignored_interests: list[str] = Field(default_factory=list)
    ignored_categories: list[str] = Field(default_factory=list)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    request: RecommendationRequest
    user_id: str | None = None


class ChatResponse(BaseModel):
    assistant_message: str
    request: RecommendationRequest
    results: RecommendationResponse | None = None


class GiftMessageRequest(BaseModel):
    recipient_name: str | None = None
    relationship: str | None = None
    occasion: str | None = None
    product_id: int
    product_category: str
    tone: str | None = None

    @field_validator("recipient_name", "relationship", "occasion", "tone", mode="before")
    @classmethod
    def empty_optional(cls, value):
        return _blank_to_none(value)


class GiftMessageResponse(BaseModel):
    message: str
    product_name: str


def build_ranking_request(body: RecommendationRequest, tag_index: dict[str, str], category_index: dict[str, str]):
    interests, ignored_interests = canonicalize(body.interests, tag_index)
    categories, ignored_categories = canonicalize(body.exclude_categories, category_index)
    ranking = RankingRequest(
        occasion=None if body.occasion is None else body.occasion.strip(),
        interests=interests,
        budget_min=body.budget_min,
        budget_max=body.budget_max,
        delivery_zip_code=clean_zip(body.delivery_zip_code),
        desired_arrival_date=body.desired_arrival_date,
        exclude_keywords=clean_str_list(body.exclude_keywords),
        exclude_categories=categories,
    )
    return ranking, ignored_interests, ignored_categories
