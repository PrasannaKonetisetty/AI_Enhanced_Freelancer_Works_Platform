# AI-Enhanced Freelancer Works Platform — Phase 1 + Phase 2

A full-stack freelancer marketplace using HTML, CSS, JavaScript, FastAPI and PostgreSQL, extended with Generative AI and an Agentic AI workflow.

## Phase 2 features implemented

### Generative AI
- Project proposal generator, grounded in the signed-in freelancer's saved skills, bio and experience plus the selected project's requirements.
- Freelancer profile-summary generator using saved profile facts.
- Project description, client communication and portfolio-description generation endpoint.
- Every generated draft is editable and marked as requiring review.
- Uses an OpenAI-compatible chat-completions API when `OPENAI_API_KEY` is configured.
- If no API key is configured, it uses a clearly identified contextual-template fallback. This fallback is not represented as an LLM response. No paid API is required to run and test the application.

### Agentic AI
- Freelancer-to-project recommendations based on real database records.
- Client-to-freelancer recommendations for a project owned by the signed-in client.
- Matching explanation includes matched skills, skill gaps, experience, availability, preferred project categories, budget preferences and relevant portfolio evidence.
- Multi-step application assistant: retrieve profile -> retrieve open projects -> compare requirements -> rank recommendations -> draft proposal -> show draft for review.
- Application submission is a separate endpoint and requires explicit approval. The agent never submits automatically.
- Client hiring decisions remain under client control.

## Project structure

- `Frontend/` — HTML, CSS, JavaScript and dashboard UI
- `Backend/app/routes/` — REST API routes, including `genai.py` and `agentic.py`
- `Backend/app/services/` — security, matching and generation services
- `Backend/app/schemas/` — request/response validation
- `Database/` — PostgreSQL schema and sample SQL scripts
- `GenAI/` — prompt design and module notes
- `AgenticAI/` — agent workflow and tool documentation
- `.env.example` — environment template (copy to `.env`)

## Requirements

- Python 3.10 or newer (Python 3.11 recommended)
- PostgreSQL 14 or newer
- Windows PowerShell or a terminal
- A modern browser

## Start from scratch — Windows PowerShell

Run these commands from the main project folder (the folder containing `README.md`).

### 1. Create the PostgreSQL database

Open pgAdmin -> Query Tool connected to your PostgreSQL server and run:

```sql
CREATE DATABASE freelancer_platform;
```

If the database already exists, do not create it again. Open the `freelancer_platform` database and execute `Database/create_tables.sql` if you want to create tables manually. The FastAPI app also runs SQLAlchemy `create_all()` at startup to create missing tables; it does not delete existing data.

### 2. Create and configure `.env`

```powershell
Copy-Item .env.example .env
notepad .env
```

Set your own PostgreSQL password in `DATABASE_URL`. Example format:

```text
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/freelancer_platform
SECRET_KEY=replace_with_a_long_random_secret_key
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.openai.com/v1
```

Important:
- Replace `YOUR_POSTGRES_PASSWORD`; do not type the example literally.
- Leave `OPENAI_API_KEY` blank if you do not have a paid API key. The app still runs with the transparent contextual-template fallback.
- Never share or commit your real `.env` file.

### 3. Create a virtual environment

```powershell
py -3.11 -m venv .venv
```

If Python 3.11 is not installed, use `python -m venv .venv`.

### 4. Activate it

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation in this terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 6. Start the backend

```powershell
python -m uvicorn app.main:app --app-dir Backend --host 127.0.0.1 --port 8000 --reload
```

Keep this terminal open. A successful start should show that Uvicorn is running on `http://127.0.0.1:8000`.

### 7. Open the application

- Frontend: http://127.0.0.1:8000/
- Swagger API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

Do not open the HTML file by double-clicking it. Open it through the FastAPI URL so `/api` requests work.

## 20-minute smoke-test sequence

1. Register a Freelancer account from the homepage.
2. In the freelancer dashboard, save a headline, bio, skills (comma-separated, e.g. `Python, FastAPI, PostgreSQL`), experience, availability, preferred categories and budget preferences.
3. Register a second account as Client in a private/incognito browser window (or log out and register).
4. Post an open project. Use skills that overlap the freelancer's saved skills.
5. In the client dashboard, click **AI recommend freelancers** for that project. Check the score, matched skills and skill gaps.
6. Log in as the freelancer.
7. Click **Generate profile summary**. Review and edit the draft.
8. Click **Find matching projects**. The agent retrieves open projects and ranks them against the saved profile.
9. Click **Prepare proposal** on a recommended project. Review and edit the proposal.
10. Click **I approve — submit application** and confirm. This explicit approval is required.
11. Log in as the client and review the application. Use Review, Hire or Reject to make the hiring decision.

## Phase 2 API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/genai/generate` | Generate proposal/profile/project/client/portfolio content |
| POST | `/api/agentic/recommendations` | Rank open projects for the signed-in freelancer |
| POST | `/api/agentic/prepare-application/{project_id}` | Run matching workflow and prepare a proposal draft |
| POST | `/api/agentic/submit-application/{project_id}` | Submit only after explicit approval |
| GET | `/api/agentic/projects/{project_id}/freelancers` | Recommend freelancers for the signed-in client's project |

All endpoints require a valid login token and the appropriate role. Use Swagger's **Authorize** button with the access token returned by `/api/auth/login` or `/api/auth/register`.

## Troubleshooting

- **`DATABASE_URL is missing`**: ensure `.env` exists in the project root (same level as README) and has a valid `DATABASE_URL`.
- **Connection refused / could not connect to PostgreSQL**: start the PostgreSQL service and verify host, port, database name and password.
- **Password authentication failed**: correct the password in `.env`.
- **`uvicorn` not recognized**: activate `.venv`, then use `python -m uvicorn ...` exactly as shown.
- **Port 8000 already in use**: run with `--port 8001` and open `http://127.0.0.1:8001`.
- **LLM key/quota error**: clear `OPENAI_API_KEY` in `.env` to use the contextual-template fallback. A provider key with exhausted credits cannot be fixed by code.
- **Already applied**: the API prevents duplicate applications to the same project.

## Testing

From the project root with the virtual environment activated:

```powershell
python -m compileall Backend/app
python -m pytest Backend/tests -q
```

The test suite includes basic service tests. Full API integration tests require a running PostgreSQL database configured in `.env`.

## Security and limitations

- Passwords remain hashed; access is role-checked.
- AI generation uses only submitted context and the freelancer's stored profile facts; it is instructed not to invent qualifications or achievements.
- Matching scores are transparent heuristic recommendations, not guarantees of job suitability.
- AI drafts must be checked by the user.
- The client alone controls review and hiring.
- Configure a strong `SECRET_KEY`, restrict CORS origins, add migrations, rate limiting, email verification, audit logging and deployment secrets management before public production deployment.
