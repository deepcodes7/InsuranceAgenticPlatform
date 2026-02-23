# Fraud Probability Calculation Flow Diagram

This document illustrates the end-to-end flow of how fraud probability is calculated, starting from a user entering information in the chat window and ending with the fraud probability being displayed in the admin view.

---

## Flow Overview

```
User Chat Window → API Endpoint → Claim Intake Agent → LLM Service → Claim Service → Fraud Service → Admin View
```

---

## Step-by-Step Flow with Code Snippets

### Step 1: User Enters Information in Chat Window

**Location:** `app/web/static/js/app.js`

The user types a message in the chat interface and submits it. The frontend JavaScript captures the message and sends it to the API.

```javascript
// app/web/static/js/app.js (lines 226-244)
form.addEventListener('submit', function (e) {
  e.preventDefault();
  var text = (input.value || '').trim();
  if (!text) return;

  appendMessage('user', text);
  input.value = '';

  var sessionId = getSessionId();
  var submitBtn = form.querySelector('button[type="submit"]');
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = 'Sending…';
  }

  fetch('/api/v1/chat/message', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message: text }),
  })
```

**What happens:**
- User message is captured from the input field
- Session ID is retrieved (or generated)
- POST request is sent to `/api/v1/chat/message` with `session_id` and `message`

---

### Step 2: Chat API Endpoint Receives Request

**Location:** `app/api/v1/endpoints/chat.py`

The FastAPI endpoint receives the POST request and delegates to the ClaimIntakeAgent.

```python
# app/api/v1/endpoints/chat.py (lines 24-54)
@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """
    Send a message in the claim intake conversation.

    The agent will extract claim details from natural language, ask for
    missing information (e.g. day of week, accident area, police report,
    witness), and run fraud prediction when the claim is complete.
    """
    session_id = _session_id(request)
    if not (request.message and request.message.strip()):
        raise HTTPException(status_code=400, detail="Message is required")

    logger.debug(
        "[chat] POST /message session_id=%s message_len=%d",
        session_id,
        len(request.message.strip()),
    )
    result = await claim_agent.process_message(session_id, request.message.strip())
    logger.debug(
        "[chat] response status=%s reply_len=%d has_prediction=%s",
        result["status"],
        len(result["reply"]),
        result.get("prediction") is not None,
    )
    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        status=result["status"],
        prediction=result.get("prediction"),
    )
```

**What happens:**
- Validates the request (message must not be empty)
- Generates or uses existing session ID
- Calls `claim_agent.process_message()` with session ID and message
- Returns `ChatResponse` with reply, status, and optional prediction

---

### Step 3: Claim Intake Agent Processes Message

**Location:** `app/agents/claim_intake_agent.py`

The agent manages the conversational flow: retrieves or creates a session, appends the user message, and calls the LLM service.

```python
# app/agents/claim_intake_agent.py (lines 24-46)
async def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
    """
    1. Get or create session, append user message.
    2. Call LLM with full conversation; LLM asks for missing info or returns CLAIM_JSON.
    3. If CLAIM_JSON returned, validate and run prediction.
    4. Return reply, status, and optional prediction.
    """
    session = chat_service.get_session(session_id)
    is_first = session is None
    if is_first:
        session = chat_service.create_session(session_id)
        logger.info("[claim_agent] new conversation session_id=%s message_len=%d", session_id, len(message))
    else:
        logger.debug("[claim_agent] message received session_id=%s message_len=%d message_count=%d", session_id, len(message), len(session.messages))

    session.messages.append(Message(role="user", content=message))
    openai_messages = [{"role": m.role, "content": m.content} for m in session.messages]
    logger.debug("[claim_agent] calling LLM message_count=%d", len(openai_messages))

    result = await llm_service.chat_turn(
        system_prompt=CLAIM_INTAKE_SYSTEM_PROMPT,
        messages=openai_messages,
    )
```

**What happens:**
- Retrieves existing session or creates a new one via `chat_service`
- Appends user message to session history
- Converts messages to OpenAI format
- Calls `llm_service.chat_turn()` with system prompt and conversation history

---

### Step 4: LLM Service Extracts Claim Information

**Location:** `app/services/llm_service.py`

The LLM service sends the conversation to GPT-4o and extracts structured claim data from the response.

```python
# app/services/llm_service.py (lines 56-125)
async def chat_turn(
    self,
    system_prompt: str,
    messages: List[Dict[str, str]],
) -> Dict[str, Any]:
    """
    Send conversation to GPT-4o and get reply plus optional extracted claim.

    Args:
        system_prompt: System instruction for the assistant.
        messages: List of {"role": "user"|"assistant", "content": "..."}.

    Returns:
        {
            "reply": str,  # natural language reply (without CLAIM_JSON line)
            "collected_fields": dict | None,  # if CLAIM_JSON was present and valid
        }
    """
    # ... OpenAI API call ...
    try:
        response = await self.client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=openai_messages,
            temperature=0.4,
            max_tokens=1024,
        )
        content = (response.choices[0].message.content or "").strip()
    except Exception as e:
        logger.exception("[llm] OpenAI API error: %s", e)
        return {
            "reply": "Sorry, I couldn't process that. Please try again.",
            "collected_fields": None,
        }

    collected = self._parse_claim_json_from_response(content)
    # ... parse CLAIM_JSON from response ...
    return {"reply": reply or content, "collected_fields": collected}
```

**What happens:**
- Sends conversation to OpenAI GPT-4o with system prompt
- LLM responds with natural language and optionally includes `CLAIM_JSON: {...}`
- Parses `CLAIM_JSON` from response if present
- Returns reply text and extracted claim fields (or None if not complete)

**System Prompt** (`app/prompts/system_prompts.py`):
- Instructs LLM to collect required claim fields through conversation
- Asks for missing information (day of week, accident area, police report, witness)
- When all fields are collected, outputs `CLAIM_JSON: {...}` with structured data

---

### Step 5: Claim Service Validates and Normalizes Data

**Location:** `app/services/claim_service.py`

When `CLAIM_JSON` is present, the agent calls `claim_service.process_claim()` to validate and normalize the data.

```python
# app/agents/claim_intake_agent.py (lines 63-66)
if collected:
    logger.info("[claim_agent] claim complete, calling claim_service.process_claim")
    try:
        prediction = claim_service.process_claim(collected)
        status = "complete"
```

**Claim Service Processing** (`app/services/claim_service.py` lines 175-225):

```python
def process_claim(self, claim_fields: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply defaults, validate against ClaimInput, run fraud prediction.

    Args:
        claim_fields: Dict of claim fields (from LLM or form).

    Returns:
        Fraud prediction result plus claim_id.
    """
    logger.info("[claim_flow] START process_claim input_keys=%d", len(claim_fields))

    fields = self._ensure_claim_id(claim_fields)      # Generate claim_id if missing
    fields = self._apply_defaults(fields)             # Apply defaults (DriverRating=2, etc.)
    fields = self._coerce_types(fields)               # Convert strings to int/float
    fields = self._normalize_categoricals(fields)      # Normalize categories (Urban/Rural, Yes/No)
    fields = self._fill_missing_from_example(fields)  # Fill any remaining gaps

    try:
        claim = ClaimInput.model_validate(fields)     # Validate with Pydantic model
        logger.info("[claim_flow] step=validate SUCCESS claim_id=%s", claim.claim_id)
    except Exception as e:
        logger.warning("[claim_flow] step=validate FAILED: %s", e)
        raise ValueError(f"Invalid claim data: {e}") from e

    claim_dict = claim.model_dump(exclude={"claim_id"})
    logger.info(
        "[claim_flow] CALLING fraud_service.predict claim_id=%s",
        claim.claim_id,
    )
    result = fraud_service.predict(claim_dict, claim_id=claim.claim_id)
    result["claim_id"] = claim.claim_id
    
    # Store in backlog for admin view
    self._claims_backlog.append({
        "claim_id": claim.claim_id,
        "filed_at": datetime.now(timezone.utc).isoformat(),
        "result": result["prediction"],
        "risk_level": result["risk_level"],
        "fraud_probability": result["fraud_probability"],
        "recommendation": result.get("recommendation", ""),
        "details": fields,
    })

    return result
```

**What happens:**
1. **Ensure claim_id**: Generates `CLM-2025-{uuid}` if missing
2. **Apply defaults**: Sets defaults like `DriverRating=2`, `PastNumberOfClaims=0`, etc.
3. **Coerce types**: Converts string numbers to int/float
4. **Normalize categoricals**: Normalizes values like "urban" → "Urban", "yes" → "Yes"
5. **Fill missing**: Uses example values for any remaining None fields
6. **Validate**: Validates against `ClaimInput` Pydantic model
7. **Call fraud service**: Passes validated claim to `fraud_service.predict()`
8. **Store in backlog**: Adds claim to in-memory backlog for admin view

---

### Step 6: Fraud Service Calculates Fraud Probability

**Location:** `app/services/fraud_service.py`

The fraud service preprocesses the claim data, runs the XGBoost model, and applies risk assessment rules.

```python
# app/services/fraud_service.py (lines 160-226)
def predict(self, claim_dict: Dict[str, Any], claim_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Run fraud prediction on a single claim.

    Args:
        claim_dict: Claim fields (excluding claim_id).
        claim_id: Optional claim id for logging (not used in model).

    Returns:
        Dict with fraud_probability, prediction, risk_level,
        recommendation, and confidence.
    """
    log_ref = claim_id or claim_dict.get("claim_id", "(no claim_id)")
    logger.info(
        "[fraud_predict] START claim_id=%s model_version=%s input_fields=%d",
        log_ref,
        self.version,
        len(claim_dict),
    )

    # Step 6a: Preprocess claim data
    df_encoded = self._preprocess(claim_dict)
    logger.info(
        "[fraud_predict] PREPROCESS done shape=(%d,%d) feature_count=%d",
        df_encoded.shape[0],
        df_encoded.shape[1],
        len(self.feature_columns),
    )

    # Step 6b: Run XGBoost model prediction
    fraud_prob = float(self.model.predict_proba(df_encoded)[0, 1])
    logger.info(
        "[fraud_predict] RAW_PROBABILITY=%.6f (fraud class probability)",
        fraud_prob,
    )

    # Step 6c: Apply risk assessment rules
    prediction, risk_level, recommendation, confidence = self._assess_risk(fraud_prob)
    logger.info(
        "[fraud_predict] RISK_ASSESSMENT prediction=%s risk_level=%s confidence=%s",
        prediction,
        risk_level,
        confidence,
    )

    result = {
        "fraud_probability": round(fraud_prob, 4),
        "prediction": prediction,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "confidence": confidence,
    }
    return result
```

#### Step 6a: Preprocessing

```python
# app/services/fraud_service.py (lines 74-114)
def _preprocess(self, claim_dict: Dict[str, Any]) -> pd.DataFrame:
    """
    One-hot encode a single claim dict and align columns to match
    the feature set the model was trained on.
    """
    df = pd.DataFrame([claim_dict])

    # One-hot encode categorical columns
    df_encoded = pd.get_dummies(df, drop_first=False)

    # Add any missing columns (categories not present in this claim)
    for col in self.feature_columns:
        if col not in df_encoded.columns:
            df_encoded[col] = 0

    # Keep only required columns in the trained order
    df_encoded = df_encoded[self.feature_columns]
    return df_encoded
```

**What happens:**
- Converts claim dict to pandas DataFrame
- One-hot encodes categorical variables (e.g., `AccidentArea_Urban`, `AccidentArea_Rural`)
- Adds missing feature columns with 0 values
- Reorders columns to match model's expected feature order (122 features)

#### Step 6b: Model Prediction

```python
# app/services/fraud_service.py (line 192)
fraud_prob = float(self.model.predict_proba(df_encoded)[0, 1])
```

**What happens:**
- XGBoost model (`self.model`) runs `predict_proba()` on preprocessed features
- Returns probability of fraud class (index 1)
- Model was trained on 15,420 claims with ROC-AUC of 0.8389

#### Step 6c: Risk Assessment

```python
# app/services/fraud_service.py (lines 120-154)
@staticmethod
def _assess_risk(fraud_prob: float) -> Tuple[str, str, str, str]:
    """
    Apply multi-tier risk rules.

    Returns (prediction, risk_level, recommendation, confidence).
    """
    if fraud_prob >= 0.7:
        return (
            "fraud",
            "high",
            "URGENT: Assign to senior investigator immediately. High fraud indicators detected.",
            "high",
        )
    elif fraud_prob >= 0.5:
        return (
            "fraud",
            "medium",
            "Flag for investigation within 24 hours. Multiple fraud signals present.",
            "medium",
        )
    elif fraud_prob >= 0.3:
        return (
            "suspicious",
            "low",
            "Monitor claim. Review if claim value exceeds $10,000.",
            "low",
        )
    else:
        return (
            "legitimate",
            "low",
            "Auto-approve with standard audit trail. Low fraud risk.",
            "high",
        )
```

**What happens:**
- Applies business rules based on fraud probability:
  - **≥ 0.7**: High risk fraud → urgent investigation
  - **≥ 0.5**: Medium risk fraud → flag for investigation
  - **≥ 0.3**: Suspicious → monitor
  - **< 0.3**: Legitimate → auto-approve
- Returns prediction label, risk level, recommendation, and confidence

---

### Step 7: Result Stored in Backlog

**Location:** `app/services/claim_service.py`

The claim service stores the completed claim with fraud prediction results in the in-memory backlog.

```python
# app/services/claim_service.py (lines 215-223)
self._claims_backlog.append({
    "claim_id": claim.claim_id,
    "filed_at": datetime.now(timezone.utc).isoformat(),
    "result": result["prediction"],
    "risk_level": result["risk_level"],
    "fraud_probability": result["fraud_probability"],
    "recommendation": result.get("recommendation", ""),
    "details": fields,
})
```

**What happens:**
- Claim is appended to `_claims_backlog` list
- Stores: claim_id, timestamp, prediction result, risk level, fraud probability, recommendation, and full claim details

---

### Step 8: Admin View Fetches and Displays Results

**Location:** `app/api/v1/endpoints/admin.py` and `app/web/static/js/app.js`

The admin view fetches claims from the API and displays them in a table.

#### Step 8a: Admin API Endpoint

```python
# app/api/v1/endpoints/admin.py (lines 12-15)
@router.get("/claims")
async def list_claims():
    """Return all completed claims for the admin case backlog."""
    return {"claims": claim_service.get_claims_backlog()}
```

**What happens:**
- GET endpoint returns all claims from `claim_service.get_claims_backlog()`
- Returns list of claims (most recent first)

#### Step 8b: Frontend Fetches and Renders

```javascript
// app/web/static/js/app.js (lines 296-350)
function refreshAdminTable() {
  var tbody = document.getElementById('claims-tbody');
  if (!tbody) return;

  fetch('/api/v1/admin/claims')
    .then(function (res) { return res.json(); })
    .then(function (data) {
      var claims = data.claims || [];
      tbody.innerHTML = '';

      if (claims.length === 0) {
        tbody.innerHTML =
          '<tr id="claims-empty"><td colspan="4" class="claims-empty-cell">No claims filed yet.</td></tr>';
        return;
      }

      claims.forEach(function (c) {
        var tr = document.createElement('tr');
        var filed = new Date(c.filed_at);
        var filedStr = filed.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) +
          ' ' + filed.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        var resultClass = 'result-badge ';
        if (c.result === 'fraud') resultClass += 'result-fraud';
        else if (c.result === 'suspicious') resultClass += 'result-suspicious';
        else resultClass += 'result-legitimate';

        var resultLabel = c.result.charAt(0).toUpperCase() + c.result.slice(1);

        var detailPairs = [];
        var details = c.details || {};
        var showKeys = ['Make', 'Age', 'VehicleCategory', 'AccidentArea', 'Fault',
          'PoliceReportFiled', 'WitnessPresent', 'MaritalStatus', 'BasePolicy'];
        showKeys.forEach(function (k) {
          if (details[k] != null) detailPairs.push('<strong>' + escapeHtml(k) + ':</strong> ' + escapeHtml(String(details[k])));
        });
        var detailHtml = detailPairs.length > 0
          ? detailPairs.join(' &middot; ')
          : '<span class="text-muted">—</span>';

        tr.innerHTML =
          '<td class="cell-id">' + escapeHtml(c.claim_id) + '</td>' +
          '<td>' + escapeHtml(filedStr) + '</td>' +
          '<td><span class="' + resultClass + '">' + escapeHtml(resultLabel) + '</span></td>' +
          '<td class="cell-details">' + detailHtml + '</td>';
        tbody.appendChild(tr);
      });
    })
```

**What happens:**
- Fetches claims from `/api/v1/admin/claims`
- Renders each claim as a table row with:
  - **Claim ID**: Unique identifier
  - **Filed Date**: Formatted timestamp
  - **Result Badge**: Color-coded badge (Fraud/Suspicious/Legitimate) based on `c.result`
  - **Details**: Key claim fields (Make, Age, VehicleCategory, etc.)
- Table automatically refreshes when a new claim is completed (triggered in chat flow)

**Auto-refresh trigger** (from chat flow):

```javascript
// app/web/static/js/app.js (lines 253-255)
if (data.status === 'complete') {
  refreshAdminTable();
}
```

When a claim is completed, the admin table refreshes automatically to show the new claim with its fraud probability.

---

## Complete Flow Summary

1. **User Input** → User types message in chat window
2. **API Endpoint** → `/api/v1/chat/message` receives POST request
3. **Claim Agent** → Manages session, appends message, calls LLM service
4. **LLM Service** → GPT-4o extracts claim fields from conversation, returns `CLAIM_JSON` when complete
5. **Claim Service** → Validates, normalizes, applies defaults, fills missing fields
6. **Fraud Service** → Preprocesses (one-hot encoding), runs XGBoost model, applies risk rules
7. **Backlog Storage** → Claim stored with fraud probability, risk level, and recommendation
8. **Admin View** → Fetches claims from `/api/v1/admin/claims` and displays in table with fraud probability

---

## Key Components

- **Frontend**: `app/web/static/js/app.js` - Chat UI and admin table
- **API Endpoints**: `app/api/v1/endpoints/chat.py`, `app/api/v1/endpoints/admin.py`
- **Agent**: `app/agents/claim_intake_agent.py` - Orchestrates conversation flow
- **Services**:
  - `app/services/chat_service.py` - Session management
  - `app/services/llm_service.py` - OpenAI integration
  - `app/services/claim_service.py` - Claim validation and normalization
  - `app/services/fraud_service.py` - Fraud prediction (XGBoost model)
- **Model**: XGBoost classifier (ROC-AUC: 0.8389, 122 features)

---

## Data Flow Diagram

```
┌─────────────────┐
│  User Chat UI   │
│  (JavaScript)   │
└────────┬────────┘
         │ POST /api/v1/chat/message
         ▼
┌─────────────────┐
│  Chat Endpoint  │
│  (FastAPI)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ClaimIntakeAgent│
│  (Orchestrator) │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌─────────┐ ┌──────────┐
│ChatService│ │LLMService│
│(Session) │ │(GPT-4o) │
└─────────┘ └────┬─────┘
                 │ CLAIM_JSON
                 ▼
         ┌───────────────┐
         │ ClaimService  │
         │ (Validate &   │
         │  Normalize)   │
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ FraudService  │
         │ (Preprocess → │
         │  XGBoost →    │
         │  Risk Rules)  │
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ Claims Backlog│
         │ (In-Memory)   │
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ Admin API     │
         │ GET /claims   │
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ Admin View    │
         │ (Table with   │
         │  Fraud Prob)  │
         └───────────────┘
```

---

## Example Flow

**User Message:**
> "I was in a car accident last Friday in the city. My Honda was hit by another driver."

**Flow:**
1. LLM asks for missing info: "Was a police report filed? Was there a witness?"
2. User responds: "Yes, police report was filed. No witness."
3. LLM collects all fields, outputs `CLAIM_JSON: {...}`
4. ClaimService validates and normalizes data
5. FraudService calculates fraud probability: 0.4523
6. Risk assessment: Medium risk fraud → "Flag for investigation within 24 hours"
7. Result stored in backlog with `fraud_probability: 0.4523`
8. Admin view displays claim with fraud badge and probability

---

## Notes

- **Model Loading**: XGBoost model is loaded at application startup via `fraud_service.load_model()`
- **Session Management**: Chat sessions are stored in-memory (not persisted)
- **Backlog Storage**: Claims backlog is in-memory (resets on server restart)
- **Error Handling**: Validation errors and prediction failures are caught and logged
- **User Experience**: Fraud results are NOT shown to end users; only empathetic confirmation message is displayed
