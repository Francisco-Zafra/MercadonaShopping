# MercaList

MercaList is a Mercadona-aware shopping list app with a FastAPI backend, a React/Vite frontend, and a first Alexa endpoint.

## Project layout

```text
backend/   FastAPI API, cache, search index, shopping list and Alexa endpoint
frontend/  React 18 + Vite + TypeScript app
```

## Local development

Backend:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` in `frontend/.env.local` when the API is not running at `http://localhost:8000`.
