from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db import get_db
from models import Job

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobOut(BaseModel):
    id: str
    type: str
    status: str
    payload: dict
    result: dict
    error: str | None

    model_config = {"from_attributes": True}


class EchoJobIn(BaseModel):
    message: str = "hello"


@router.post("/echo", response_model=JobOut)
def create_echo_job(body: EchoJobIn, db: Session = Depends(get_db)):
    """Phase 0 proof job: the worker picks this up, sleeps briefly, and
    echoes the message back into `result`. Exercises the full
    enqueue -> poll -> complete contract without any real ML code."""
    job = Job(type="echo", status="queued", payload={"message": body.message})
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return job
