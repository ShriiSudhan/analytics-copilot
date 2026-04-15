# 🔮 Agentic Analytics Copilot

A production-grade AI analytics agent that transforms natural language business questions into deep insights — powered by a 5-step agentic pipeline. Inspired by ThoughtSpot's Spotter.

```
User Question → Intent → SQL → Data → Insights → Recommendations
```

---

## Architecture

```
analytics-copilot/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── orchestrator.py       # Pipeline coordinator
│   │   │   ├── step1_intent.py       # NL → structured intent
│   │   │   ├── step2_sql_gen.py      # Intent → validated SQL
│   │   │   ├── step3_data_retrieval.py  # SQL → results
│   │   │   ├── step4_insight.py      # Results → business insights
│   │   │   └── step5_recommendation.py  # Insights → actions
│   │   ├── models/
│   │   │   ├── database.py           # SQLAlchemy models + schema doc
│   │   │   └── schemas.py            # Pydantic request/response models
│   │   ├── routes/
│   │   │   └── analytics.py          # FastAPI endpoints
│   │   └── utils/
│   │       ├── llm_client.py         # OpenAI wrapper with retry
│   │       ├── sql_validator.py      # SQL safety validation
│   │       └── anomaly_detector.py   # Statistical anomaly detection
│   ├── scripts/
│   │   └── seed_data.py              # Generates 15K realistic sales records
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── SearchBar.jsx         # Query input with suggestions
│       │   ├── InsightCard.jsx       # Main results panel
│       │   ├── MetricsGrid.jsx       # KPI cards
│       │   ├── DataChart.jsx         # Auto bar/line charts
│       │   ├── DataTable.jsx         # Expandable results table
│       │   ├── SqlViewer.jsx         # Syntax-highlighted SQL
│       │   ├── ReasoningSteps.jsx    # Agent pipeline transparency
│       │   ├── LoadingState.jsx      # Animated pipeline steps
│       │   └── HistorySidebar.jsx    # Session query history
│       ├── hooks/useSession.js
│       ├── utils/{api.js, format.js}
│       ├── App.jsx
│       └── styles.css
└── docker-compose.yml
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (for PostgreSQL) OR a running PostgreSQL instance
- OpenAI API key (or use mock mode without one)

---

### Step 1 — Start PostgreSQL

```bash
# Using Docker (recommended):
docker-compose up -d

# Verify it's running:
docker ps
# You should see: analytics_copilot_db   postgres:16-alpine   Up
```

---

### Step 2 — Set up the Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
# If you don't have one, leave it as-is — mock mode activates automatically

# Seed the database with 15,000 realistic sales records
python scripts/seed_data.py

# Start the API server
uvicorn app.main:app --reload --port 8000
```

The API will be available at http://localhost:8000  
Swagger docs at http://localhost:8000/docs

---

### Step 3 — Set up the Frontend

```bash
# In a new terminal:
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Open http://localhost:3000

---

## The 5-Step Agentic Pipeline

Every query runs through this deterministic pipeline:

| Step | Agent | What it does |
|------|-------|-------------|
| 1 | **Intent Understanding** | Classifies question type, extracts time scope, dimensions, metrics, filters |
| 2 | **SQL Generation** | Generates PostgreSQL from intent + schema. Validates and retries on failure |
| 3 | **Data Retrieval** | Executes safe SQL, serializes results, validates for usefulness |
| 4 | **Insight Generation** | Analyzes results with statistical enrichment, generates natural language insight |
| 5 | **Recommendation** | Synthesizes actionable next steps from insight + anomaly detection |

Cross-cutting: **Anomaly Detection** runs Z-score + IQR analysis on every result set.

---

## Example Queries to Test

### Basic
- `What is our total revenue?`
- `Show me revenue by region`
- `Which products sell the most?`

### Analytical
- `What are our top 5 products by revenue this year?`
- `Compare profit margins across product categories`
- `Show me the month-over-month revenue trend for 2024`
- `Which region has the lowest profit margin?`

### Advanced
- `Which sales rep generated the most profit last quarter?`
- `Show revenue by channel (Online vs Retail vs Enterprise)`
- `Find products with declining revenue in 2024`
- `Compare North America vs Europe revenue for 2023 vs 2024`
- `What's the average order value by region and channel?`

### Anomaly Detection
- `Show me revenue anomalies in 2023`
- `Are there any unusual spikes in Phone Max sales?`
- `Find months with abnormal revenue for Laptop Pro`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/query` | Main query endpoint |
| GET | `/api/health` | Health + DB status |
| GET | `/api/suggestions` | Example queries for UI |
| GET | `/api/history?session_id=X` | Query history |
| DELETE | `/api/history?session_id=X` | Clear session history |
| GET | `/api/schema` | Database schema reference |
| GET | `/docs` | Swagger UI |

### Example API call:
```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are our top 5 products by revenue this year?",
    "session_id": "test-session",
    "show_reasoning": true
  }'
```

---

## Mock Mode (No API Key)

If `OPENAI_API_KEY` is not set or is the placeholder value, the system automatically switches to **mock mode**:
- Returns realistic-looking hardcoded responses
- All pipeline steps still execute (DB queries run for real)
- Great for UI development and testing

---

## Dataset Details

The seed script generates **15,000 sales transactions** with:
- **Products**: Laptop Pro, Tablet Air, Phone Max, Smart Watch, Wireless Buds, Monitor 4K, Keyboard Elite, Mouse Pro, Webcam HD, Speaker Boom
- **Regions**: North America, Europe, Asia Pacific, Latin America, Middle East
- **Channels**: Online, Retail, Enterprise
- **Date range**: 2022–2024
- **Patterns**: Seasonal Q4 spikes, year-over-year growth, channel discounts
- **Anomalies** (intentional): March 2023 Phone Max slump, July 2024 general spike, Nov 2022 Laptop Pro boom

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Your OpenAI key (leave blank for mock mode) |
| `OPENAI_MODEL` | `gpt-4o` | Model to use (`gpt-4o`, `gpt-4-turbo`, `gpt-3.5-turbo`) |
| `DATABASE_URL` | `postgresql://postgres:password@localhost:5432/analytics_copilot` | PostgreSQL connection |

---

## Key Design Decisions

1. **Schema-grounded SQL**: The LLM only sees exact column names — no hallucination of tables/columns
2. **SQL Validation before execution**: Regex + pattern analysis rejects dangerous queries
3. **Statistical pre-computation**: We compute mean/max/min/trend before calling the LLM for insight generation (LLMs are bad at arithmetic)
4. **Structured outputs enforced**: Every LLM response is parsed as JSON with field validation
5. **Graceful degradation**: Each pipeline step has fallback behavior — a partial result is better than an error
6. **Session memory**: Past queries are stored and provided as context to the intent classifier
