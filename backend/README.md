# MercaList Backend

FastAPI backend for the MercaList shopping list app.

## Local setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The local default database is `sqlite:///./local.db`. Railway should provide `DATABASE_URL` for PostgreSQL.
PostgreSQL URLs are adapted internally to SQLAlchemy's `postgresql+pg8000://` driver.

## Useful checks

```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/search/status
curl http://localhost:8000/api/categories
curl http://localhost:8000/api/products/4241
curl "http://localhost:8000/api/products/search?q=aceite"
```

Alexa's interaction model is available at `backend/alexa-interaction-model.json`.
