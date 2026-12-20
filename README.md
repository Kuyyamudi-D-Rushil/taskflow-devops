# TaskFlow — Automated CI/CD Pipeline Using GitHub Actions, Docker, Docker Hub, and Render

TaskFlow is an end-to-end DevOps project featuring a **Flask + PostgreSQL Task Management Dashboard** paired with a **fully automated CI/CD pipeline**. Every push to `main` triggers automated linting, unit/integration testing, dependency vulnerability scanning, immutable Docker image builds tagged with the Git commit SHA, Docker Hub publishing, Render deployment via deploy hook, and post-deployment health smoke tests.

---

## 1. Project Overview

Modern software teams rely on automated pipelines to eliminate manual deployments, catch regressions early, and guarantee that what passes tests in CI is the exact artifact running in production. TaskFlow demonstrates this complete lifecycle using industry-standard, free-tier-friendly tooling.

## 2. Problem Statement

Manual testing, ad-hoc server deployments, and inconsistent local vs. production environments frequently cause:
- Broken code reaching production without automated test gates.
- Dependency vulnerabilities going undetected.
- "Works on my machine" failures due to missing environment isolation.
- Mutable `:latest` deployments that make rollbacks and traceability difficult.

## 3. Project Objectives

1. Build a responsive, production-structured Flask Task Management web application with REST API and database persistence.
2. Automate code quality (`Ruff`), testing (`Pytest` + coverage), and security auditing (`pip-audit`) in GitHub Actions.
3. Package the application into a hardened, non-root `linux/amd64` Docker image served by Gunicorn.
4. Tag every production image with the exact Git commit SHA (`${{ github.sha }}`) alongside `latest`.
5. Automatically trigger Render deployment for that exact commit image and verify `/health` post-deployment.

## 4. Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.12, Flask 3.1, Flask-SQLAlchemy, SQLAlchemy 2.0, Gunicorn |
| **Database** | PostgreSQL (`psycopg` v3) in production; SQLite for local dev & isolated tests |
| **Frontend** | HTML5, CSS3 (Responsive Grid/Flexbox), Vanilla JavaScript (`fetch` API) |
| **Code Quality & Security** | Ruff (linting), Pytest + `pytest-cov` (testing), `pip-audit` (CVE scanning) |
| **Containerization** | Docker (`python:3.12-slim`), Docker Buildx, Docker Hub |
| **CI/CD & Hosting** | GitHub Actions (`ubuntu-latest`), Render Free Web Services |

## 5. Architecture

```mermaid
flowchart LR
    Dev["Developer"] -->|git push / PR| GH["GitHub Repository"]
    GH -->|Trigger| GHA["GitHub Actions CI"]

    subgraph CI ["Stage 1: Continuous Integration"]
        GHA --> Lint["Ruff Linter"]
        Lint --> Test["Pytest + Coverage"]
        Test --> Audit["pip-audit Security Scan"]
    end

    Audit -->|Pass on main| Build["Docker Buildx (linux/amd64)"]

    subgraph CD ["Stage 2: Build & Publish"]
        Build -->|Tag: GIT_SHA & latest| DH["Docker Hub"]
    end

    DH -->|POST Deploy Hook + imgURL=GIT_SHA| Render["Render Web Service"]

    subgraph Verify ["Stage 3: Deploy & Verify"]
        Render -->|Run Gunicorn Container| App["TaskFlow App"]
        App -->|SELECT 1| PG["Managed PostgreSQL"]
        GHA -->|Smoke Test /health| App
    end
```

### Pipeline Behavior by Event
- **Pull Request to `main`**: Runs Stage 1 (Ruff, Pytest, `pip-audit`) only. Never builds or publishes production images.
- **Push to `main` / Manual Dispatch**: Runs Stage 1 → Stage 2 (Docker Hub push with `GIT_SHA` + `latest`) → Stage 3 (Render deploy hook for exact `GIT_SHA` + `/health` smoke test).

## 6. Folder Structure

```text
taskflow-devops/
├── .github/
│   └── workflows/
│       └── ci-cd.yml            # Complete CI/CD pipeline
├── taskflow/
│   ├── __init__.py              # Flask application factory & logging
│   ├── config.py                # Environment-based config & DB URL normalization
│   ├── models.py                # SQLAlchemy Task model
│   ├── routes.py                # Web UI, REST API (/api/tasks), and /health
│   ├── services/
│   │   ├── __init__.py
│   │   └── task_service.py      # Business logic, validation, stats, error handling
│   ├── templates/
│   │   └── index.html           # Responsive dashboard UI
│   └── static/
│       ├── css/
│       │   └── styles.css       # Modern dashboard styling
│       └── js/
│           └── app.js           # Client-side CRUD, filtering, health check
├── tests/
│   ├── conftest.py              # Isolated test app & in-memory DB fixtures
│   ├── test_models.py           # Model & DB URL normalization tests
│   ├── test_routes.py           # Dashboard, /health (200 & 503), 404 tests
│   └── test_api.py              # Full CRUD, search/filter, validation, stats tests
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile                   # Non-root production container with HEALTHCHECK
├── pyproject.toml               # Ruff configuration
├── pytest.ini                   # Pytest configuration
├── requirements.txt             # Production dependencies
├── requirements-dev.txt         # CI/dev dependencies (Pytest, Ruff, pip-audit)
├── wsgi.py                      # Gunicorn WSGI entrypoint
└── README.md
```

## 7. Local Setup

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/taskflow-devops.git
cd taskflow-devops
```

Copy `.env.example` to `.env` if you want to customize local environment variables:

```bash
cp .env.example .env
```

## 8. Python Environment Configuration

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows PowerShell)
.\.venv\Scripts\Activate.ps1
# Activate (macOS/Linux)
# source .venv/bin/activate

# Install all dev & runtime dependencies
pip install --upgrade pip
pip install -r requirements-dev.txt

# Run locally (uses SQLite instance/taskflow.db by default)
python wsgi.py
```

Open `http://127.0.0.1:5000` in your browser.

## 9. Docker Installation and Commands

Ensure Docker Desktop (or Docker Engine) is installed and running.

```bash
# Build production image locally
docker build --build-arg GIT_SHA=$(git rev-parse HEAD) -t taskflow:local .

# Run container locally (maps port 5000)
docker run -d --name taskflow-app -p 5000:5000 -e SECRET_KEY=local-dev-secret taskflow:local

# Inspect container status and health
docker ps
docker inspect --format='{{json .State.Health}}' taskflow-app

# View container logs
docker logs -f taskflow-app

# Verify health endpoint
curl http://localhost:5000/health

# Stop and remove container
docker stop taskflow-app
docker rm taskflow-app
```

## 10. GitHub Repository Configuration

1. Create a new repository on GitHub (e.g., `taskflow-devops`).
2. Push your local repository to `main`.
3. Under **Settings → Actions → General**, ensure GitHub Actions are enabled.

## 11. Docker Hub Configuration

1. Sign in to [Docker Hub](https://hub.docker.com/).
2. Create a public (or private) repository named **`taskflow`**.
   - Full repository path: `docker.io/<DOCKERHUB_USERNAME>/taskflow`
3. Go to **Account Settings → Security → New Access Token**, generate a token with **Read & Write** permissions, and copy it.

## 12. GitHub Actions Configuration

The workflow in `.github/workflows/ci-cd.yml` runs three dependent jobs:
1. **`ci`**: Checks out code, sets up Python 3.12, installs `requirements-dev.txt`, runs `ruff check .`, runs `pytest --cov=taskflow`, and executes `pip-audit -r requirements.txt`.
2. **`build-and-push`**: Runs only if `ci` succeeds and `github.event_name != 'pull_request'`. Builds `linux/amd64` with Buildx caching and pushes both `:${{ github.sha }}` and `:latest` to Docker Hub.
3. **`deploy-and-verify`**: Triggers the Render deploy hook with `?imgURL=docker.io/<user>/taskflow:<sha>` and polls `/health` with retries until the new commit SHA reports `"status": "healthy"`.

## 13. Required GitHub Secrets

Add these secrets under **GitHub Repository → Settings → Secrets and variables → Actions**:

| Secret Name | Description | Example |
| :--- | :--- | :--- |
| `DOCKERHUB_USERNAME` | Your Docker Hub username | `rushildk` |
| `DOCKERHUB_TOKEN` | Docker Hub Access Token (Read & Write) | `dckr_pat_...` |
| `RENDER_DEPLOY_HOOK_URL` | Render Web Service Deploy Hook URL | `https://api.render.com/deploy/srv-...` |
| `RENDER_APP_URL` | Public HTTPS URL of your Render service | `https://taskflow-xxxx.onrender.com` |

## 14. Render Configuration

1. In the Render Dashboard, click **New + → Web Service**.
2. Choose **Deploy an existing image from a registry**.
3. Enter Image URL: `docker.io/<DOCKERHUB_USERNAME>/taskflow:latest` (initial bootstrap; CI/CD will deploy exact SHA tags thereafter).
4. Select **Free** instance type.
5. Set **Health Check Path** to `/health`.
6. Add Environment Variables:
   - `FLASK_ENV` = `production`
   - `SECRET_KEY` = *(generate a strong random string)*
   - `DATABASE_URL` = *(your PostgreSQL External/Internal Connection URL)*
   - `PORT` = `5000` *(optional; Render injects `PORT` automatically and Gunicorn binds `0.0.0.0:${PORT:-5000}`)*
7. Copy the **Deploy Hook** URL from **Settings → Deploy Hook** into GitHub Secret `RENDER_DEPLOY_HOOK_URL`.

## 15. Database Configuration

- **Local Development**: Defaults to SQLite (`sqlite:///taskflow.db`) when `DATABASE_URL` is unset.
- **Automated Testing**: Uses `sqlite:///:memory:` via `TestingConfig`, completely isolated from dev/prod data.
- **Production (PostgreSQL)**: Set `DATABASE_URL` to a managed PostgreSQL instance (e.g., **Neon**, **Supabase**, or **Render PostgreSQL**). `taskflow/config.py` automatically normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` for SQLAlchemy 2.0 compatibility.

## 16. Deployment Instructions

1. Configure Docker Hub, PostgreSQL, Render, and the 4 GitHub Secrets above.
2. Push code to `main`:
   ```bash
   git add .
   git commit -m "Initial TaskFlow CI/CD setup"
   git push -u origin main
   ```
3. Monitor **GitHub → Actions** to watch `ci` → `build-and-push` → `deploy-and-verify`.
4. Open `https://<your-render-app>.onrender.com` and verify `/health`.

## 17. Testing Instructions

```bash
# Run linter
ruff check .

# Run full test suite with coverage
pytest --cov=taskflow --cov-report=term-missing

# Run dependency vulnerability audit
pip-audit -r requirements.txt
```

## 18. Troubleshooting

- **Render `/health` returns 503**: Check `DATABASE_URL` in Render Environment Variables and ensure the PostgreSQL database is active and reachable.
- **Smoke test times out in GitHub Actions**: Render Free Web Services can take 60–120 seconds to pull a new image and cold-start. Re-check Render **Events/Logs** in the dashboard.
- **Docker Hub push denied**: Verify `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (must have Write permission).
- **Ruff or Pytest fails in CI**: Run `ruff check .` and `pytest` locally before pushing.

## 19. Free-Tier Limitations

- **Render Free Web Services**:
  - Spins down after 15 minutes of inactivity (first request after idle experiences a ~30–60s cold start).
  - **Ephemeral filesystem**: Any local SQLite file written inside the container is wiped on restart/redeploy. Always use external PostgreSQL (`DATABASE_URL`) in production.
  - Monthly free compute hour limits apply.
- **Free-Tier PostgreSQL Providers**:
  - **Render Free PostgreSQL**: Expires and is deleted after **30 days** (historically 90 days) unless upgraded.
  - **Neon / Supabase Free Tiers**: Persistent free tiers with storage/compute limits (e.g., 0.5 GB storage on Neon, project pausing after inactivity on Supabase).

## 20. Future Enhancements

- Add Alembic (`Flask-Migrate`) for versioned schema migrations.
- Add user authentication (JWT or session-based) for multi-user task boards.
- Add Trivy container image vulnerability scanning in GitHub Actions.
- Add Prometheus metrics (`/metrics`) and structured JSON logging.

---

## DevOps Demonstration Scenarios

| Scenario | Action | Expected Pipeline Outcome |
| :--- | :--- | :--- |
| **A: Valid Push** | Push valid code to `main` | `ci` passes → Docker image built & tagged with `GIT_SHA` & `latest` → Render deploys exact SHA → `/health` smoke test passes |
| **B: Failing Test** | Introduce a failing assertion in `tests/` and push | `ci` fails at Pytest → `build-and-push` and `deploy-and-verify` are skipped |
| **C: Lint Violation** | Introduce unused import or syntax issue and push | `ci` fails at `ruff check .` → Docker build and deployment do not run |
| **D: App Update** | Modify UI/API and push to `main` | New Docker image with new unique `GIT_SHA` is published and verified on `/health` |
| **E: Unhealthy App** | Break `DATABASE_URL` or DB connectivity | `/health` returns HTTP `503` (`"status": "unhealthy"`) and Docker/Render health checks flag failure |
| **F: Pull Request** | Open PR targeting `main` | `ci` runs Ruff, Pytest, `pip-audit`; `build-and-push` and `deploy-and-verify` do not execute |
