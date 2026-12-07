import json
from pathlib import Path
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy.orm import Session

from ..database import get_db
from ..ml.vision_model import SAMPLE_REFERENCES, analyze_drainage_image
from ..models import ImageAnalysis, Location
from ..schemas import ImageAnalysisOut

router = APIRouter(prefix="/api/vision", tags=["AI Drainage Image Analysis"])

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
SAMPLE_DIR = BASE_DIR / "sample_images"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def _serialize_analysis(item: ImageAnalysis) -> ImageAnalysisOut:
    return ImageAnalysisOut(
        id=item.id,
        location_id=item.location_id,
        filename=item.filename,
        image_url=item.image_url,
        is_sample=item.is_sample,
        visual_condition=item.visual_condition,
        blockage_indicators=json.loads(item.blockage_indicators_json),
        blockage_severity_score=item.blockage_severity_score,
        cv_metrics=json.loads(item.cv_metrics_json),
        confidence_supported=item.confidence_supported,
        confidence_note=item.confidence_note,
        summary=item.summary,
        recommended_action=item.recommended_action,
        created_at=item.created_at,
    )


@router.get("/samples")
def list_sample_images():
    items = []
    for fname, meta in SAMPLE_REFERENCES.items():
        fpath = SAMPLE_DIR / fname
        if fpath.exists():
            items.append(
                {
                    "filename": fname,
                    "label": meta["label"],
                    "expected_condition": meta["expected_condition"],
                    "image_url": f"/api/vision/sample-file/{fname}",
                }
            )
    return items


@router.get("/sample-file/{filename}")
def get_sample_file(filename: str):
    safe_name = Path(filename).name
    fpath = SAMPLE_DIR / safe_name
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Sample image not found.")
    return FileResponse(fpath)


@router.get("/uploads/{filename}")
def get_uploaded_file(filename: str):
    safe_name = Path(filename).name
    fpath = UPLOAD_DIR / safe_name
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Uploaded image not found.")
    return FileResponse(fpath)


@router.get("/history", response_model=List[ImageAnalysisOut])
def get_analysis_history(limit: int = 12, db: Session = Depends(get_db)):
    items = (
        db.query(ImageAnalysis)
        .order_by(ImageAnalysis.created_at.desc())
        .limit(min(max(limit, 1), 50))
        .all()
    )
    return [_serialize_analysis(i) for i in items]


@router.post("/analyze-sample", response_model=ImageAnalysisOut)
def analyze_sample(
    filename: str = Form(...),
    location_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
):
    safe_name = Path(filename).name
    fpath = SAMPLE_DIR / safe_name
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Requested sample image not found.")

    result = analyze_drainage_image(fpath, is_sample=True)
    record = ImageAnalysis(
        location_id=location_id,
        filename=safe_name,
        image_url=f"/api/vision/sample-file/{safe_name}",
        is_sample=True,
        visual_condition=result["visual_condition"],
        blockage_indicators_json=json.dumps(result["blockage_indicators"]),
        blockage_severity_score=result["blockage_severity_score"],
        cv_metrics_json=json.dumps(result["cv_metrics"]),
        confidence_supported=result["confidence_supported"],
        confidence_note=result["confidence_note"],
        summary=result["summary"],
        recommended_action=result["recommended_action"],
    )
    db.add(record)

    if location_id:
        loc = db.query(Location).filter(Location.id == location_id).first()
        if loc:
            loc.blockage_score = result["blockage_severity_score"]
            loc.blockage_status = (
                "Severe Blockage" if result["blockage_severity_score"] >= 65
                else "Partial Blockage" if result["blockage_severity_score"] >= 35
                else "Clear"
            )

    db.commit()
    db.refresh(record)
    return _serialize_analysis(record)


@router.post("/analyze", response_model=ImageAnalysisOut)
async def analyze_upload(
    file: UploadFile = File(...),
    location_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only JPG, JPEG, and PNG images are accepted.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 10 MB size limit.")

    unique_name = f"{uuid.uuid4().hex[:12]}{ext}"
    dest = UPLOAD_DIR / unique_name
    dest.write_bytes(raw_bytes)

    # Validate image integrity with Pillow
    try:
        with Image.open(dest) as pil_img:
            pil_img.verify()
    except Exception:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Corrupted or unsupported image file.")

    try:
        result = analyze_drainage_image(dest, is_sample=False)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"Image analysis failed: {exc}")

    record = ImageAnalysis(
        location_id=location_id,
        filename=Path(file.filename).name,
        image_url=f"/api/vision/uploads/{unique_name}",
        is_sample=False,
        visual_condition=result["visual_condition"],
        blockage_indicators_json=json.dumps(result["blockage_indicators"]),
        blockage_severity_score=result["blockage_severity_score"],
        cv_metrics_json=json.dumps(result["cv_metrics"]),
        confidence_supported=result["confidence_supported"],
        confidence_note=result["confidence_note"],
        summary=result["summary"],
        recommended_action=result["recommended_action"],
    )
    db.add(record)

    if location_id:
        loc = db.query(Location).filter(Location.id == location_id).first()
        if loc:
            loc.blockage_score = result["blockage_severity_score"]
            loc.blockage_status = (
                "Severe Blockage" if result["blockage_severity_score"] >= 65
                else "Partial Blockage" if result["blockage_severity_score"] >= 35
                else "Clear"
            )

    db.commit()
    db.refresh(record)
    return _serialize_analysis(record)
