-- ============================================================
-- InfluenceIQ — SQL Schema & Stored-Procedure Equivalents
-- Database: SQLite 3.x  (swap to MySQL/PostgreSQL with minor edits)
-- Converted from: db_integration.html
-- ============================================================

-- ── TABLE 1: influencers ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS influencers (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    username         TEXT    NOT NULL UNIQUE,
    full_name        TEXT    NOT NULL,
    followers_count  INTEGER NOT NULL DEFAULT 0,
    following_count  INTEGER NOT NULL DEFAULT 0,
    category         TEXT,
    bio              TEXT,
    verified         INTEGER NOT NULL DEFAULT 0,   -- 0=false, 1=true
    profile_pic_url  TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 2: posts ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS posts (
    id               TEXT    PRIMARY KEY,          -- e.g. "post_cristiano_0001"
    influencer_id    INTEGER NOT NULL
                     REFERENCES influencers(id) ON DELETE CASCADE,
    post_type        TEXT    NOT NULL DEFAULT 'IMAGE',  -- IMAGE|VIDEO|REEL|CAROUSEL
    timestamp        TEXT    NOT NULL,
    likes            INTEGER NOT NULL DEFAULT 0,
    comments         INTEGER NOT NULL DEFAULT 0,
    reach            INTEGER NOT NULL DEFAULT 0,
    impressions      INTEGER NOT NULL DEFAULT 0,
    saved            INTEGER NOT NULL DEFAULT 0,
    shares           INTEGER NOT NULL DEFAULT 0,
    engagement_rate  REAL    NOT NULL DEFAULT 0.0,
    caption          TEXT,
    fetched_at       TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 3: metrics_kpi ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS metrics_kpi (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id         INTEGER NOT NULL
                          REFERENCES influencers(id) ON DELETE CASCADE,
    avg_engagement_rate   REAL,
    virality_coeff        REAL,
    reach_rate            REAL,
    save_rate             REAL,
    comment_rate          REAL,
    consistency_score     REAL,
    best_post_type        TEXT,
    posts_per_month       REAL,
    computed_at           TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 4: sentiment_results ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS sentiment_results (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id    INTEGER NOT NULL
                     REFERENCES influencers(id) ON DELETE CASCADE,
    positive_pct     REAL,
    negative_pct     REAL,
    neutral_pct      REAL,
    compound_score   REAL,    -- VADER range: -1.0 to +1.0
    joy              REAL,
    love             REAL,
    admiration       REAL,
    excitement       REAL,
    anger            REAL,
    sadness          REAL,
    fear             REAL,
    surprise         REAL,
    computed_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 5: authenticity_scores ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS authenticity_scores (
    id                        INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id             INTEGER NOT NULL
                              REFERENCES influencers(id) ON DELETE CASCADE,
    overall_score             REAL,
    real_followers_pct        REAL,
    fake_followers_pct        REAL,
    bot_followers_pct         REAL,
    suspicious_accounts_pct   REAL,
    quality_followers_pct     REAL,
    -- bot signal sub-scores (0–100)
    comment_velocity          REAL,
    generic_comments_ratio    REAL,
    follower_engagement_gap   REAL,
    ghost_followers_ratio     REAL,
    age_anomaly_score         REAL,
    emoji_spam_ratio          REAL,
    computed_at               TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 6: impact_scores ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS impact_scores (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id       INTEGER NOT NULL
                        REFERENCES influencers(id) ON DELETE CASCADE,
    composite_score     REAL    NOT NULL,
    tier                TEXT    NOT NULL,   -- Elite|Strong|Moderate|Developing
    percentile          REAL,
    -- dimension scores (0–100 each)
    dim_engagement      REAL,
    dim_sentiment       REAL,
    dim_reach           REAL,
    dim_authenticity    REAL,
    dim_consistency     REAL,
    dim_virality        REAL,
    -- formula weights
    w_engagement        REAL    DEFAULT 0.30,
    w_sentiment         REAL    DEFAULT 0.20,
    w_reach             REAL    DEFAULT 0.20,
    w_authenticity      REAL    DEFAULT 0.15,
    w_consistency       REAL    DEFAULT 0.10,
    w_virality          REAL    DEFAULT 0.05,
    computed_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ── TABLE 7: score_history ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS score_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id INTEGER NOT NULL
                  REFERENCES influencers(id) ON DELETE CASCADE,
    month         TEXT    NOT NULL,   -- "YYYY-MM"
    score         REAL    NOT NULL
);

-- ── TABLE 8: sentiment_trend ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sentiment_trend (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    influencer_id INTEGER NOT NULL
                  REFERENCES influencers(id) ON DELETE CASCADE,
    month         TEXT    NOT NULL,
    positive      REAL,
    negative      REAL,
    neutral       REAL
);

-- ── INDEXES ──────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_posts_influencer ON posts(influencer_id);
CREATE INDEX IF NOT EXISTS idx_posts_timestamp  ON posts(timestamp);
CREATE INDEX IF NOT EXISTS idx_impact_score     ON impact_scores(composite_score DESC);
CREATE INDEX IF NOT EXISTS idx_history_inf      ON score_history(influencer_id);
CREATE INDEX IF NOT EXISTS idx_sent_trend_inf   ON sentiment_trend(influencer_id);

-- ============================================================
-- SAMPLE QUERIES (equivalent to stored procedures)
-- ============================================================

-- sp_get_influencer_dashboard: full JOIN for one username
-- SELECT
--     i.username, i.full_name, i.followers_count, i.category, i.verified,
--     k.avg_engagement_rate, k.virality_coeff, k.reach_rate,
--     s.positive_pct, s.negative_pct, s.compound_score,
--     a.overall_score AS auth_score, a.fake_followers_pct,
--     im.composite_score, im.tier, im.percentile
-- FROM influencers i
-- LEFT JOIN metrics_kpi k      ON k.influencer_id = i.id
-- LEFT JOIN sentiment_results s ON s.influencer_id = i.id
-- LEFT JOIN authenticity_scores a ON a.influencer_id = i.id
-- LEFT JOIN impact_scores im   ON im.influencer_id = i.id
-- WHERE i.username = :username
-- ORDER BY k.computed_at DESC, s.computed_at DESC,
--          a.computed_at DESC, im.computed_at DESC
-- LIMIT 1;

-- sp_top_influencers_by_score: leaderboard
-- SELECT i.username, i.full_name, i.followers_count,
--        im.composite_score, im.tier
-- FROM influencers i
-- JOIN impact_scores im ON im.influencer_id = i.id
-- ORDER BY im.composite_score DESC
-- LIMIT 10;

-- sp_compute_impact_score (formula):
-- ImpactScore = 0.30*Engagement + 0.20*Sentiment + 0.20*Reach
--             + 0.15*Authenticity + 0.10*Consistency + 0.05*Virality
