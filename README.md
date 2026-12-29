# TestGenius AI

**AI-Powered Multi-Agent Web Application Test Case Generator and Intelligent Software Testing Platform**

TestGenius AI is a full-stack, multi-agent software testing SaaS platform built with **React + TypeScript + Vite + Tailwind CSS** on the frontend and **Python + FastAPI + SQLAlchemy + SQLite + Playwright + BeautifulSoup** on the backend.

---

## Key Capabilities

1. **Enterprise SaaS Dashboard** — Real SQLite-backed KPIs, test case & risk distribution charts, element coverage trends, agent execution activity, and latest reports.
2. **Secure Website URL Analyzer** — HTTP/HTTPS validation, strict SSRF protection (blocks localhost, loopback, link-local/metadata, and private IP ranges across DNS & redirects), isolated Playwright Chromium sessions, DOM extraction, and Desktop/Tablet/Mobile screenshots.
3. **Intelligent Webpage Element Detection** — Detects inputs, email/password/search fields, buttons, submit buttons, checkboxes, radio buttons, dropdowns, forms, navigation links, textareas, images, headings, and labels with CSS selectors and filterable inspection.
4. **Master AI Orchestrator & 10 Specialized Agents**:
   - Agent 1: Website Analysis Agent
   - Agent 2: UI Detection Agent
   - Agent 3: Functional Analysis Agent
   - Agent 4: Security Review Agent (passive header & hygiene checks)
   - Agent 5: Test Case Generation Agent (Positive, Negative, Functional, Edge)
   - Agent 6: Risk Prioritization Agent (High / Medium / Low + rationale)
   - Agent 7: Test Coverage Agent (Detected Element Coverage)
   - Agent 8: Accessibility Agent (indicator checks, non-WCAG certification)
   - Agent 9: Automation Agent (Playwright Python scripts)
   - Agent 10: Report Generation Agent
5. **Test Case Generator & Management** — Full CRUD, search/filter/sort, tester notes, execution status (`Not Executed`, `Pass`, `Fail`, `Blocked`) separated from scenario definitions, plus Duplicate Detection & Merge.
6. **Smart Element Coverage Analyzer** — Calculates `(Covered Elements / Total Eligible Elements) × 100`, renders a type-level coverage heatmap, and generates targeted scenarios for uncovered elements.
7. **Visual AI, Accessibility & Responsive Testing** — Visual layout heuristics with session screenshot pixel-diff comparison, automated accessibility indicator checks, and Desktop/Tablet/Mobile viewport checks.
8. **AI Bug Prediction & API Scenario Discovery** — Predictive risk indicators from DOM & execution history (distinct from confirmed bugs) and read-only API scenario suggestions from publicly linked docs/forms.
9. **Playwright Automation Script Generator & Safe Runner** — Preview, edit, download `.py` scripts, and execute explicitly approved scripts in isolated processes.
10. **Website Change Detection & Self-Healing Selectors** — Compares DOM snapshots across runs and suggests reviewed selector updates.
11. **Synthetic Test Data Generator, Context-Grounded AI Chatbot & Excel/PDF Reports** — Powered by OpenPyXL, Pandas, and ReportLab.

---

## Project Structure

```text
test genuies/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── agents/          # Master orchestrator + 10 specialized agents
│   │   ├── routes/          # FastAPI REST endpoints
│   │   ├── services/        # Analyzer, element detector, coverage, visual, a11y, exports
│   │   └── utils/           # SSRF & URL security guard
│   ├── tests/
│   │   └── test_api.py
│   ├── seed_demo.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   └── package.json
└── README.md
```

---

## Windows PowerShell Installation Commands

```powershell
# 1. Backend setup
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
Copy-Item .env.example .env

# 2. (Optional) Seed realistic sample analysis data into SQLite
python seed_demo.py

# 3. Frontend setup
cd ..\frontend
npm install --legacy-peer-deps
```

---

## Windows PowerShell Execution Commands

Open two PowerShell terminals:

**Terminal 1 — Start FastAPI Backend (Port 8000):**
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — Start React Vite Frontend (Port 5173):**
```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.
FastAPI interactive Swagger API docs are available at `http://127.0.0.1:8000/docs`.

---

## AI Configuration (Live LLM vs. Mock Fallback)

- By default (`LLM_PROVIDER=mock`), TestGenius AI runs in **explicitly labeled `MOCK FALLBACK` mode** using deterministic element-driven QA analysis.
- To enable live LLM reasoning (OpenAI, Google Gemini, or OpenAI-compatible endpoints), update `backend/.env` or configure via the **Settings** page in the UI:
  ```env
  LLM_PROVIDER=openai
  LLM_API_KEY=your_api_key_here
  LLM_MODEL=gpt-4o-mini
  LLM_BASE_URL=https://api.openai.com/v1
  ```

---

## Testing Instructions

Run backend unit & API integration tests:
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

Run frontend TypeScript check & production build:
```powershell
cd frontend
npm run build
```

---

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dashboard` | Real DB dashboard statistics & charts |
| POST | `/api/analyze` | Validate URL, scan DOM with Playwright, run orchestrator |
| GET | `/api/analysis/{id}` | Fetch analysis metadata & counts |
| GET | `/api/elements/{id}` | List detected elements with optional type filter |
| POST | `/api/agents/run/{id}` | Run all 10 specialized AI agents |
| GET | `/api/agents/status/{id}` | Get agent execution status & logs |
| POST | `/api/testcases/generate/{id}` | Generate test cases |
| GET/PUT/DELETE | `/api/testcases/{id}` | Manage test cases & execution statuses |
| GET | `/api/coverage/{id}` | Calculate element-based test coverage |
| GET | `/api/accessibility/{id}` | Accessibility indicator issues |
| GET | `/api/visual/{id}` | Visual heuristic findings & screenshot compare |
| GET | `/api/responsive/{id}` | Desktop, Tablet & Mobile checks |
| GET | `/api/risk/{id}` | Risk prioritization distribution |
| GET | `/api/bugs/{id}` | Predictive bug risk indicators |
| POST | `/api/automation/generate/{id}` | Generate Playwright scripts |
| POST | `/api/automation/execute/{id}` | Execute explicitly approved script |
| GET | `/api/changes/{id}` | Snapshot diff & self-healing suggestions |
| POST | `/api/chat` | Context-grounded QA testing chatbot |
| GET | `/api/history` | Analysis history |
| GET | `/api/reports/{id}` | Structured report summary |
| GET | `/api/export/excel/{id}` | Download `.xlsx` workbook |
| GET | `/api/export/pdf/{id}` | Download `.pdf` report |
| GET | `/api/export/coverage/{id}` | Download `.json` element coverage report |
| GET | `/api/export/accessibility/{id}` | Download `.json` accessibility indicator report |
| GET | `/api/export/visual/{id}` | Download `.json` visual heuristic report |
| GET | `/api/export/automation/{id}` | Download `.zip` bundle of Playwright scripts |

---

## Architecture & Security Overview

- **Multi-Agent Pipeline**: `POST /api/analyze` validates the URL via `app/utils/security.py` (blocking localhost, loopback, link-local metadata, private CIDRs, and unsafe redirects), launches an isolated Playwright Chromium session, captures Desktop/Tablet/Mobile viewports, extracts DOM elements via BeautifulSoup, and runs `run_master_orchestrator()` across all 10 specialized agents (`Website`, `UI`, `Functional`, `Security`, `Test Generation`, `Risk Prioritization`, `Coverage`, `Accessibility`, `Automation`, `Report Generation`).
- **Persistence**: SQLAlchemy ORM (`app/models.py`) manages 18 relational tables in SQLite (`testgenius.db`), keeping generated test case definitions (`test_cases`) separate from execution runs (`test_execution_results`).
- **Safe Automation**: Generated Playwright scripts are never auto-executed; execution requires explicit approval (`approve_execution=True` or `is_approved=True`) and runs in an isolated process with strict timeouts.
