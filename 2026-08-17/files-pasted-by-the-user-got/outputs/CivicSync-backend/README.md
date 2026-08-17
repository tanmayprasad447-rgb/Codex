# CivicSync API

FastAPI backend for CivicSync, built around a civic accountability workflow:

`citizen report → transparent priority assessment → human-reviewed assignment → configurable deadline → status history → escalation for supervisor review`

## What is implemented

- JWT authentication and role-based access: citizen, official, supervisor, admin
- PostgreSQL-ready SQLAlchemy data model (SQLite fallback for local preview)
- Complaint creation, immutable status history, evidence metadata, tracking, and role-aware access
- Explainable rule-based priority scoring. This is explicitly **not** a trained AI model.
- Department and official recommendations based on category, ward, specialization, availability, and current recorded workload
- Configurable deadline generation and idempotent overdue/escalation monitoring
- Citizen, official, dashboard, area-analysis, assignment, and escalation APIs
- OpenAPI docs at `/docs`

## Start locally

1. Create a virtual environment, activate it, and install the dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and keep the supplied SQLite URL for a local demo.

3. Run the API:

   ```powershell
   uvicorn app.main:app --reload
   ```

4. Open `http://localhost:8000/docs` for interactive API documentation.

The local development seed is clearly marked demo data. All seeded users share the temporary password `CivicSync!2026`; change this before any public deployment.

## Frontend connection

Set the frontend API URL in its JavaScript configuration to your backend address, for example:

```js
window.CIVICSYNC_API_URL = "https://your-api.onrender.com";
```

Then use the bearer token returned from `/auth/login` or `/auth/register` for protected routes.

## Free Render deployment

This folder includes `render.yaml`. Put this backend folder in a GitHub repository root, push it, then create a Render Blueprint from that repository. Set `CORS_ORIGINS` to the deployed frontend URL (for example, `https://your-frontend.onrender.com`) before using the public API.

Render's Free web services are suitable for prototypes, but they spin down after 15 minutes of inactivity and can take about a minute to wake up. The free PostgreSQL database is limited to 1 GB and expires after 30 days, so do not use it for persistent public civic records without a migration/back-up plan. [Render free-instance limits](https://render.com/docs/free)

For a free frontend, deploy the static `CivicSync-frontend` folder separately as a Render Static Site and add its final URL to `CORS_ORIGINS`. [Render FastAPI deployment guide](https://render.com/docs/deploy-fastapi)

## Deployment safety notes

- Never commit `.env` or real civic records.
- Keep `SEED_DEMO_DATA=false` in Render.
- The free web service has no persistent filesystem: use object storage for evidence uploads, and PostgreSQL for relational data.
- The deadline monitor is exposed as an admin API for the prototype. Wire it to a trusted scheduler when moving to a paid or production-capable environment.
