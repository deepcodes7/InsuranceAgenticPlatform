# Insurance AI Operations

Real-time insurance fraud prediction and claims severity assessment using XGBoost, served via FastAPI, with an LLM-powered conversational claim intake, an agent landing page, and an admin claims backlog.

---

## 1. Executive Summary (Business Overview)

**What it is**  
This application helps insurance operations in two ways:
1. **Fraud Detection** — Detect likely fraud on vehicle insurance claims before payouts. Each claim receives a risk score and a clear recommendation so investigators can focus on high-risk cases and process low-risk ones quickly.
2. **Claims Severity Assessment** — Predict the dollar-amount severity of incoming claims using XGBoost regression. Claims are automatically triaged into severity tiers (critical / high / medium / low / minimal) and routed to the right adjuster level with priority and reserve recommendations.

**Why it matters**  
- **Reduce loss**: Prioritize manual review on claims that are most likely fraudulent.  
- **Speed up processing**: Low-risk claims get a recommendation to auto-approve with an audit trail.  
- **Consistent decisions**: Every claim is scored the same way using a trained model and business rules.  
- **Better intake**: Staff or customers can describe a claim in plain language in a chat; the system collects the required data and runs the fraud check when the claim is complete.  
- **Accurate reserves**: Predict claim costs at intake for better capital allocation and cash flow forecasting.  
- **Smarter routing**: Automatically assign high-severity claims to senior adjusters and fast-track low-value claims.

**What it does**  
- **Agent landing page**: A card-based home screen showcases available AI agents (Claim Submission & Fraud, Claim Severity Assessment, Policy Recommendation, Underwriting Assistant, Wealth Planning Advisor) with status and department tags.  
- **Conversational intake**: The Claim Submission & Fraud agent collects claim details via natural-language chat (powered by an LLM), then files the claim and shows the user an empathetic confirmation with their claim reference number. Fraud results are kept internal — only visible in the Admin View.  
- **Severity assessment**: The Claim Severity Assessment agent predicts claim dollar amounts, assigns severity tiers, and provides adjuster routing recommendations. Users can run predictions on random sample claims from the Allstate dataset to evaluate model performance.  
- **Configuration dashboard**: Manage model versions (fraud and severity), LLM provider/model/temperature settings, prompt templates, and risk/severity threshold tuning — all with localStorage persistence and real-time threshold visualizations.  
- **Monitoring dashboard**: System health KPIs, model performance metrics with trend indicators, Chart.js visualizations (ROC-AUC trend, prediction volume, risk and severity distributions), data/model drift detection with PSI scores, and a filterable alerts log.  
- **Admin claims backlog**: A case-backlog table in the Admin View shows every filed claim with its ID, timestamp, fraud/legitimate/suspicious result (color-coded), and key claim details.  
- **Real-time scoring**: Submit a claim via the REST API; get back a fraud probability (0-100 %), a label, a risk level, and an action recommendation.  
- **Severity prediction**: Submit claim features via the REST API; get back a predicted dollar amount, severity tier, priority level, and routing recommendation.  
- **Batch processing**: Score many claims in one request for overnight or bulk runs (both fraud and severity).  
- **Model versioning**: Train new models, keep multiple versions, and switch the active one without code changes.

**Audience**  
Suitable for executives and product owners who need a clear, non-technical picture of the system's purpose, structure, and data flow.

---

## 2. Project Structure

```
insurance-fraud-xgboost/
├── app/                                    # Runtime application (API + web)
│   ├── main.py                             # FastAPI app, lifespan, routes, static mount
│   ├── core/                               # Configuration and logging
│   │   ├── config.py                       # Settings (env), paths, model version (fraud + severity)
│   │   └── logging.py                     # Log level, rotating file, format
│   ├── models/                             # Pydantic request/response schemas
│   │   ├── claim.py                       # ClaimInput, PredictionOutput, batch schemas (fraud)
│   │   ├── severity.py                    # SeverityClaimInput, SeverityPredictionOutput, etc.
│   │   ├── chat.py                        # ChatRequest, ChatResponse, ChatState, Message
│   │   └── common.py                      # HealthResponse, ModelInfoResponse
│   ├── api/v1/endpoints/                   # REST API
│   │   ├── health.py                      # GET /, /health, /model-info
│   │   ├── predict.py                     # POST /api/v1/predict, /api/v1/predict/batch (fraud)
│   │   ├── severity.py                    # POST /api/v1/severity/predict, /batch, GET /sample, /model-info
│   │   ├── chat.py                        # POST /api/v1/chat/message, GET/POST chat state/reset
│   │   └── admin.py                       # GET /api/v1/admin/claims (case backlog)
│   ├── services/                          # Business logic
│   │   ├── fraud_service.py               # Load fraud model, preprocess, predict, risk rules
│   │   ├── severity_service.py            # Load severity model, label encode, predict amount, triage
│   │   ├── claim_service.py               # Validate/normalize claim, call fraud, defaults, backlog
│   │   ├── chat_service.py                # In-memory chat sessions
│   │   └── llm_service.py                 # OpenAI GPT-4o: conversation + CLAIM_JSON extraction
│   ├── agents/                             # Orchestration
│   │   ├── base_agent.py                  # Abstract process_message
│   │   └── claim_intake_agent.py          # Chat -> LLM -> claim_service -> fraud
│   ├── prompts/                            # LLM instructions
│   │   ├── system_prompts.py              # Claim intake system prompt (fields, rules)
│   │   └── templates.py                   # Claim JSON template (stub)
│   └── web/                                # Web UI
│       ├── templates/
│       │   └── index.html                 # Landing page, chat, severity, config, monitoring, admin
│       └── static/
│           ├── css/main.css               # Sun Life theme, agent cards, config forms, monitoring charts
│           ├── js/app.js                  # Tabs, agents, chat, severity, config, monitoring, admin
│           ├── styles.css                 # Legacy
│           └── app.js                     # Legacy
├── training/                               # Offline ML pipeline
│   ├── train.py                           # Fraud: preprocess, train XGBoost classifier, save artifacts
│   ├── train_severity.py                  # Severity: label encode, train XGBoost regressor, save artifacts
│   ├── preprocessing.py                   # Load CSV, one-hot encode, train/test split
│   ├── tune_hyperparameters.py            # GridSearchCV tuning
│   ├── evaluate.py                        # Metrics, model comparison
│   └── visualize.py                       # Feature importance plots
├── data/
│   ├── raw/                               # fraud_oracle.csv + allstate_claims.csv
│   └── processed/                         # Intermediate splits/encodings
├── artifacts/                              # Versioned model and outputs
│   ├── registry.json                      # active_version for fraud (e.g. "v1")
│   ├── models/
│   │   ├── v1/                            # Fraud: fraud_model.pkl, feature_columns.pkl, etc.
│   │   └── severity_v1/                   # Severity: xgboost_regressor.pkl, label_encoders.pkl, etc.
│   └── outputs/
│       └── v1/                            # Plots, reports
├── logs/                                   # Application log files (rotating)
│   └── app.log                            # Current log; .1, .2, ... when rotated
├── tests/
│   ├── test_api.py                        # FastAPI endpoint tests (httpx)
│   └── test_preprocessing.py              # Preprocessing unit tests
├── config.yaml                             # Training config (data, model, tuning)
├── requirements.txt                        # Python dependencies
├── .env.example                            # Env template (LOG_LEVEL, OPENAI_API_KEY, etc.)
└── README.md                               # This file
```

---

## 3. System Architecture

### 3.1 High-level view

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                     CLIENTS                             │
                    │  (Browser Web UI, curl/Postman, batch jobs)             │
                    └─────────────────────────┬───────────────────────────────┘
                                              │
                    ┌─────────────────────────▼───────────────────────────────┐
                    │                  FastAPI Application                    │
                    │  * Static: /static, /app (HTML)                         │
                    │  * Health: /, /health, /model-info                      │
                    │  * API v1: /api/v1/predict (fraud)                      │
                    │  * API v1: /api/v1/severity (claims severity)           │
                    │  * API v1: /api/v1/chat/message                         │
                    │  * Admin:  /api/v1/admin/claims                         │
                    └───┬──────────────────┬──────────────────────────┬───────┘
                        │                  │                          │
        ┌───────────────▼──────────┐  ┌────▼───────────────────┐  ┌──▼──────────────────────────┐
        │   Fraud predict flow     │  │  Severity predict flow │  │  Chat / claim intake flow   │
        │   (structured JSON)      │  │  (claim features dict) │  │  (NL -> claim -> fraud)     │
        │                          │  │                        │  │                             │
        │   predict.py             │  │  severity.py           │  │  chat.py -> ClaimIntakeAgent│
        │   -> ClaimInput          │  │  -> SeverityClaimInput │  │  -> ChatService (sessions)  │
        │   -> FraudService.predict│  │  -> SeverityService    │  │  -> LLMService (GPT-4o)     │
        │   -> PredictionOutput    │  │     .predict           │  │  -> ClaimService            │
        └──────────┬───────────────┘  │  -> SeverityPrediction │  │  -> FraudService.predict    │
                   │                  │     Output             │  └──────────────┬──────────────┘
                   │                  └──────────┬─────────────┘                 │
                   │                             │                               │
                   └────────────┬────────────────┴───────────────────────────────┘
                                │
        ┌───────────────────────▼────────────────────────────────────────────────┐
        │                           Services                                     │
        │                                                                        │
        │   ┌──────────────────────────┐    ┌──────────────────────────────┐     │
        │   │  FraudService            │    │  SeverityService             │     │
        │   │  * XGBoost classifier    │    │  * XGBoost regressor         │     │
        │   │  * One-hot encode        │    │  * Label encode              │     │
        │   │  * predict_proba -> prob │    │  * predict -> log amount     │     │
        │   │  * Risk tiers + reco     │    │  * expm1 -> dollars          │     │
        │   │  * artifacts/models/v1/  │    │  * Severity tiers + priority │     │
        │   └──────────────────────────┘    │  * artifacts/models/         │     │
        │                                   │    severity_v1/              │     │
        │                                   └──────────────────────────────┘     │
        └───────────────────────┬────────────────────────────────────────────────┘
                                │
                    ┌───────────▼─────────────────────────────────────────────┐
                    │                  Artifacts (disk)                       │
                    │  registry.json                                          │
                    │  models/v1/       (fraud_model.pkl, feature_columns…)   │
                    │  models/severity_v1/ (xgboost_regressor.pkl, label…)    │
                    └─────────────────────────────────────────────────────────┘
```

### 3.2 Component roles

| Layer        | Component           | Role |
|-------------|---------------------|------|
| **Entry**   | FastAPI (`main.py`) | Serves HTTP, static files, and API; lifespan loads both fraud and severity models on startup. |
| **API**     | `health`            | Service info, liveness, model metadata. |
| **API**     | `predict`           | Accepts a single or batch of structured claims; returns fraud score and recommendation. |
| **API**     | `severity`          | Accepts claim features; returns predicted dollar amount, severity tier, priority, and routing recommendation. Also provides sample predictions and model info. |
| **API**     | `chat`              | Accepts a message and session id; returns assistant reply and optional fraud result when claim is complete. |
| **API**     | `admin`             | Returns the claims backlog (all completed claims with fraud results) for the Admin View. |
| **Orchestration** | `ClaimIntakeAgent` | Runs chat session, calls LLM, then claim + fraud when LLM returns a full claim. Returns empathetic confirmation to the user (fraud results stay internal). |
| **Services**| `FraudService`      | Loads fraud model artifacts; preprocesses claim (one-hot encode with `drop_first=False` for single-row safety); runs XGBoost classifier; applies risk rules. |
| **Services**| `SeverityService`   | Loads severity model artifacts (XGBoost regressor, label encoders, feature names); label-encodes categoricals; predicts in log-space and inverse-transforms to dollars; applies severity tiers and priority routing. |
| **Services**| `ClaimService`     | Fills defaults, normalizes types/categories, validates against `ClaimInput`, calls `FraudService`. Stores completed claims in an in-memory backlog for the Admin View. |
| **Services**| `LLMService`       | Sends conversation to OpenAI; parses `CLAIM_JSON` from reply when present. |
| **Services**| `ChatService`      | In-memory store of chat sessions (messages + collected fields). |
| **Data**    | `artifacts/`        | Versioned model binaries for fraud (`models/v1/`) and severity (`models/severity_v1/`). |

### 3.3 External dependencies

- **OpenAI API** (optional): Used by `LLMService` for conversational claim intake. If `OPENAI_API_KEY` is not set, chat still works but returns a "not available" message.
- **Data (training)**: Raw claim data in `data/raw/` for the training pipelines only; not required at runtime.
  - `fraud_oracle.csv` — Vehicle Claim Fraud Detection (Kaggle) for fraud model training.
  - `allstate_claims.csv` — Allstate Claims Severity (Kaggle) for severity model training. Also loaded at runtime for the "sample predictions" feature.

---

## 4. Data Flow

### 4.1 Direct fraud prediction (API)

Used when the caller already has a fully structured claim (e.g. from another system or a form).

1. **Client** sends `POST /api/v1/predict` with a JSON body matching `ClaimInput` (claim_id, Age, Make, AccidentArea, etc.).
2. **predict.py** validates the body as `ClaimInput`, converts it to a dict (without `claim_id`), and calls `FraudService.predict(claim_dict, claim_id=...)`.
3. **FraudService**:
   - Builds a one-row DataFrame from the claim.
   - One-hot encodes categoricals and aligns columns to the trained feature list.
   - Runs `model.predict_proba(...)[0, 1]` to get the fraud probability.
   - Maps probability to risk tiers (>=0.7 high, >=0.5 medium, >=0.3 suspicious, <0.3 legitimate) and selects a recommendation.
4. **Response** returns claim_id, fraud_probability, prediction, risk_level, recommendation, confidence, model_version, timestamp.

Batch flow is the same per claim; the endpoint iterates over the list and returns aggregated counts and average probability.

### 4.2 Severity prediction (API)

Used to predict the dollar-amount severity of a claim and determine adjuster routing.

1. **Client** sends `POST /api/v1/severity/predict` with a JSON body containing `features` (a dict of `cat1`-`cat116` categorical and `cont1`-`cont14` continuous features).
2. **severity.py** validates the body as `SeverityClaimInput` and calls `SeverityService.predict(features, claim_id=...)`.
3. **SeverityService**:
   - Builds a one-row DataFrame from the features dict.
   - Label-encodes categorical features using the saved `LabelEncoder` objects (handles unseen categories gracefully).
   - Ensures all features are present and in the correct order (matching the training feature list).
   - Runs `model.predict(df)` to get the prediction in log-space.
   - Inverse-transforms via `expm1(log_prediction)` to get the predicted dollar amount.
   - Maps the amount to severity tiers and priority levels:

| Predicted Amount | Severity | Priority | Routing |
|---|---|---|---|
| >= $25,000 | Critical | Urgent | Senior adjuster, immediate handling |
| $10,000 - $25,000 | High | High | Experienced adjuster, 24h assignment |
| $5,000 - $10,000 | Medium | Standard | Mid-level adjuster, routine review |
| $2,000 - $5,000 | Low | Standard | Streamlined review process |
| < $2,000 | Minimal | Low | Fast-track, auto-approval eligible |

4. **Response** returns claim_id, predicted_amount, severity_level, priority, recommendation, model_version, timestamp.

The **sample endpoint** (`GET /api/v1/severity/sample?n=5`) loads random claims from the Allstate dataset, runs predictions, and returns results alongside actual claim amounts for comparison -- useful for demos and model evaluation.

### 4.3 Conversational claim intake (chat -> fraud)

Used when the user describes the claim in natural language (e.g. in the web UI).

#### Data flow diagram

```
 ┌──────────┐
 │  Browser  │
 │  Web UI   │
 └─────┬─────┘
       │  POST /api/v1/chat/message
       │  { session_id, message }
       ▼
 ┌──────────────┐
 │  chat.py     │  API endpoint - resolve or create session
 │  (endpoint)  │
 └──────┬───────┘
        ▼
 ┌──────────────────────┐
 │  ClaimIntakeAgent     │  Orchestrator
 │  process_message()    │
 └──────┬───────────────┘
        │
        ├────────────────────────────────┐
        ▼                                ▼
 ┌──────────────────┐           ┌───────────────────┐
 │  ChatService     │           │  LLMService        │
 │  get/create      │           │  chat_turn()       │
 │  session,        │           └────────┬───────────┘
 │  append message  │                    │  system prompt +
 └──────────────────┘                    │  conversation history
                                         ▼
                                ┌───────────────────┐
                                │   OpenAI GPT-4o    │
                                │   (external API)   │
                                └────────┬───────────┘
                                         │
                             reply + optional CLAIM_JSON
                                         │
                                         ▼
                              ┌────────────────────┐
                              │ CLAIM_JSON present? │
                              └───┬────────────┬───┘
                              NO  │            │ YES
                                  ▼            ▼
                         return reply   ┌──────────────────────┐
                         status:        │  ClaimService         │
                         "collecting"   │  process_claim()      │
                                        └──────────┬───────────┘
                                                   │
                            ┌──────────────────────┼──────────────────────┐
                            ▼                      ▼                      ▼
                    ┌──────────────┐       ┌──────────────┐       ┌──────────────┐
                    │ Apply        │       │ Coerce types │       │ Normalize    │
                    │ defaults     │       │ int / float  │       │ categories   │
                    │ claim_id,    │       │              │       │ Urban, Yes,  │
                    │ DriverRating │       │              │       │ No, Dec ...  │
                    └──────────────┘       └──────────────┘       └──────────────┘
                                                   │
                                                   ▼
                                        ┌────────────────────┐
                                        │  ClaimInput        │
                                        │  (Pydantic         │
                                        │   validation)      │
                                        └─────────┬──────────┘
                                                  │
                                                  ▼
                                        ┌────────────────────┐
                                        │  FraudService      │
                                        │  predict()         │
                                        └─────────┬──────────┘
                                                  │
                               ┌──────────────────┼──────────────────┐
                               ▼                  ▼                  ▼
                       ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
                       │ Preprocess   │   │ XGBoost      │   │ Risk rules   │
                       │ one-hot      │   │ predict_proba│   │ probability  │
                       │ encode,      │   │ -> fraud     │   │ -> tier +    │
                       │ align cols   │   │   probability│   │ recommend    │
                       └──────────────┘   └──────────────┘   └──────────────┘
                                                  │
                                                  ▼
                                        ┌────────────────────┐
                                        │  Prediction result │
                                        │  fraud_probability │
                                        │  risk_level        │
                                        │  recommendation    │
                                        └─────────┬──────────┘
                                                  │
                                                  ▼
                              Agent returns empathetic claim-filed
                              message with claim reference number
                              (fraud result stays internal)
                              status: "complete"
                                                  │
                              Claim stored in backlog
                              (visible in Admin View table)
                                                  │
                                                  ▼
 ┌──────────┐          ChatResponse { session_id, reply, status, prediction }
 │  Browser  │ <--------------------------------------------------------------
 │  Web UI   │
 └──────────┘
```

#### Step-by-step walkthrough

1. **Client** sends `POST /api/v1/chat/message` with `session_id` and `message` (e.g. "I had a fender bender last Friday in the city, no police report").
2. **chat.py** resolves or creates a session and calls `ClaimIntakeAgent.process_message(session_id, message)`.
3. **ClaimIntakeAgent**:
   - Loads or creates session in **ChatService**, appends the user message.
   - Sends full conversation (system prompt + history) to **LLMService** (OpenAI GPT-4o).
   - **LLMService** returns a natural-language reply and, when the claim is complete, a `CLAIM_JSON` block with all required fields.
4. If **no CLAIM_JSON**: agent returns the reply and status `collecting` -- the user needs to provide more details.
5. If **CLAIM_JSON** is present:
   - **ClaimService.process_claim(collected_fields)**:
     - Ensures claim_id, applies defaults (e.g. DriverRating=2), coerces types (int/float), normalizes categories (Urban/Yes/No, etc.), fills any remaining gaps from a canonical example, then validates with `ClaimInput`.
     - Calls **FraudService.predict(claim_dict, claim_id=...)** -- preprocesses (one-hot encode, align features), runs `predict_proba` on the XGBoost model, applies risk tier rules, returns fraud_probability + risk_level + recommendation.
   - Agent replaces the reply with an empathetic claim-filed confirmation that includes the claim reference number. The fraud result is returned in the response payload (for the Admin View) but is **not** shown to the end user.
   - `ClaimService` stores the completed claim in its in-memory backlog.
6. **Client** receives `ChatResponse`: session_id, reply (empathetic confirmation), status `complete`, and prediction object.
7. **Admin View** (browser) fetches `GET /api/v1/admin/claims` to display the backlog table with claim ID, filed date, fraud/legitimate/suspicious result, and key claim details.

**Summary:** User text -> LLM -> structured claim -> ClaimService (validate/normalize/store) -> FraudService (same model as API) -> empathetic reply to user, fraud result to Admin View.

### 4.4 Training pipelines (offline)

#### Fraud detection training

1. **Data**: Place `fraud_oracle.csv` in `data/raw/`; path and target are in `config.yaml`.
2. **Preprocessing** (`training/preprocessing.py`): Load CSV, drop leaky columns, one-hot encode categoricals (`drop_first`), train/test split.
3. **Training** (`training/train.py`): Train XGBoost classifier (and optional comparison model), evaluate (e.g. ROC-AUC, recall), save artifacts to `artifacts/models/v1/` and update `artifacts/registry.json`.
4. **Runtime** reads the active version from the registry and loads the corresponding artifacts in `FraudService.load_model()`.

#### Claims severity training

1. **Data**: Place `allstate_claims.csv` in `data/raw/` (from Kaggle: Allstate Claims Severity).
2. **Training** (`training/train_severity.py`): Complete pipeline that:
   - Loads data (188K+ claims, 130 features: 116 categorical + 14 continuous).
   - Applies `log1p` transformation to the right-skewed `loss` target (skewness 3.79 -> 0.10).
   - Label-encodes all 116 categorical features.
   - Trains a baseline Linear Regression for comparison.
   - Trains an XGBoost Regressor with tuned hyperparameters.
   - Evaluates both models (MAE, RMSE, R², MAPE) and reports improvement.
   - Saves all artifacts to `artifacts/models/severity_v1/`.
3. **Artifacts saved**: `xgboost_regressor.pkl`, `label_encoders.pkl` (116 encoders), `feature_names.pkl` (130 features), `feature_importance.csv`, `metadata.json`.
4. **Runtime** loads artifacts in `SeverityService.load_model()` on app startup.

---

## 5. Quick Start

### 5.1 Setup

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # Set OPENAI_API_KEY for chat; LOG_LEVEL, LOG_FILE optional
```

### 5.2 Data and training

Place the required datasets in `data/raw/`:
- `fraud_oracle.csv` — from Kaggle: Vehicle Claim Fraud Detection
- `allstate_claims.csv` — from Kaggle: Allstate Claims Severity

Then train both models:

```bash
# Fraud detection model (XGBoost classifier)
python -m training.train

# Claims severity model (XGBoost regressor)
python -m training.train_severity
```

Fraud artifacts are saved to `artifacts/models/v1/` and registered in `artifacts/registry.json`.  
Severity artifacts are saved to `artifacts/models/severity_v1/`.

### 5.3 Run the application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **API docs**: http://localhost:8000/docs  
- **Web UI**: http://localhost:8000/app (landing page with agent cards)  
- **Configuration**: http://localhost:8000/app#config  
- **Monitoring**: http://localhost:8000/app#monitoring  
- **Admin claims**: http://localhost:8000/app#admin  
- **Health**: http://localhost:8000/health  

### 5.4 Example: fraud prediction

```bash
curl -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "claim_id": "CLM-2025-00123",
    "Age": 25, "Year": 2020, "Deductible": 400,
    "WeekOfMonthClaimed": 4, "Fault": "Third Party",
    "Make": "Honda", "Sex": "Male", "MaritalStatus": "Single",
    "PolicyType": "Sedan - Liability", "BasePolicy": "Liability",
    "VehicleCategory": "Sedan", "VehiclePrice": 15000,
    "Month": "Dec", "DayOfWeek": "Friday",
    "DayOfWeekClaimed": "Friday", "MonthClaimed": "Dec",
    "WeekOfMonth": 4, "AccidentArea": "Urban",
    "PoliceReportFiled": "No", "WitnessPresent": "No",
    "AgentType": "External", "NumberOfSuppliments": 0,
    "AddressChange_Claim": "2 to 3 years", "NumberOfCars": 1,
    "PastNumberOfClaims": 0, "AgeOfVehicle": 5,
    "AgeOfPolicyHolder": 22, "DriverRating": 2
  }'
```

### 5.5 Example: severity prediction

```bash
# Single claim severity prediction
curl -X POST http://localhost:8000/api/v1/severity/predict \
  -H "Content-Type: application/json" \
  -d '{
    "claim_id": "SEV-2026-00001",
    "features": {
      "cat1": "A", "cat2": "B", "cat3": "A",
      "cat79": "B", "cat80": "D", "cat81": "D",
      "cont1": 0.7263, "cont2": 0.2459, "cont14": 0.7148
    }
  }'

# Sample predictions (random claims from dataset)
curl http://localhost:8000/api/v1/severity/sample?n=5

# Severity model info
curl http://localhost:8000/api/v1/severity/model-info
```

---

## 6. Configuration

| Env / config      | Purpose |
|-------------------|--------|
| `LOG_LEVEL`       | DEBUG, INFO, WARNING, ERROR. |
| `LOG_FILE`        | Optional path for log file; default `logs/app.log`. |
| `LOG_FILE_MAX_BYTES` | Rotate when file reaches this size (default 10 MB). |
| `LOG_FILE_BACKUP_COUNT` | Number of rotated files to keep (default 5). |
| `OPENAI_API_KEY`  | Required for conversational claim intake. |
| `OPENAI_MODEL`    | Model name (default `gpt-4o`). |
| `MODEL_VERSION`   | Pin version (e.g. `v1`); else uses `artifacts/registry.json`. |

See `.env.example` for a full template.

---

## 7. Web UI

The web UI is served at `/app` and uses a tab-based layout with the Sun Life brand theme. The four top-level tabs are **Home**, **Configuration**, **Monitoring**, and **Admin View**. Agent-specific panels (Claim Submission & Fraud, Claim Severity Assessment) are reached by clicking agent cards on the Home tab.

### 7.1 Home — Agent landing page

A card grid showing all available AI agents. Each card displays the agent name, description, department badge (GRS, GB, Individual, Wealth), and a status indicator (Available or Coming Soon). Clicking an available card navigates to the agent's interface.

| Agent | Department | Status |
|---|---|---|
| Claim Submission & Fraud | GRS | **Available** |
| Claim Severity Assessment | GRS | **Available** |
| Policy Recommendation | Individual | Coming Soon |
| Underwriting Assistant | GB | Coming Soon |
| Wealth Planning Advisor | Wealth | Coming Soon |

### 7.2 Claim Submission & Fraud (chat)

A conversational interface powered by GPT-4o. The user describes their claim in natural language; the LLM collects missing details and files the claim. On completion, the user sees an empathetic confirmation with their claim reference number — **the fraud assessment is never shown to the end user**.

### 7.3 Claim Severity Assessment

An interactive severity prediction panel with three sections:

1. **Model Info Card** — Displays key model metrics at a glance: model type (XGBoost), feature count (130), MAE, R², improvement over baseline, training dataset size, and top predictive features. Loaded automatically from `GET /api/v1/severity/model-info`.

2. **Sample Predictions** — Users select a sample size (3-20 claims) and click "Run Sample Predictions". The system picks random claims from the Allstate dataset, runs predictions, and displays results in a table alongside actual claim amounts. Each row shows:
   - Predicted dollar amount and actual amount
   - Absolute error and error percentage
   - Color-coded severity badge (Critical / High / Medium / Low / Minimal)
   - Color-coded priority badge (Urgent / High / Standard / Low)
   - Routing recommendation for the adjuster team

3. **Summary Statistics** — After predictions, a summary card shows average predicted amount, average actual amount, average error, and average error percentage.

### 7.4 Configuration

A full-featured configuration panel with four collapsible card sections. All settings are persisted to `localStorage` (UI-only, no backend endpoints required).

1. **Model Version Selection** — Dropdown selectors for the active fraud detection model and severity assessment model. Each version displays its trained date, key performance metric (ROC-AUC or MAE), and a description. Mock versions include v1 (baseline), v2-candidate (tuned), and v3-experimental.

2. **LLM Configuration** — Provider selector (OpenAI, Azure OpenAI, Anthropic Claude, Local/Ollama) with provider-dependent model dropdown. Includes a temperature slider (0.0–1.0) with live numeric display, max tokens input, and a masked API key field with show/hide toggle.

3. **Prompt Configuration** — Template selector (Default Claim Intake, Concise Mode, Detailed Collection) with a read-only system prompt preview. An "Enable Custom Prompt" toggle activates an editable textarea, pre-populated with the selected template for customization.

4. **Risk Thresholds** — Editable threshold inputs for fraud risk tiers (High >= 0.7, Medium >= 0.5, Suspicious >= 0.3) and severity dollar tiers (Critical >= $25K, High >= $10K, Medium >= $5K, Low >= $2K). Each group has a real-time color-coded threshold bar that updates as values change. Includes Save and Reset to Defaults buttons.

### 7.5 Monitoring Dashboard

A comprehensive monitoring dashboard with five sections, using Chart.js for interactive visualizations.

1. **System Health KPIs** — A top-row grid of six cards: Uptime, Predictions Served, Active Models, LLM Status, Avg Response Time, and Error Rate. Each includes a color-coded status indicator (green/yellow/red).

2. **Model Performance Metrics** — Side-by-side cards for the fraud model and severity model. Each displays key metrics (ROC-AUC, Precision, Recall, F1-Score for fraud; MAE, R², RMSE, MAPE for severity) with trend arrows and delta values indicating improvement or degradation. Cards show the last evaluation timestamp.

3. **Performance Charts** (Chart.js) — Four interactive charts:
   - **ROC-AUC Trend** — Line chart showing 12 months of fraud model ROC-AUC scores.
   - **Prediction Volume** — Stacked bar chart of daily fraud and severity prediction counts over the last 14 days.
   - **Fraud Risk Distribution** — Doughnut chart showing the breakdown of High Risk / Medium Risk / Suspicious / Legitimate predictions.
   - **Severity Tier Distribution** — Horizontal bar chart showing claim counts per severity tier (Critical through Minimal).

4. **Data & Model Drift** — A feature drift table listing top features with their PSI (Population Stability Index) values and color-coded status badges (No Drift / Warning / Drift Detected). A companion prediction drift card shows mean prediction shift, KL divergence score, and an overall stability status.

5. **Alerts & Logs** — A filterable alerts table with timestamp, severity badge (Critical / Warning / Info), and message. Quick-filter pill buttons allow viewing All, Critical, Warning, or Info alerts. Mock entries include feature drift alerts, model retraining recommendations, LLM latency spikes, and system health checks.

### 7.6 Admin View — Claims case backlog

A table showing every completed claim: Claim ID, filed timestamp, color-coded result badge (Fraud / Suspicious / Legitimate), and key claim details. The table refreshes automatically when a new claim is filed and when the Admin tab is selected. Data is served from `GET /api/v1/admin/claims`.

---

## 8. Logging

Chat logging is designed to minimize noise. At the default `INFO` level, only two log lines are produced per conversation:

1. **First message** — when a new session starts.
2. **Last message** — when the claim is complete and the fraud prediction is done.

All intermediate chat turns (LLM calls, field collection, session lookups) log at `DEBUG`. Set `LOG_LEVEL=DEBUG` in `.env` to see the full flow.

---

## 9. Model versioning

- Trained artifacts live under `artifacts/models/v1/`, `v2/`, etc.
- `artifacts/registry.json` stores the **active_version**.
- To train a new version: `python -m training.train --description "Tuned hyperparameters"`.
- To pin at runtime: set `MODEL_VERSION=v1` in `.env`.
- To inspect: `GET /model-info` returns active version and metadata.

---

## 10. Tests

```bash
pytest tests/ -v
```

---

## 11. Model Performance

### 11.1 Fraud Detection (v1 — XGBoost Classifier)

| Metric | Value |
|---|---|
| **ROC-AUC** | 0.8389 |
| **Recall** | 83.8% (catches 155/185 fraudulent claims) |
| **Dataset** | 15,420 claims, ~6% fraud rate |
| **Features** | 122 (after one-hot encoding) |
| **Preprocessing** | One-hot encoding (`drop_first=False` for single-row inference safety) |

### 11.2 Claims Severity (severity_v1 — XGBoost Regressor)

| Metric | XGBoost | Baseline (Linear Regression) | Improvement |
|---|---|---|---|
| **MAE** | $1,161.26 | $1,287.66 | 9.8% lower |
| **RMSE** | $1,947.00 | $2,468.29 | 21.1% lower |
| **R²** | 0.5354 | 0.2533 | 111.3% higher |
| **MAPE** | 48.8% | 52.7% | 3.9pp lower |

| Detail | Value |
|---|---|
| **Dataset** | 188,318 claims (Allstate Claims Severity, Kaggle) |
| **Features** | 130 (116 categorical + 14 continuous) |
| **Target** | `loss` (claim severity in dollars) |
| **Target transformation** | `log1p` (skewness 3.79 -> 0.10) |
| **Preprocessing** | Label encoding (116 categorical features) |
| **Train/test split** | 80/20 (random_state=42) |
| **Top 5 features** | cat80, cat79, cat12, cat87, cat101 |

**Business impact** (estimated on 100K claims/year):
- Error reduction: $126.40 per claim
- Annual value: ~$12.6M in better reserve accuracy

---

## 12. API Reference

### Fraud Detection

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/predict` | Single claim fraud prediction |
| `POST` | `/api/v1/predict/batch` | Batch fraud prediction (max 100) |

### Claims Severity

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/severity/predict` | Single claim severity prediction |
| `POST` | `/api/v1/severity/predict/batch` | Batch severity prediction (max 100) |
| `GET` | `/api/v1/severity/sample?n=5` | Random sample predictions from dataset (1-20) |
| `GET` | `/api/v1/severity/model-info` | Severity model metadata and performance |

### Chat & Admin

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/chat/message` | Send chat message for claim intake |
| `GET` | `/api/v1/chat/state/{session_id}` | Get chat session state |
| `POST` | `/api/v1/chat/reset/{session_id}` | Reset chat session |
| `GET` | `/api/v1/admin/claims` | Claims case backlog |

### General

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API info |
| `GET` | `/health` | Health check |
| `GET` | `/model-info` | Fraud model metadata |
| `GET` | `/app` | Web UI |
| `GET` | `/docs` | Swagger UI (interactive API docs) |
| `GET` | `/redoc` | ReDoc (alternative API docs) |

---

## 13. License and contact

Internal use only. Contact: Pradeep - AI Team (see API docs).
