from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.reports import build_report_data, generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/api/reports", tags=["Reports & Analytics"])


@router.get("/preview")
def preview_report(db: Session = Depends(get_db)):
    return build_report_data(db)


@router.get("/download/csv")
def download_csv(db: Session = Depends(get_db)):
    report = build_report_data(db)
    csv_bytes = generate_csv_report(report)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="drainvision_report_{stamp}.csv"'
        },
    )


@router.get("/download/pdf")
def download_pdf(db: Session = Depends(get_db)):
    report = build_report_data(db)
    pdf_bytes = generate_pdf_report(report)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="drainvision_report_{stamp}.pdf"'
        },
    )
