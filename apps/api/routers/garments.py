from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from db import get_db
from models import Job
from storage import save_bytes

from .jobs import JobOut

router = APIRouter(prefix="/garments", tags=["garments"])


@router.post("", response_model=JobOut)
async def create_garment_tryon(
    avatar_job_id: str = Form(...),
    garment_photo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Drapes a garment photo onto an already-built avatar. `avatar_job_id`
    must be the id of a completed build_avatar job. Poll the returned job
    the same way as /avatars; result.glb_key is the new outfit-wearing GLB."""
    avatar_job = db.get(Job, avatar_job_id)
    if avatar_job is None or avatar_job.type != "build_avatar" or avatar_job.status != "done":
        raise HTTPException(status_code=400, detail="avatar_job_id must reference a completed build_avatar job")

    photo_bytes = await garment_photo.read()
    ext = (garment_photo.filename or "garment.jpg").rsplit(".", 1)[-1]
    garment_photo_key = save_bytes(photo_bytes, prefix="garments", ext=ext)

    job = Job(
        type="apply_garment",
        status="queued",
        payload={"avatar_job_id": avatar_job_id, "garment_photo_key": garment_photo_key},
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
