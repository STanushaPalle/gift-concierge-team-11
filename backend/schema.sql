PRAGMA foreign_keys = ON;

-- ===== Catalog: follows the Data and Model Spec (key = product_id + product_category) =====
CREATE TABLE products (
    product_id              INTEGER NOT NULL,
    product_category        TEXT    NOT NULL,
    product_name            TEXT    NOT NULL,
    price                   REAL,
    url                     TEXT,
    availability            TEXT    NOT NULL CHECK (availability IN ('in_stock','out_of_stock','buy_in_store','unknown')),
    customer_rating         REAL,                 -- NULL when rating and review_count are both 0
    review_count            INTEGER DEFAULT 0,
    interest_tags           TEXT,                 -- JSON array, e.g. ["matching family outfits","fashion"]
    trend_topic             TEXT,
    delivery_zip_code       TEXT,                 -- simulated, 94704 only in the sample data
    estimated_delivery_days INTEGER,              -- NULL when unknown (35 rows in the sample)
    retrieved_at            TEXT,
    is_giftable             INTEGER NOT NULL DEFAULT 1 CHECK (is_giftable IN (0,1)),  -- FALSE for groceries etc.
    PRIMARY KEY (product_id, product_category)
);

CREATE TABLE product_interest_tags (            -- one row per tag, for fast interest matching
    product_id       INTEGER NOT NULL,
    product_category TEXT    NOT NULL,
    tag              TEXT    NOT NULL,
    PRIMARY KEY (product_id, product_category, tag),
    FOREIGN KEY (product_id, product_category) REFERENCES products(product_id, product_category) ON DELETE CASCADE
);

CREATE TABLE product_variant_options (         -- option values only (color, size...); no price, stock or delivery
    option_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       INTEGER NOT NULL,
    product_category TEXT    NOT NULL,
    option_type      TEXT    NOT NULL,
    option_value     TEXT    NOT NULL,
    linked_item_id   INTEGER,
    linked_item_url  TEXT,
    FOREIGN KEY (product_id, product_category) REFERENCES products(product_id, product_category) ON DELETE CASCADE
);

CREATE TABLE trend_scores (                     -- precomputed offline by the Data team, one row per product
    product_id       INTEGER NOT NULL,
    product_category TEXT    NOT NULL,
    period_start     TEXT,
    period_end       TEXT,
    s_score          REAL,
    trend_rank       INTEGER,
    growth_pct       REAL,                          -- 28-day Google Trends search-interest change for the topic (% ); may be NULL
    PRIMARY KEY (product_id, product_category),
    FOREIGN KEY (product_id, product_category) REFERENCES products(product_id, product_category) ON DELETE CASCADE
);

-- ===== Users, consent, recipients (opt-in; deletable) =====
CREATE TABLE users (
    user_id    TEXT PRIMARY KEY,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE consent_settings (
    user_id          TEXT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    save_preferences INTEGER NOT NULL DEFAULT 0,
    share_location   INTEGER NOT NULL DEFAULT 0,
    updated_at       TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE recipients (
    recipient_id TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    display_name TEXT NOT NULL,
    relationship TEXT,
    age_range    TEXT,
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE recipient_interests (
    recipient_id TEXT NOT NULL REFERENCES recipients(recipient_id) ON DELETE CASCADE,
    tag          TEXT NOT NULL,
    PRIMARY KEY (recipient_id, tag)
);

CREATE TABLE recipient_excluded_categories (
    recipient_id TEXT NOT NULL REFERENCES recipients(recipient_id) ON DELETE CASCADE,
    category     TEXT NOT NULL,
    PRIMARY KEY (recipient_id, category)
);

CREATE TABLE previous_gifts (                   -- customer-entered only; matches the spec's keyword exclusion
    gift_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_id TEXT NOT NULL REFERENCES recipients(recipient_id) ON DELETE CASCADE,
    product_name TEXT NOT NULL,                 -- becomes an exclusion keyword
    occasion     TEXT,
    given_year   INTEGER
);

CREATE TABLE search_sessions (                  -- saved only with consent
    session_id   TEXT PRIMARY KEY,
    user_id      TEXT REFERENCES users(user_id) ON DELETE CASCADE,
    request_json TEXT NOT NULL,
    saved        INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    expires_at   TEXT
);

CREATE INDEX idx_products_category ON products(product_category);
CREATE INDEX idx_products_filter   ON products(availability, is_giftable, price);
CREATE INDEX idx_tags_tag          ON product_interest_tags(tag);
CREATE INDEX idx_variants_product  ON product_variant_options(product_id, product_category);
CREATE INDEX idx_recipients_user   ON recipients(user_id);
