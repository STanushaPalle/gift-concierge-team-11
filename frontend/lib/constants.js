// Shared constants and helpers.

export function emptyRequest() {
  return {
    occasion: null,
    interests: [],
    budget_min: null,
    budget_max: null,
    delivery_zip_code: null,
    desired_arrival_date: null,
    exclude_keywords: [],
    exclude_categories: [],
    relationship: null,
    age_range: null,
    recipient_id: null,
    user_id: "demo",
    save_preferences: false,
  };
}

// Occasion is free-text keyword context for ranking (see contract example "Birthday").
export const OCCASIONS = [
  "Birthday",
  "Christmas",
  "Father's Day",
  "Mother's Day",
  "Valentine's Day",
  "Holiday",
  "Other",
];

// relationship + age_range are context only (not used for filtering/scoring).
export const RELATIONSHIPS = ["Dad", "Mom", "Brother", "Sister", "Partner", "Friend", "Colleague", "Other"];
export const AGE_RANGES = ["0-12", "13-17", "18-24", "25-34", "35-49", "50-64", "65+"];

// Friendly labels for common catalog interest tags (only shown if the tag
// actually exists in GET /interest-tags).
export const FEATURED_TAG_LABELS = {
  gaming: "Gaming",
  technology: "Tech",
  cooking: "Cooking",
  food: "Food & Snacks",
  music: "Music",
  "home decor": "Home Decor",
  wellness: "Wellness",
  fashion: "Fashion",
  makeup: "Beauty",
  movies: "Movies",
  "baby care": "Baby",
  fragrance: "Fragrance",
};

export const TRENDING = [
  { badge: "Trending", cls: "t-trending", emoji: "🧣", name: "Cozy holiday gifts", seed: { occasion: "Holiday", interests: ["home decor"] } },
  { badge: "Popular", cls: "t-popular", emoji: "🎧", name: "Tech under $50", seed: { interests: ["technology"], budget_max: 50 } },
  { badge: "On the rise", cls: "t-rise", emoji: "🏈", name: "Game day favorites", seed: { interests: ["home entertainment"] } },
];

export function titleCase(s) {
  return String(s || "").replace(/\b\w/g, (c) => c.toUpperCase());
}

const CAT_EMOJI = {
  "Holiday Shop": "🎄",
  Grocery: "🛒",
  "Clothing, Shoes & Accessories": "👕",
  Baby: "🍼",
  "Pharmacy, Health & Wellness": "💊",
  "Home, Garden & Tools": "🏡",
  Electronics: "🔌",
  "Gaming & Movies": "🎮",
  "Personal Care": "🧴",
  Beauty: "💄",
};
const TAG_EMOJI = {
  gaming: "🎮", nintendo: "🎮", music: "🎧", cooking: "🍳",
  food: "🍫", "home decor": "🛋️", technology: "📱", fashion: "👗",
  makeup: "💄", skincare: "🧴", fragrance: "🌸", "baby care": "🍼",
  wellness: "🧘", "bath and body": "🛁", movies: "🎬", relaxation: "🕯️",
};
export function emojiFor(category, matchedInterests) {
  for (const t of matchedInterests || []) {
    const key = String(t).toLowerCase();
    if (TAG_EMOJI[key]) return TAG_EMOJI[key];
  }
  return CAT_EMOJI[category] || "🎁";
}
