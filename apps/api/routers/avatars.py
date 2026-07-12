from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from db import get_db
from models import Job
from storage import save_bytes

from .jobs import JobOut

router = APIRouter(prefix="/avatars", tags=["avatars"])


@router.post("", response_model=JobOut)
async def create_avatar(
    photo: UploadFile = File(...),
    height_cm: float = Form(...),
    gender_score: float = Form(...),
    db: Session = Depends(get_db),
):
    """Kicks off the photo -> 3D avatar pipeline as an async job. Poll its
    status via GET /jobs/{id}; on success, result.glb_key points at the
    generated mesh, servable from GET /files/{glb_key}."""
    photo_bytes = await photo.read()
    ext = (photo.filename or "photo.jpg").rsplit(".", 1)[-1]
    photo_key = save_bytes(photo_bytes, prefix="photos", ext=ext)

    job = Job(
        type="build_avatar",
        status="queued",
        payload={"photo_key": photo_key, "height_cm": height_cm, "gender_score": gender_score},
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
