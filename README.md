# Orange Budol Cloud

## Prerequisites

- Node.js 20+
- Python 3.12+
- npm

## First-time setup

```powershell
Copy-Item backend/.env.example backend/.env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e "./backend[dev]"
npm --prefix frontend install
```

The example environment file contains placeholders only. Replace placeholders locally as needed; never commit secrets.

## Run locally

Backend:

```powershell
uvicorn app.main:app --reload --app-dir backend
```

Frontend:

```powershell
npm --prefix frontend run dev
```

Open `http://localhost:3000` for the frontend and `http://127.0.0.1:8000/docs` for the backend API documentation.

## Validation

```powershell
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
pytest -q backend/tests
ruff check backend/app backend/tests
ruff format --check backend/app backend/tests
```

GitHub Actions runs the backend lint, formatting and tests, plus the frontend
lint, typecheck and production build on pushes and pull requests. Dependabot
checks Python, npm and GitHub Actions dependencies weekly.

