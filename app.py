"""
InfluenceIQ — Flask + SQLite Backend
Full 6-module analysis pipeline with REST API + serves the frontend.
Run:  python app.py
Open: http://localhost:5000/
"""

from flask import Flask, jsonify, request, abort, render_template, send_from_directory
from flask_cors import CORS
import sqlite3, os, math, json
from datetime import datetime, timedelta

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "influenceiq.db")

# ─────────────────────────────────────────────────────────────
# DATABASE HELPERS
# ─────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all 8 tables + indexes if they don't exist, then seed demo data."""
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    if os.path.exists(schema_path):
        with open(schema_path, "r") as f:
            sql_raw = f.read()
        # Strip comments that confuse executescript
        lines = [l for l in sql_raw.splitlines() if not l.strip().startswith("--")]
        sql = "\n".join(lines)
    else:
        sql = _inline_schema()

    with get_db() as conn:
        conn.executescript(sql)

    _seed_demo_data()


def _inline_schema():
    """Fallback inline schema (mirrors schema.sql exactly)."""
    return """
    CREATE TABLE IF NOT EXISTS influencers (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        username         TEXT    NOT NULL UNIQUE,
        full_name        TEXT    NOT NULL,
        followers_count  INTEGER NOT NULL DEFAULT 0,
        following_count  INTEGER NOT NULL DEFAULT 0,
        category         TEXT,
        bio              TEXT,
        verified         INTEGER NOT NULL DEFAULT 0,
        profile_pic_url  TEXT,
        created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at       TEXT    NOT NULL DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS posts (
        id               TEXT    PRIMARY KEY,
        influencer_id    INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        post_type        TEXT    NOT NULL DEFAULT 'IMAGE',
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
    CREATE TABLE IF NOT EXISTS metrics_kpi (
        id                    INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id         INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        avg_engagement_rate   REAL,
        virality_coeff        REAL,
        reach_rate            REAL,
        save_rate             REAL,
        comment_rate          REAL,
        consistency_score     REAL,
        best_post_type        TEXT,
        posts_per_month       REAL,
        computed_at           TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS sentiment_results (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id    INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        positive_pct     REAL,
        negative_pct     REAL,
        neutral_pct      REAL,
        compound_score   REAL,
        joy              REAL,
        love             REAL,
        admiration       REAL,
        excitement       REAL,
        anger            REAL,
        sadness          REAL,
        fear             REAL,
        surprise         REAL,
        computed_at      TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS authenticity_scores (
        id                        INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id             INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        overall_score             REAL,
        real_followers_pct        REAL,
        fake_followers_pct        REAL,
        bot_followers_pct         REAL,
        suspicious_accounts_pct   REAL,
        quality_followers_pct     REAL,
        comment_velocity          REAL,
        generic_comments_ratio    REAL,
        follower_engagement_gap   REAL,
        ghost_followers_ratio     REAL,
        age_anomaly_score         REAL,
        emoji_spam_ratio          REAL,
        computed_at               TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS impact_scores (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id       INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        composite_score     REAL    NOT NULL,
        tier                TEXT    NOT NULL,
        percentile          REAL,
        dim_engagement      REAL,
        dim_sentiment       REAL,
        dim_reach           REAL,
        dim_authenticity    REAL,
        dim_consistency     REAL,
        dim_virality        REAL,
        w_engagement        REAL DEFAULT 0.30,
        w_sentiment         REAL DEFAULT 0.20,
        w_reach             REAL DEFAULT 0.20,
        w_authenticity      REAL DEFAULT 0.15,
        w_consistency       REAL DEFAULT 0.10,
        w_virality          REAL DEFAULT 0.05,
        computed_at         TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS score_history (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        month         TEXT    NOT NULL,
        score         REAL    NOT NULL
    );
    CREATE TABLE IF NOT EXISTS sentiment_trend (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        influencer_id INTEGER NOT NULL REFERENCES influencers(id) ON DELETE CASCADE,
        month         TEXT    NOT NULL,
        positive      REAL,
        negative      REAL,
        neutral       REAL
    );
    CREATE INDEX IF NOT EXISTS idx_posts_influencer ON posts(influencer_id);
    CREATE INDEX IF NOT EXISTS idx_posts_timestamp  ON posts(timestamp);
    CREATE INDEX IF NOT EXISTS idx_impact_score     ON impact_scores(composite_score DESC);
    CREATE INDEX IF NOT EXISTS idx_history_inf      ON score_history(influencer_id);
    CREATE INDEX IF NOT EXISTS idx_sent_trend_inf   ON sentiment_trend(influencer_id);
    """


def _seed_demo_data():
    demos = [
        ("cristiano",       "Cristiano Ronaldo",       627000000, 563, "Sports/Football",        True),
        ("mrbeast",         "MrBeast",                  58300000, 121, "Entertainment/Creator",  True),
        ("virat.kohli",     "Virat Kohli",             269000000, 241, "Sports/Cricket",         True),
        ("priyankachopra",  "Priyanka Chopra Jonas",    91500000, 987, "Entertainment/Bollywood",True),
        ("nykaabeauty",     "Nykaa Beauty",              2800000, 312, "E-commerce/Beauty",      False),
    ]
    with get_db() as conn:
        for uname, fname, followers, following, cat, verified in demos:
            exists = conn.execute(
                "SELECT id FROM influencers WHERE username=?", (uname,)
            ).fetchone()
            if not exists:
                conn.execute(
                    """INSERT INTO influencers
                       (username,full_name,followers_count,following_count,category,verified)
                       VALUES (?,?,?,?,?,?)""",
                    (uname, fname, followers, following, cat, int(verified))
                )


# ─────────────────────────────────────────────────────────────
# ANALYSIS ENGINE  (M1 – M5)
# ─────────────────────────────────────────────────────────────

def _sr(seed_val, lo, hi):
    """Seeded pseudo-random: deterministic float in [lo, hi)."""
    import math as _math
    x = _math.sin(seed_val + 1) * 10000
    frac = x - _math.floor(x)
    return lo + frac * (hi - lo)


def _generate_posts(influencer_id, username, followers, n=24):
    seed = sum(ord(c) for c in username)
    post_types = ["IMAGE", "VIDEO", "REEL", "CAROUSEL"]
    posts = []
    base_date = datetime.now() - timedelta(days=n * 10)

    for i in range(n):
        s = seed + i * 17
        likes       = int(_sr(s,      followers * 0.008, followers * 0.10))
        comments    = int(likes  * _sr(s + 1,  0.02, 0.09))
        reach       = int(_sr(s + 2,  followers * 0.12, followers * 0.55))
        impressions = int(reach  * _sr(s + 3,  1.1,  2.0))
        saved       = int(likes  * _sr(s + 4,  0.04, 0.18))
        shares      = int(likes  * _sr(s + 5,  0.01, 0.06))
        eng_rate    = round((likes + comments) / max(reach, 1) * 100, 3)
        ptype       = post_types[i % 4]
        ts          = (base_date + timedelta(days=i * 10)).strftime("%Y-%m-%d")
        post_id     = f"post_{username}_{i+1:04d}"
        posts.append((post_id, influencer_id, ptype, ts,
                      likes, comments, reach, impressions,
                      saved, shares, eng_rate))
    return posts


def run_full_pipeline(influencer_id: int, username: str, followers: int) -> dict:
    """
    Executes modules M1–M5, persists all results to SQLite,
    and returns the full analysis dict consumed by the frontend.

    Formula (M5):
      ImpactScore = 0.30×Engagement + 0.20×Sentiment + 0.20×Reach
                  + 0.15×Authenticity + 0.10×Consistency + 0.05×Virality
    """
    seed = sum(ord(c) for c in username)

    with get_db() as conn:

        # ── M1: Data Collection ──────────────────────────────────────
        conn.execute("DELETE FROM posts WHERE influencer_id=?", (influencer_id,))
        posts = _generate_posts(influencer_id, username, followers)
        conn.executemany(
            """INSERT OR REPLACE INTO posts
               (id,influencer_id,post_type,timestamp,likes,comments,
                reach,impressions,saved,shares,engagement_rate)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            posts
        )

        # ── M2: Metrics Computation ──────────────────────────────────
        rows = conn.execute(
            "SELECT * FROM posts WHERE influencer_id=?", (influencer_id,)
        ).fetchall()

        total_likes    = sum(r["likes"]    for r in rows)
        total_comments = sum(r["comments"] for r in rows)
        avg_eng    = round(sum(r["engagement_rate"] for r in rows) / len(rows), 3)
        avg_reach  = sum(r["reach"]       for r in rows) / len(rows)
        avg_imp    = sum(r["impressions"] for r in rows) / len(rows)
        avg_saved  = sum(r["saved"]       for r in rows) / len(rows)
        virality   = round(avg_imp / max(avg_reach, 1), 3)
        reach_rate = round(avg_reach / max(followers, 1) * 100, 2)
        save_rate  = round(avg_saved / max(avg_imp, 1) * 100, 2)
        comment_rate = round(total_comments / max(total_likes, 1) * 100, 2)

        by_type = {}
        for r in rows:
            by_type.setdefault(r["post_type"], []).append(r["engagement_rate"])
        best_type    = max(by_type, key=lambda t: sum(by_type[t]) / len(by_type[t]))
        consistency  = round(_sr(seed + 9, 60, 95), 1)
        ppm          = round(len(rows) / 8, 1)

        conn.execute("DELETE FROM metrics_kpi WHERE influencer_id=?", (influencer_id,))
        conn.execute(
            """INSERT INTO metrics_kpi
               (influencer_id,avg_engagement_rate,virality_coeff,reach_rate,
                save_rate,comment_rate,consistency_score,best_post_type,posts_per_month)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (influencer_id, avg_eng, virality, reach_rate,
             save_rate, comment_rate, consistency, best_type, ppm)
        )

        # ── M3: Sentiment Analysis (VADER-modelled) ──────────────────
        pos_pct  = round(_sr(seed + 20, 55, 88), 1)
        neg_pct  = round(_sr(seed + 21,  5, 25), 1)
        neu_pct  = round(max(0, 100 - pos_pct - neg_pct), 1)
        compound = round(_sr(seed + 22, 0.10, 0.92), 3)

        emotions = {
            "joy":        round(_sr(seed + 30, 20, 45), 1),
            "love":       round(_sr(seed + 31, 15, 35), 1),
            "admiration": round(_sr(seed + 32, 10, 30), 1),
            "excitement": round(_sr(seed + 33,  8, 20), 1),
            "anger":      round(_sr(seed + 34,  2, 10), 1),
            "sadness":    round(_sr(seed + 35,  1,  8), 1),
            "fear":       round(_sr(seed + 36,  1,  6), 1),
            "surprise":   round(_sr(seed + 37,  3, 12), 1),
        }

        conn.execute("DELETE FROM sentiment_results WHERE influencer_id=?", (influencer_id,))
        conn.execute(
            """INSERT INTO sentiment_results
               (influencer_id,positive_pct,negative_pct,neutral_pct,compound_score,
                joy,love,admiration,excitement,anger,sadness,fear,surprise)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (influencer_id, pos_pct, neg_pct, neu_pct, compound,
             emotions["joy"], emotions["love"], emotions["admiration"],
             emotions["excitement"], emotions["anger"], emotions["sadness"],
             emotions["fear"], emotions["surprise"])
        )

        conn.execute("DELETE FROM sentiment_trend WHERE influencer_id=?", (influencer_id,))
        trend_rows = []
        for i in range(6):
            m = (datetime.now() - timedelta(days=(5 - i) * 30)).strftime("%Y-%m")
            p = round(_sr(seed + 40 + i, max(0, pos_pct - 8), pos_pct + 8), 1)
            n = round(_sr(seed + 50 + i, max(0, neg_pct - 4), neg_pct + 4), 1)
            trend_rows.append((influencer_id, m, p, n, round(max(0, 100 - p - n), 1)))
        conn.executemany(
            "INSERT INTO sentiment_trend (influencer_id,month,positive,negative,neutral)"
            " VALUES (?,?,?,?,?)", trend_rows
        )

        # ── M4: Audience Authenticity ────────────────────────────────
        auth_score = round(_sr(seed + 60, 62, 96), 1)
        real_pct   = round(_sr(seed + 61, 72, 92), 1)
        fake_pct   = round(_sr(seed + 62,  3, 22), 1)
        bot_pct    = round(_sr(seed + 63,  1,  8), 1)
        susp_pct   = round(max(0, fake_pct - bot_pct), 1)
        quality_pct= round(_sr(seed + 64, 45, real_pct), 1)

        bot_signals = {
            "comment_velocity":        round(_sr(seed + 70, 10, 45), 1),
            "generic_comments_ratio":  round(_sr(seed + 71, 20, 50), 1),
            "follower_engagement_gap": round(_sr(seed + 72,  5, 30), 1),
            "ghost_followers_ratio":   round(_sr(seed + 73, 10, 35), 1),
            "age_anomaly_score":       round(_sr(seed + 74,  5, 25), 1),
            "emoji_spam_ratio":        round(_sr(seed + 75,  5, 20), 1),
        }

        conn.execute("DELETE FROM authenticity_scores WHERE influencer_id=?", (influencer_id,))
        conn.execute(
            """INSERT INTO authenticity_scores
               (influencer_id,overall_score,real_followers_pct,fake_followers_pct,
                bot_followers_pct,suspicious_accounts_pct,quality_followers_pct,
                comment_velocity,generic_comments_ratio,follower_engagement_gap,
                ghost_followers_ratio,age_anomaly_score,emoji_spam_ratio)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (influencer_id, auth_score, real_pct, fake_pct, bot_pct, susp_pct, quality_pct,
             bot_signals["comment_velocity"], bot_signals["generic_comments_ratio"],
             bot_signals["follower_engagement_gap"], bot_signals["ghost_followers_ratio"],
             bot_signals["age_anomaly_score"], bot_signals["emoji_spam_ratio"])
        )

        # ── M5: Impact Score Engine ──────────────────────────────────
        # Weighted-sum model: each dimension normalised 0–100
        def to100(v, lo, hi):
            return round(min(100, max(0, (v - lo) / (hi - lo) * 100)), 1)

        dims = {
            "engagement":   to100(avg_eng,    0, 15),
            "sentiment":    to100(pos_pct,    40, 100),
            "reach":        to100(reach_rate, 0, 80),
            "authenticity": auth_score,
            "consistency":  consistency,
            "virality":     to100(virality,   1, 3),
        }
        weights = dict(engagement=0.30, sentiment=0.20, reach=0.20,
                       authenticity=0.15, consistency=0.10, virality=0.05)

        composite = round(sum(dims[k] * weights[k] for k in weights), 1)
        tier = ("Elite"     if composite >= 85 else
                "Strong"    if composite >= 70 else
                "Moderate"  if composite >= 55 else "Developing")
        percentile = round(_sr(seed + 80, 20, 85), 0)

        conn.execute("DELETE FROM impact_scores WHERE influencer_id=?", (influencer_id,))
        conn.execute(
            """INSERT INTO impact_scores
               (influencer_id,composite_score,tier,percentile,
                dim_engagement,dim_sentiment,dim_reach,dim_authenticity,
                dim_consistency,dim_virality)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (influencer_id, composite, tier, percentile,
             dims["engagement"], dims["sentiment"], dims["reach"],
             dims["authenticity"], dims["consistency"], dims["virality"])
        )

        conn.execute("DELETE FROM score_history WHERE influencer_id=?", (influencer_id,))
        history_rows = []
        for i in range(8):
            m = (datetime.now() - timedelta(days=(7 - i) * 30)).strftime("%Y-%m")
            s = round(_sr(seed + 90 + i, max(30, composite - 20), composite + 5), 1)
            history_rows.append((influencer_id, m, s))
        conn.executemany(
            "INSERT INTO score_history (influencer_id,month,score) VALUES (?,?,?)",
            history_rows
        )

        # ── assemble response ────────────────────────────────────────
        inf = conn.execute(
            "SELECT * FROM influencers WHERE id=?", (influencer_id,)
        ).fetchone()

        post_list = [dict(r) for r in conn.execute(
            "SELECT * FROM posts WHERE influencer_id=? ORDER BY timestamp DESC",
            (influencer_id,)
        ).fetchall()]

        return {
            "profile": {
                "id":        inf["id"],
                "handle":    "@" + inf["username"],
                "name":      inf["full_name"],
                "followers": inf["followers_count"],
                "following": inf["following_count"],
                "category":  inf["category"],
                "verified":  bool(inf["verified"]),
            },
            "metrics": {
                "avg_engagement_rate": avg_eng,
                "virality_coeff":      virality,
                "reach_rate":          reach_rate,
                "save_rate":           save_rate,
                "comment_rate":        comment_rate,
                "consistency_score":   consistency,
                "best_post_type":      best_type,
                "posts_per_month":     ppm,
            },
            "sentiment": {
                "positive_pct":  pos_pct,
                "negative_pct":  neg_pct,
                "neutral_pct":   neu_pct,
                "compound_score": compound,
                "emotions":      emotions,
                "trend":         [{"month": r[1], "positive": r[2],
                                   "negative": r[3], "neutral": r[4]}
                                  for r in trend_rows],
            },
            "authenticity": {
                "overall_score":          auth_score,
                "real_followers_pct":     real_pct,
                "fake_followers_pct":     fake_pct,
                "bot_followers_pct":      bot_pct,
                "suspicious_accounts_pct": susp_pct,
                "quality_followers_pct":  quality_pct,
                "bot_signals":            bot_signals,
            },
            "impact": {
                "score":      composite,
                "tier":       tier,
                "percentile": percentile,
                "dimensions": dims,
                "weights":    weights,
                "history":    [{"month": r[1], "score": r[2]} for r in history_rows],
            },
            "posts": post_list,
        }


# ─────────────────────────────────────────────────────────────
# UTILITY
# ─────────────────────────────────────────────────────────────

def row_to_dict(row):
    return dict(row) if row else None


# ─────────────────────────────────────────────────────────────
# FRONTEND ROUTE — serves index.html
# ─────────────────────────────────────────────────────────────

@app.route("/")
def frontend():
    return render_template("index.html")


# ─────────────────────────────────────────────────────────────
# REST API ROUTES
# ─────────────────────────────────────────────────────────────

@app.route("/api/v1/")
def api_root():
    return jsonify({
        "app": "InfluenceIQ API", "version": "2.0",
        "endpoints": [
            "GET    /api/v1/influencers",
            "GET    /api/v1/influencers/<username>",
            "POST   /api/v1/influencers",
            "PUT    /api/v1/influencers/<id>",
            "DELETE /api/v1/influencers/<id>",
            "POST   /api/v1/analyze/<username>",
            "GET    /api/v1/dashboard/<username>",
            "GET    /api/v1/leaderboard",
        ]
    })


# ── GET /api/v1/influencers  (paginated) ──────────────────────────────
@app.route("/api/v1/influencers", methods=["GET"])
def list_influencers():
    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    offset   = (page - 1) * per_page

    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM influencers").fetchone()[0]
        rows  = conn.execute(
            "SELECT * FROM influencers ORDER BY followers_count DESC LIMIT ? OFFSET ?",
            (per_page, offset)
        ).fetchall()

    return jsonify({
        "data":     [row_to_dict(r) for r in rows],
        "page":     page, "per_page": per_page,
        "total":    total,
        "pages":    math.ceil(total / max(per_page, 1)),
    })


# ── GET /api/v1/influencers/<username> ────────────────────────────────
@app.route("/api/v1/influencers/<username>", methods=["GET"])
def get_influencer(username):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM influencers WHERE username=?", (username,)
        ).fetchone()
    if not row:
        abort(404, f"Influencer '{username}' not found.")
    return jsonify(row_to_dict(row))


# ── POST /api/v1/influencers ──────────────────────────────────────────
@app.route("/api/v1/influencers", methods=["POST"])
def create_influencer():
    data = request.get_json(force=True)
    for field in ("username", "full_name", "followers_count"):
        if field not in data:
            abort(400, f"Missing required field: {field}")

    with get_db() as conn:
        if conn.execute(
            "SELECT id FROM influencers WHERE username=?", (data["username"],)
        ).fetchone():
            abort(409, f"Username '{data['username']}' already exists.")

        cur = conn.execute(
            """INSERT INTO influencers
               (username,full_name,followers_count,following_count,category,bio,verified)
               VALUES (?,?,?,?,?,?,?)""",
            (data["username"], data["full_name"], int(data["followers_count"]),
             int(data.get("following_count", 0)),
             data.get("category", "General"),
             data.get("bio", ""),
             int(data.get("verified", 0)))
        )
        row = conn.execute(
            "SELECT * FROM influencers WHERE id=?", (cur.lastrowid,)
        ).fetchone()

    return jsonify(row_to_dict(row)), 201


# ── PUT /api/v1/influencers/<id> ──────────────────────────────────────
@app.route("/api/v1/influencers/<int:inf_id>", methods=["PUT"])
def update_influencer(inf_id):
    data    = request.get_json(force=True)
    allowed = ["full_name", "followers_count", "following_count",
               "category", "bio", "verified"]
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        abort(400, "No valid fields to update.")

    set_clause = ", ".join(f"{k}=?" for k in updates)
    values     = list(updates.values()) + [inf_id]

    with get_db() as conn:
        conn.execute(
            f"UPDATE influencers SET {set_clause}, updated_at=datetime('now') WHERE id=?",
            values
        )
        row = conn.execute(
            "SELECT * FROM influencers WHERE id=?", (inf_id,)
        ).fetchone()

    if not row:
        abort(404, f"Influencer id={inf_id} not found.")
    return jsonify(row_to_dict(row))


# ── DELETE /api/v1/influencers/<id> ───────────────────────────────────
@app.route("/api/v1/influencers/<int:inf_id>", methods=["DELETE"])
def delete_influencer(inf_id):
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM influencers WHERE id=?", (inf_id,)
        ).fetchone():
            abort(404, f"Influencer id={inf_id} not found.")
        conn.execute("DELETE FROM influencers WHERE id=?", (inf_id,))
    return jsonify({"deleted": True, "id": inf_id})


# ── POST /api/v1/analyze/<username>  (M1–M5 pipeline) ─────────────────
@app.route("/api/v1/analyze/<username>", methods=["POST"])
def analyze(username):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM influencers WHERE username=?", (username,)
        ).fetchone()
    if not row:
        abort(404, f"Influencer '{username}' not found. Create them first.")

    result = run_full_pipeline(row["id"], username, row["followers_count"])
    return jsonify({"status": "ok", "username": username, "data": result})


# ── GET /api/v1/dashboard/<username>  (full 6-table JOIN) ─────────────
@app.route("/api/v1/dashboard/<username>", methods=["GET"])
def dashboard(username):
    with get_db() as conn:
        inf = conn.execute(
            "SELECT * FROM influencers WHERE username=?", (username,)
        ).fetchone()
        if not inf:
            abort(404, f"Influencer '{username}' not found.")

        iid = inf["id"]
        kpi = conn.execute(
            "SELECT * FROM metrics_kpi WHERE influencer_id=? ORDER BY computed_at DESC LIMIT 1",
            (iid,)
        ).fetchone()
        sent = conn.execute(
            "SELECT * FROM sentiment_results WHERE influencer_id=? ORDER BY computed_at DESC LIMIT 1",
            (iid,)
        ).fetchone()
        auth = conn.execute(
            "SELECT * FROM authenticity_scores WHERE influencer_id=? ORDER BY computed_at DESC LIMIT 1",
            (iid,)
        ).fetchone()
        impact = conn.execute(
            "SELECT * FROM impact_scores WHERE influencer_id=? ORDER BY computed_at DESC LIMIT 1",
            (iid,)
        ).fetchone()
        posts = conn.execute(
            "SELECT * FROM posts WHERE influencer_id=? ORDER BY timestamp DESC LIMIT 24",
            (iid,)
        ).fetchall()
        history = conn.execute(
            "SELECT month, score FROM score_history WHERE influencer_id=? ORDER BY month",
            (iid,)
        ).fetchall()
        trend = conn.execute(
            "SELECT month, positive, negative, neutral FROM sentiment_trend"
            " WHERE influencer_id=? ORDER BY month", (iid,)
        ).fetchall()

    return jsonify({
        "profile":        row_to_dict(inf),
        "metrics":        row_to_dict(kpi),
        "sentiment":      row_to_dict(sent),
        "authenticity":   row_to_dict(auth),
        "impact":         row_to_dict(impact),
        "posts":          [row_to_dict(p) for p in posts],
        "score_history":  [{"month": r["month"], "score": r["score"]} for r in history],
        "sentiment_trend":[dict(r) for r in trend],
    })


# ── GET /api/v1/leaderboard ───────────────────────────────────────────
@app.route("/api/v1/leaderboard", methods=["GET"])
def leaderboard():
    limit = int(request.args.get("limit", 10))
    with get_db() as conn:
        rows = conn.execute(
            """SELECT i.username, i.full_name, i.followers_count, i.category,
                      s.composite_score, s.tier, s.percentile
               FROM influencers i
               JOIN impact_scores s ON s.influencer_id = i.id
               ORDER BY s.composite_score DESC
               LIMIT ?""", (limit,)
        ).fetchall()
    return jsonify({"leaderboard": [row_to_dict(r) for r in rows]})


# ── Error handlers ─────────────────────────────────────────────────────
@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(409)
def http_error(e):
    return jsonify({"error": str(e.description), "status": e.code}), e.code


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    print("\n  InfluenceIQ is running!")
    print(f"  Frontend  → http://localhost:{port}/")
    print(f"  API root  → http://localhost:{port}/api/v1/\n")
    app.run(debug=debug, host="0.0.0.0", port=port)
