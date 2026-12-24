# InsureAI – AI Insurance Customer Assistant

InsureAI is a local enterprise-style insurance customer assistant that gives authenticated customers a conversational interface over fragmented insurance information such as policies, claims, premium payments, coverage, beneficiaries and policy transactions.

The customer does not need to understand SQL, table joins or insurance database terminology. The application authenticates the customer, detects the intent, retrieves only that customer's records using application-owned parameterized SQLAlchemy queries, and converts the approved result into a clear customer-facing answer.

## Problem statement

Insurance organizations maintain large volumes of customer and policy information across relational data including customer profiles, policies, claims, premium payments, beneficiaries, coverage and policy transactions. Customers and support agents should be able to ask natural-language questions such as:

- What is the status of my latest claim?
- How much premium have I paid?
- When is my next premium due?
- What does my policy cover?
- Who are my beneficiaries?
- Show my recent policy activity.

InsureAI solves this by providing a secure conversational access layer over the customer's authorized insurance records.

## Core architecture

```text
                    ┌──────────────────────────────┐
                    │       InsureAI React UI       │
                    │ Dashboard + AI Assistant      │
                    │ Text + Multilingual Voice     │
                    └──────────────┬───────────────┘
                                   │
                       JWT + natural language
                                   │
                    ┌──────────────▼───────────────┐
                    │         FastAPI API           │
                    └──────────────┬───────────────┘
                                   │
              ┌────────────────────▼────────────────────┐
              │ Authentication + Prompt Shield + Safety │
              └────────────────────┬────────────────────┘
                                   │
                         Language + Intent
                                   │
                    ┌──────────────▼───────────────┐
                    │   Authorized Query Engine     │
                    │ Customer ID from JWT only     │
                    └──────────────┬───────────────┘
                                   │
                         Parameterized SQL
                                   │
                    ┌──────────────▼───────────────┐
                    │       SQLite / SQLAlchemy     │
                    │ Customers / Policies / Claims │
                    │ Payments / Coverage / etc.   │
                    └──────────────┬───────────────┘
                                   │
                        Approved structured facts
                                   │
                    ┌──────────────▼───────────────┐
                    │   Response Presentation Layer │
                    │ Natural answer + UI metadata  │
                    └──────────────┬───────────────┘
                                   │
                     ┌─────────────┴─────────────┐
                     │                           │
              NVIDIA grounded LLM         Deterministic fallback
                     │                           │
                     └─────────────┬─────────────┘
                                   │
                         Customer-facing answer
                                   │
                ┌──────────────────┴──────────────────┐
                │                                     │
             Text UI                         Optional voice output
                                                  │
                                           Sarvam Bulbul v4 Flash

Voice input:
Browser microphone → Sarvam Saaras v4 (`transcribe`) → detected language
→ same-language `/api/query` → same-language answer → TTS
```

## Security model

The system intentionally does **not** use:

```text
Customer → LLM → arbitrary SQL → database
```

It uses:

```text
Customer → JWT → approved intent → fixed query handler
         → customer_id from JWT → database
         → approved presentation data → grounded response
```

The LLM never receives database access and never generates SQL. `/api/query` does not return raw database dictionaries or ORM objects.

## Technology stack

- Frontend: React 19 + Vite
- Backend: FastAPI
- ORM: SQLAlchemy 2
- Database: SQLite
- Authentication: JWT
- LLM: NVIDIA OpenAI-compatible endpoint, optional
- STT: Sarvam Saaras v4, primary
- TTS: Sarvam Bulbul v4 Flash, primary for supported languages
- French TTS: browser/native French speech synthesis fallback
- Observability: optional Langfuse
- Testing: pytest

## Supported languages

| Language | Text | Sarvam STT | Sarvam TTS | Fallback TTS |
|---|---|---|---|---|
| English | Yes | Yes | Yes | Browser |
| Hindi | Yes | Yes | Yes | Browser |
| Telugu | Yes | Yes | Yes | Browser |
| Tamil | Yes | Yes | Yes | Browser |
| French | Yes | Yes/auto-detected when supported by Saaras | No in Bulbul v4 Flash language list | Browser French voice |

Saaras v4 is used in `transcribe` mode. Sarvam documents `transcribe` as transcription in the original language, while `translate` translates speech to English. Saaras REST accepts WebM and has a 30-second synchronous request limit.

Bulbul v4 Flash uses explicit language codes such as `en-IN`, `hi-IN`, `ta-IN` and `te-IN` and requires an explicit speaker.

## Folder structure

```text
InsureAI_Insurance_Assistant_FINAL/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── test_sarvam.py
│   ├── evaluate.py
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── api/routes.py
│   │   ├── db/session.py
│   │   ├── db/models.py
│   │   ├── db/seed.py
│   │   └── services/
│   │       ├── content_safety.py
│   │       ├── intent.py
│   │       ├── llm.py
│   │       ├── languages.py
│   │       ├── multiligual_response.py
│   │       ├── observability.py
│   │       ├── prompt_shield.py
│   │       ├── query_engine.py
│   │       ├── response.py
│   │       ├── sarvam_service.py
│   │       ├── security_events.py
│   │       └── voice.py
│   └── tests/
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── styles.css
│       └── voice.js
└── docs/
```

## Windows PowerShell setup

### 1. Extract the ZIP

Extract the project somewhere convenient, for example:

```powershell
cd C:\Users\<YOUR_USER>\Desktop
```

Then enter the project:

```powershell
cd .\InsureAI_Insurance_Assistant_FINAL
```

### 2. Create the backend virtual environment

```powershell
cd .\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Create `.env`

```powershell
Copy-Item .env.example .env
```

Open it:

```powershell
notepad .env
```

Set at minimum:

```env
SECRET_KEY=replace-with-a-long-random-local-secret
SARVAM_API_KEY=YOUR_SARVAM_API_KEY
SARVAM_STT_MODEL=saaras:v4
SARVAM_TTS_MODEL=bulbul:v4-flash
SARVAM_TTS_SPEAKER=simran_en_customer
```

For grounded NVIDIA responses, also configure:

```env
NVIDIA_API_KEY=YOUR_NVIDIA_API_KEY
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=YOUR_VALID_NVIDIA_MODEL
```

Never put these secrets into React or commit `.env`.

### 5. Create/reset the SQLite database

From `backend`:

```powershell
python -m app.db.seed

The seed command is idempotent: it creates the schema and populates a missing/empty database, but it never wipes an existing populated database. The default SQLite database is stored at `backend/insurance_ai.db` regardless of the current working directory.
```

This recreates the database and synthetic insurance records.

### 6. Verify Python imports

```powershell
python -c "import app.main; print('Backend import OK')"
```

### 7. Start FastAPI

```powershell
uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

Swagger:

```text
http://127.0.0.1:8000/docs
```

### 8. Start the React frontend

Open a second PowerShell window:

```powershell
cd C:\Users\<YOUR_USER>\Desktop\InsureAI_Insurance_Assistant_FINAL\frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Demo credentials

```text
Customer: CUST1001
Password: Demo@123
```

Other seeded customers:

```text
CUST1002
CUST1003
CUST1004
CUST1005
```

All use:

```text
Demo@123
```

## Important API endpoints

### Authentication

```text
POST /api/auth/login
```

### Customer dashboard

```text
GET /api/customer/dashboard
Authorization: Bearer <JWT>
```

### Natural-language insurance query

```text
POST /api/query
Authorization: Bearer <JWT>
```

Example body:

```json
{
  "question": "What is the status of my latest claim?",
  "language": "en",
  "response_mode": "text"
}
```

The response contains:

- `answer`: natural customer-facing answer
- `structured`: UI-safe presentation model
- `intent`
- `language`
- `request_id`
- `trace_id`
- `latency_ms`

It intentionally does **not** return raw query data.

### Voice transcription

```text
POST /api/voice/transcribe
Authorization: Bearer <JWT>
X-Language: <selected-language>
```

The frontend records WebM/Opus and sends the original file. Sarvam Saaras v4 auto-detects the language and uses `mode="transcribe"`.

### Voice synthesis

```text
POST /api/voice/synthesize
Authorization: Bearer <JWT>
```

Body:

```json
{
  "text": "Your latest claim is currently under review.",
  "language": "en"
}
```

For supported languages, the backend returns base64 WAV audio from Sarvam. French returns a controlled browser-fallback instruction rather than English audio.

### System status

```text
GET /api/system/status
```

### Health

```text
GET /health
```

## Voice testing

1. Log into InsureAI.
2. Select Hindi, Telugu, Tamil or English.
3. Select `Text + voice`.
4. Click the microphone button.
5. Speak for less than 30 seconds.
6. Stop recording.
7. Verify the transcript appears in the language you spoke.
8. Verify the same language is selected after detection.
9. Verify the AI answer is in that language.
10. Verify the audio response is in that language.
11. Select French and test text + voice. French text remains French; if Sarvam TTS is unavailable for French, browser French speech synthesis is used.

### Real Sarvam smoke test

From `backend`:

```powershell
python test_sarvam.py
```

If configured correctly it creates `sarvam_test_output.wav`. The API key is never printed.

## Testing

Testing is a developer/terminal activity; there is no test dashboard inside the customer application. Every automated test is classified as either `functional` or `non_functional`.

From `backend`, run the normal suite:

```powershell
pytest
```

Generate the complete InsureAI HTML test/quality report and coverage in one command:

```powershell
pytest --cov=app --cov-branch --cov-report=term-missing --cov-report=html --html=../pytest-report.html --self-contained-html
```

Outputs:

- `../pytest-report.html` — project-root InsureAI test and quality report generated from the actual Pytest session.
- `backend/htmlcov/index.html` — detailed coverage.py report.

The dashboard shows pass percentage, an outcome chart, backend statement and branch coverage, and the functional and non-functional test counts. The pass percentage uses all recorded outcomes, including skips. The coverage card links to the detailed coverage report, and the pytest-html results table below the dashboard supports filtering and expanding individual tests. A compatibility renderer produces the dashboard in environments without pytest-html.

The suite covers authentication, customer data isolation, dashboard data, insurance queries, intent detection, multilingual behavior, voice validation, database integrity, Prompt Shield, content safety, guardrails, HTTP/SSL configuration, LLM fallback behavior, observability and Sarvam integration behavior.

## Example customer questions

English:

- What policies do I have?
- What is the status of my latest claim?
- How much premium have I paid?
- How much premium is pending?
- When is my next premium due?
- Show my payment history.
- What does my insurance cover?
- Who are my beneficiaries?
- Show my recent policy activity.

Hindi, Telugu and Tamil intent patterns are also supported in the intent engine.

## Troubleshooting

### `Not authenticated`

Protected endpoints require:

```text
Authorization: Bearer <JWT>
```

Login first through the UI or `/api/auth/login`.

### NVIDIA connection failure

InsureAI automatically falls back to deterministic customer-facing response formatting. The database and assistant remain usable.

### Sarvam 403

Check `SARVAM_API_KEY` in `backend/.env`. Do not put the key in frontend files.

### Sarvam 429

The service rate limit has been reached. Wait and retry. The application does not expose the key or raw provider error to the customer.

### STT says no speech was detected

- Ensure the microphone permission is allowed.
- Speak clearly and keep the recording under 30 seconds.
- Check that the browser produced a non-empty WebM recording.

### French voice output

Bulbul v4 Flash's documented language-code list does not include French. InsureAI therefore uses browser/native French speech synthesis instead of incorrectly speaking French text through an English voice.

## Security notes

- API keys are loaded only from backend environment variables.
- JWTs are required for customer data APIs.
- Customer ID is taken from the verified JWT, not from the user's question.
- SQL is application-owned and parameterized.
- LLMs never execute SQL.
- Raw database results are not returned by `/api/query`.
- Password hashes are never returned.
- Security events are logged without passwords, JWTs or API keys.
- `.env`, databases, virtual environments, logs and generated audio are ignored by Git.

## Design reference

The frontend is an original InsureAI design inspired by common enterprise health-insurance UX patterns: strong hero section, trust/benefit messaging, clear policy hierarchy, support-oriented CTAs and a prominent conversational assistant. It does not reproduce Tata AIG branding, logos, proprietary copy or assets.

## Langfuse tracing

Set `LANGFUSE_ENABLED=true`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_BASE_URL` in `backend/.env`, then restart the API. Use the URL for your Langfuse region or self-hosted instance. The backend uses Langfuse Python SDK 5.3.0 and flushes pending traces on shutdown.

On Windows, the Langfuse REST client and OpenTelemetry exporter use the operating system's trusted certificates together with Python's bundled CA certificates. This supports corporate HTTPS interception when its CA is installed in the system trust store. Certificate verification stays enabled for Langfuse. An explicitly configured `OTEL_EXPORTER_OTLP_TRACES_CERTIFICATE` or `OTEL_EXPORTER_OTLP_CERTIFICATE` is respected. When automatically generated, the public CA bundle is stored temporarily in the ignored backend logs directory and removed after tracing shuts down. Select the configured project, environment `local`, and a recent time range in the Langfuse dashboard when checking demo traces.

Each `/api/query` call creates one `answer-insurance-question` trace with nested intent, retrieval, composition, and optional NVIDIA generation observations. The response `trace_id` is the Langfuse trace ID when tracing is enabled; `request_id` remains available for local log correlation. The generation records the model and token counts when the provider returns usage. Traces use a pseudonymous user ID and include only lengths, intent, language, record counts, and timing. Customer questions, answers, policy data, and credentials are not exported to Langfuse.

## Running Tests

Tests are developer-only and are not exposed through the customer application. From the `backend` directory run:

```powershell
pytest
```

For coverage:

```powershell
pytest --cov=app --cov-report=term-missing --cov-report=html
```

The standard HTML coverage report is generated at `backend/htmlcov/index.html`. Coverage artifacts are ignored by Git and are not packaged into the project ZIP.

## AI Safety and Guardrails

Runtime security remains part of the application and includes Prompt Shield, Content Safety, input validation, customer-scope enforcement, output guardrails, credential protection, and parameterized customer-scoped database access. Security tests remain in `backend/tests/` and run through normal Pytest execution.

