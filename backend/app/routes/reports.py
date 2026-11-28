from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.report_service import report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/{scan_id}/json")
def export_json_report(scan_id: str, db: Session = Depends(get_db)):
    try:
        content = report_service.generate_json(db, scan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="bughunter-report-{scan_id[:8]}.json"'},
    )


@router.get("/{scan_id}/html")
def export_html_report(scan_id: str, db: Session = Depends(get_db)):
    try:
        content = report_service.generate_html(db, scan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return Response(
        content=content,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="bughunter-report-{scan_id[:8]}.html"'},
    )


@router.get("/{scan_id}/pdf")
def export_pdf_report(scan_id: str, db: Session = Depends(get_db)):
    try:
        pdf_bytes = report_service.generate_pdf(db, scan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="bughunter-report-{scan_id[:8]}.pdf"'},
    )
