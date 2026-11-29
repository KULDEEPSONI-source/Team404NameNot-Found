from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.finding import Finding
from app.models.scan import Scan
from app.services.agent_service import agent_manager
from app.services.settings_service import get_runtime_settings, get_tool_capabilities

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    runtime = get_runtime_settings(db)
    caps = get_tool_capabilities(runtime)
    return {
        "status": "ok",
        "service": "BugHunter",
        "capabilities": caps,
        "ollama_model": runtime["ollama_model"],
        "ollama_enabled": runtime["ollama_enabled"],
        "ai_provider": runtime["ai_provider"],
        "ai_model": runtime["ai_model"],
    }


@router.get("/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_scans = db.query(Scan).count()
    total_findings = db.query(Finding).count()
    critical_findings = db.query(Finding).filter(Finding.severity == "Critical", Finding.status == "open").count()
    resolved_findings = db.query(Finding).filter(Finding.status == "resolved").count()

    recent_scans_rows = db.query(Scan).order_by(Scan.created_at.desc()).limit(8).all()
    if recent_scans_rows:
        avg_score = round(sum(s.security_score for s in recent_scans_rows) / len(recent_scans_rows), 1)
    else:
        avg_score = 100.0

    # Severity distribution
    sev_rows = db.query(Finding.severity, func.count(Finding.id)).group_by(Finding.severity).all()
    sev_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    for sev, cnt in sev_rows:
        sev_counts[sev] = cnt

    # Recent scan activity for chart
    activity = []
    for s in reversed(recent_scans_rows):
        f_count = db.query(Finding).filter(Finding.scan_id == s.id).count()
        activity.append(
            {
                "id": s.id[:8],
                "label": f"{s.scan_type.upper()} ({s.created_at.strftime('%H:%M')})",
                "findings": f_count,
                "score": s.security_score,
                "is_demo": s.is_demo,
            }
        )

    recent_scans = []
    for s in recent_scans_rows[:5]:
        f_count = db.query(Finding).filter(Finding.scan_id == s.id).count()
        recent_scans.append(
            {
                "id": s.id,
                "scan_type": s.scan_type,
                "target": s.target,
                "status": s.status,
                "progress": s.progress,
                "security_score": s.security_score,
                "findings_count": f_count,
                "is_demo": s.is_demo,
                "created_at": s.created_at.isoformat(),
            }
        )

    latest_findings_rows = db.query(Finding).order_by(Finding.created_at.desc()).limit(6).all()
    latest_findings = [
        {
            "id": f.id,
            "finding_code": f.finding_code,
            "title": f.title,
            "severity": f.severity,
            "confidence": f.confidence,
            "file_or_endpoint": f.file_or_endpoint,
            "tool": f.tool,
            "status": f.status,
            "is_demo": f.is_demo,
            "created_at": f.created_at.isoformat(),
        }
        for f in latest_findings_rows
    ]

    return {
        "total_scans": total_scans,
        "vulnerabilities_discovered": total_findings,
        "critical_findings": critical_findings,
        "resolved_findings": resolved_findings,
        "security_score": avg_score,
        "severity_distribution": [{"name": k, "value": v} for k, v in sev_counts.items()],
        "scan_activity": activity,
        "recent_scans": recent_scans,
        "latest_findings": latest_findings,
        "agent_status": agent_manager.get_status(),
    }
