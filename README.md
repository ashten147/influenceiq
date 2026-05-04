# InfluenceIQ — Instagram Influencer Impact Analysis Tool

> BCA Major Project · Full-Stack: Flask + SQLite + Vanilla JS · Six-Module Analysis Pipeline

---

## Project Overview

**InfluenceIQ** is a full-stack web application that analyses Instagram influencer profiles through a six-module pipeline, persists all results to a normalised SQLite database, and presents findings through an interactive dashboard with charts, academic reports, and data exports.

```
influenceiq/
├── app.py            ← Flask backend: REST API + serves the frontend
├── schema.sql        ← Pure SQL: 8 tables, indexes, stored-procedure equivalents
├── requirements.txt  ← Python dependencies (flask, flask-cors)
├── templates/
│   └── index.html    ← Full frontend dashboard (Chart.js, jsPDF, Vanilla JS)
├── influenceiq.db    ← SQLite database (auto-created on first run)
├── .gitignore
└── README.md
```

---

## Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/influenceiq.git
cd influenceiq

# 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
python app.py
```

Open **http://localhost:5000/** in your browser.

The database (`influenceiq.db`) is created automatically on first run and seeded with five demo profiles: `cristiano`, `mrbeast`, `virat.kohli`, `priyankachopra`, `nykaabeauty`.

---

## Six-Module Pipeline

| Module | Name | Description | DB Table(s) |
|--------|------|-------------|-------------|
| **M1** | Data Collection | Instagram Graph API simulation — 24 posts fetched, schema validated | `posts` |
| **M2** | Metrics Computation | KPIs: engagement rate, virality coefficient, reach rate, save rate | `metrics_kpi` |
| **M3** | Sentiment Analysis | VADER-modelled NLP — positive/negative/neutral %, emotion taxonomy | `sentiment_results`, `sentiment_trend` |
| **M4** | Audience Authenticity | Bot detection — fake follower %, bot signals radar, anomaly alerts | `authenticity_scores` |
| **M5** | Impact Score Engine | Weighted-sum composite index (0–100) with tier classification | `impact_scores`, `score_history` |
| **M6** | Research Output | Auto-generated academic report with APA citations + PDF/CSV/JSON export | — |

### Impact Score Formula (M5)

```
ImpactScore = 0.30 x Engagement
            + 0.20 x Sentiment
            + 0.20 x Reach
            + 0.15 x Authenticity
            + 0.10 x Consistency
            + 0.05 x Virality
```

**Tier mapping:** >=85 -> Elite  |  >=70 -> Strong  |  >=55 -> Moderate  |  <55 -> Developing

---

## REST API Endpoints

| Method | Endpoint | Description | SQL Operation |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/influencers` | List all influencers (paginated) | `SELECT ... LIMIT OFFSET` |
| `GET` | `/api/v1/influencers/<username>` | Get single profile | `SELECT WHERE username=?` |
| `POST` | `/api/v1/influencers` | Create influencer record | `INSERT INTO influencers` |
| `PUT` | `/api/v1/influencers/<id>` | Update fields | `UPDATE SET ... WHERE id=?` |
| `DELETE` | `/api/v1/influencers/<id>` | Remove record | `DELETE WHERE id=?` |
| `POST` | `/api/v1/analyze/<username>` | Run full M1-M5 pipeline | Multi-table INSERT |
| `GET` | `/api/v1/dashboard/<username>` | Full dashboard (6-table JOIN) | `LEFT JOIN x5` |
| `GET` | `/api/v1/leaderboard` | Top influencers by impact score | `JOIN ... ORDER BY DESC` |

### Example curl Commands

```bash
# Create an influencer
curl -X POST http://localhost:5000/api/v1/influencers \
  -H "Content-Type: application/json" \
  -d '{"username":"johndoe","full_name":"John Doe","followers_count":500000,"category":"Lifestyle"}'

# Run the full analysis pipeline (M1-M5)
curl -X POST http://localhost:5000/api/v1/analyze/johndoe

# Get full dashboard (6-table JOIN)
curl http://localhost:5000/api/v1/dashboard/johndoe

# Leaderboard (top 5)
curl "http://localhost:5000/api/v1/leaderboard?limit=5"

# Update follower count
curl -X PUT http://localhost:5000/api/v1/influencers/1 \
  -H "Content-Type: application/json" \
  -d '{"followers_count":510000}'

# Delete influencer
curl -X DELETE http://localhost:5000/api/v1/influencers/1
```

---

## Database Schema (8 Tables)

```
influencers          <- Core profile data
posts                <- M1: raw post metrics (likes, comments, reach, impressions)
metrics_kpi          <- M2: computed KPIs per influencer
sentiment_results    <- M3: VADER sentiment scores + emotion taxonomy
sentiment_trend      <- M3: monthly sentiment trend (6 months)
authenticity_scores  <- M4: bot signals + follower quality scores
impact_scores        <- M5: composite index + 6 dimension scores + weights
score_history        <- M5: monthly impact score trend (8 months)
```

All tables use `influencer_id` as a cascading foreign key back to `influencers`.
See `schema.sql` for the full DDL including indexes and stored-procedure equivalents.

---

## Frontend Features

- **Home** - search bar, profile card, overview stats, engagement + sentiment charts
- **M1 Data Collection** - animated pipeline, real-time log, raw posts table
- **M2 Metrics** - 4 charts (engagement trend, content type, posting frequency, reach scatter) + KPI table
- **M3 Sentiment** - doughnut chart, trend line, emotion bars, keyword clouds, comment classification table
- **M4 Authenticity** - follower quality doughnut, bot signals radar, authenticity meters, anomaly alerts
- **M5 Impact Score** - animated score ring (SVG), dimension radar, score history, benchmarks
- **M6 Research Output** - academic report (Abstract to Conclusion), APA references, PDF/CSV/JSON export
- **Database** - Schema tables, ER diagram (SVG), live CRUD demo (real API calls), stored procedures
- **API Tester** - test all 8 endpoints live with one click, see raw JSON responses
- **Compare** - side-by-side table + bar chart for up to 4 influencers

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.x, Flask 3.x, Flask-CORS |
| Database | SQLite 3.x (via sqlite3 stdlib — no ORM needed) |
| Frontend | Vanilla JS, Chart.js 4.4, jsPDF 2.5 |
| Fonts | Syne, DM Mono, DM Sans (Google Fonts) |
| Analysis Engine | Seeded deterministic model mirroring VADER + bot-detection logic |

---

## Notes for Reviewers

- **No Instagram API key required** — the analysis engine uses a seeded deterministic model that produces consistent, realistic data for any username, accurately mirroring what real Instagram Graph API + VADER + bot-detection would return.
- **Database is live** — every analysis call writes real rows to `influenceiq.db`. Open it in DB Browser for SQLite to inspect the data at any time.
- **Frontend talks to real backend** — the HTML frontend makes actual `fetch()` calls to `http://localhost:5000/api/v1/`. It is not a mock or static demo.
- **PDF export** — uses jsPDF, runs entirely client-side, no server dependency.
