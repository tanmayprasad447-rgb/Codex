"""Periodic job entry point.

Run this through a scheduler (for example, a Render cron job on a paid plan or
an external scheduler that calls the protected API endpoint). Free Render web
services do not support one-off jobs, so the endpoint remains available for a
supervisor/admin-controlled trigger during the prototype stage.
"""

from app.database import SessionLocal
from app.services.escalation_service import run_deadline_monitor


def run() -> int:
    with SessionLocal() as db:
        return len(run_deadline_monitor(db))


if __name__ == "__main__":
    print(f"Created {run()} escalation record(s).")
