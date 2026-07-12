"""In-process job worker (Phase 0-2). Polls the same SQLite `jobs` table the
API writes to. This stands in for RQ+Redis until Docker is set up (Phase 3) -
the job contract (status: queued -> processing -> done/failed) is the same
either way, so swapping the transport later doesn't change apps/api/routers/jobs.py.
"""

import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT / "packages"))

from db import SessionLocal, Base, engine  # noqa: E402
from models import Job  # noqa: E402
from tasks import TASKS  # noqa: E402

POLL_INTERVAL_SECONDS = 1


def process_job(db, job: Job) -> None:
    handler = TASKS.get(job.type)
    if handler is None:
        job.status = "failed"
        job.error = f"no handler registered for job type '{job.type}'"
        db.commit()
        return

    job.status = "processing"
    db.commit()

    try:
        result = handler(job.payload)
    except Exception as exc:  # noqa: BLE001 - a failing task should mark the job failed, not crash the worker
        job.status = "failed"
        job.error = str(exc)
    else:
        job.status = "done"
        job.result = result
    db.commit()


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("ml_worker: polling for jobs...")
    while True:
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.status == "queued").first()
            if job is not None:
                print(f"ml_worker: processing job {job.id} ({job.type})")
                process_job(db, job)
        finally:
            db.close()
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
