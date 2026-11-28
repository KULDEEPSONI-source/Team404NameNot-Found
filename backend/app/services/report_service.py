import html
import io
import json
from typing import Any, Dict, List
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from app.models.finding import Finding
from app.models.scan import Scan


SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Informational"]


class ReportService:
    """Generates structured JSON, HTML, and PDF vulnerability reports from persisted scan data."""

    def build_report_payload(self, db: Session, scan_id: str) -> Dict[str, Any]:
        scan = db.get(Scan, scan_id)
        if not scan:
            raise ValueError(f"Scan '{scan_id}' not found.")

        findings: List[Finding] = (
            db.query(Finding).filter(Finding.scan_id == scan_id).order_by(Finding.finding_code.asc()).all()
        )
        breakdown = {sev: 0 for sev in SEVERITY_ORDER}
        for f in findings:
            breakdown[f.severity] = breakdown.get(f.severity, 0) + 1

        config = {}
        if scan.config_json:
            try:
                config = json.loads(scan.config_json)
            except json.JSONDecodeError:
                config = {}

        return {
            "report_title": f"BugHunter Security Assessment Report — {scan.target}",
            "scan": {
                "id": scan.id,
                "scan_type": scan.scan_type,
                "target": scan.target,
                "status": scan.status,
                "security_score": scan.security_score,
                "files_scanned": scan.files_scanned,
                "endpoints_discovered": scan.endpoints_discovered,
                "ai_enriched": scan.ai_enriched,
                "ai_model": scan.ai_model,
                "is_demo": scan.is_demo,
                "summary": scan.summary,
                "config": config,
                "created_at": scan.created_at.isoformat() if scan.created_at else None,
                "started_at": scan.started_at.isoformat() if scan.started_at else None,
                "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
            },
            "executive_summary": {
                "total_findings": len(findings),
                "severity_breakdown": breakdown,
                "security_score": scan.security_score,
                "demo_notice": (
                    "These findings were generated from BugHunter's intentionally vulnerable local demo application."
                    if scan.is_demo
                    else None
                ),
            },
            "findings": [
                {
                    "finding_code": f.finding_code,
                    "title": f.title,
                    "category": f.category,
                    "severity": f.severity,
                    "confidence": f.confidence,
                    "cwe_id": f.cwe_id,
                    "tool": f.tool,
                    "file_or_endpoint": f.file_or_endpoint,
                    "line_number": f.line_number,
                    "status": f.status,
                    "description": f.description,
                    "evidence": f.evidence,
                    "reproduction": f.reproduction,
                    "remediation": f.remediation,
                    "fix_code_example": f.fix_code_example,
                    "ai_explanation": f.ai_explanation,
                }
                for f in findings
            ],
        }

    def generate_json(self, db: Session, scan_id: str) -> str:
        payload = self.build_report_payload(db, scan_id)
        return json.dumps(payload, indent=2)

    def generate_html(self, db: Session, scan_id: str) -> str:
        data = self.build_report_payload(db, scan_id)
        scan = data["scan"]
        summary = data["executive_summary"]
        findings = data["findings"]

        badge_colors = {
            "Critical": "#ef4444",
            "High": "#f97316",
            "Medium": "#eab308",
            "Low": "#38bdf8",
            "Informational": "#94a3b8",
        }

        finding_blocks = []
        for f in findings:
            color = badge_colors.get(f["severity"], "#38bdf8")
            fix_block = (
                f"<pre><code>{html.escape(f['fix_code_example'])}</code></pre>"
                if f.get("fix_code_example")
                else ""
            )
            ai_block = (
                f"<p><strong>AI / Analysis Guidance:</strong> {html.escape(f['ai_explanation'])}</p>"
                if f.get("ai_explanation")
                else ""
            )
            finding_blocks.append(
                f"""
                <div class="card">
                  <div class="card-header">
                    <span class="code">{html.escape(f['finding_code'])}</span>
                    <h3>{html.escape(f['title'])}</h3>
                    <span class="badge" style="background:{color}22;color:{color};border:1px solid {color}55;">
                      {html.escape(f['severity'])}
                    </span>
                  </div>
                  <p class="meta">
                    Category: {html.escape(f['category'])} |
                    Confidence: {html.escape(f['confidence'])} |
                    CWE: {html.escape(f['cwe_id'] or 'N/A')} |
                    Tool: {html.escape(f['tool'])} |
                    Target: <code>{html.escape(f['file_or_endpoint'])}{':' + str(f['line_number']) if f.get('line_number') else ''}</code>
                  </p>
                  <p>{html.escape(f['description'])}</p>
                  <p><strong>Evidence:</strong></p>
                  <pre><code>{html.escape(f['evidence'])}</code></pre>
                  <p><strong>Reproduction (Authorized Environment):</strong> {html.escape(f['reproduction'])}</p>
                  <p><strong>Recommended Fix:</strong> {html.escape(f['remediation'])}</p>
                  {fix_block}
                  {ai_block}
                </div>
                """
            )

        demo_banner = (
            f'<div class="banner">{html.escape(summary["demo_notice"])}</div>'
            if summary.get("demo_notice")
            else ""
        )

        breakdown_cells = "".join(
            f"<div class='stat'><span>{sev}</span><strong>{summary['severity_breakdown'].get(sev, 0)}</strong></div>"
            for sev in SEVERITY_ORDER
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(data['report_title'])}</title>
<style>
  body {{ font-family: Inter, Segoe UI, Arial, sans-serif; background:#070910; color:#F5F7FF; margin:0; padding:32px; line-height:1.5; }}
  .container {{ max-width:980px; margin:0 auto; }}
  h1, h2, h3 {{ margin-top:0; }}
  .header {{ background:#0D1220; border:1px solid rgba(0,229,255,0.25); border-radius:14px; padding:24px; margin-bottom:24px; }}
  .banner {{ background:rgba(139,92,246,0.16); border:1px solid #8B5CF6; padding:12px 16px; border-radius:10px; margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin:16px 0 24px; }}
  .stat {{ background:#0D1220; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:14px; text-align:center; }}
  .stat span {{ display:block; color:#8792A8; font-size:12px; text-transform:uppercase; }}
  .stat strong {{ font-size:24px; color:#00E5FF; }}
  .card {{ background:#0D1220; border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:20px; margin-bottom:16px; }}
  .card-header {{ display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:8px; }}
  .card-header h3 {{ margin:0; flex:1; font-size:17px; }}
  .code {{ font-family:monospace; color:#00E5FF; font-weight:700; }}
  .badge {{ padding:3px 10px; border-radius:999px; font-size:12px; font-weight:600; }}
  .meta {{ color:#8792A8; font-size:13px; }}
  pre {{ background:#05070C; border:1px solid rgba(255,255,255,0.08); padding:12px; border-radius:8px; overflow-x:auto; }}
  code {{ font-family:Consolas, monospace; font-size:13px; color:#bae6fd; }}
</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>BugHunter Security Report</h1>
      <p><strong>Target:</strong> {html.escape(scan['target'])} | <strong>Type:</strong> {html.escape(scan['scan_type'].upper())} | <strong>Security Score:</strong> {scan['security_score']}/100</p>
      <p class="meta">Scan ID: {html.escape(scan['id'])} | Started: {html.escape(str(scan['started_at'] or 'N/A'))} | Completed: {html.escape(str(scan['completed_at'] or 'N/A'))}</p>
      <p>{html.escape(scan['summary'] or '')}</p>
    </div>
    {demo_banner}
    <h2>Severity Breakdown</h2>
    <div class="grid">{breakdown_cells}</div>
    <h2>Findings ({len(findings)})</h2>
    {"".join(finding_blocks) if finding_blocks else "<p>No vulnerabilities recorded for this scan.</p>"}
  </div>
</body>
</html>"""

    def generate_pdf(self, db: Session, scan_id: str) -> bytes:
        data = self.build_report_payload(db, scan_id)
        scan = data["scan"]
        summary = data["executive_summary"]
        findings = data["findings"]

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=LETTER, title=data["report_title"])
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("BHTitle", parent=styles["Title"], textColor=colors.HexColor("#0F172A"))
        heading_style = ParagraphStyle("BHHeading", parent=styles["Heading2"], textColor=colors.HexColor("#1E3A8A"))
        body_style = styles["BodyText"]
        mono_style = ParagraphStyle("BHMono", parent=styles["Code"], fontSize=8, leading=11)

        story: List[Any] = [
            Paragraph("BugHunter Security Assessment Report", title_style),
            Spacer(1, 8),
            Paragraph(f"<b>Target:</b> {html.escape(scan['target'])}", body_style),
            Paragraph(
                f"<b>Scan Type:</b> {html.escape(scan['scan_type'])} | "
                f"<b>Security Score:</b> {scan['security_score']}/100 | "
                f"<b>Status:</b> {html.escape(scan['status'])}",
                body_style,
            ),
            Paragraph(
                f"<b>Completed:</b> {html.escape(str(scan['completed_at'] or 'N/A'))}",
                body_style,
            ),
            Spacer(1, 10),
        ]

        if summary.get("demo_notice"):
            story.append(Paragraph(f"<b>Demo Target Notice:</b> {html.escape(summary['demo_notice'])}", body_style))
            story.append(Spacer(1, 8))

        story.append(Paragraph(f"<b>Executive Summary:</b> {html.escape(scan['summary'] or '')}", body_style))
        story.append(Spacer(1, 12))

        table_data = [["Severity", "Count"]] + [
            [sev, str(summary["severity_breakdown"].get(sev, 0))] for sev in SEVERITY_ORDER
        ]
        table = Table(table_data, colWidths=[180, 100])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D1220")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 16))
        story.append(Paragraph(f"Findings ({len(findings)})", heading_style))
        story.append(Spacer(1, 8))

        for f in findings:
            story.append(
                Paragraph(
                    f"<b>{html.escape(f['finding_code'])} — {html.escape(f['title'])}</b> "
                    f"[{html.escape(f['severity'])} / {html.escape(f['confidence'])} confidence]",
                    styles["Heading3"],
                )
            )
            loc = f"{f['file_or_endpoint']}:{f['line_number']}" if f.get("line_number") else f["file_or_endpoint"]
            story.append(
                Paragraph(
                    f"<b>Location:</b> {html.escape(loc)} | <b>CWE:</b> {html.escape(f['cwe_id'] or 'N/A')} | <b>Tool:</b> {html.escape(f['tool'])}",
                    body_style,
                )
            )
            story.append(Paragraph(f"<b>Description:</b> {html.escape(f['description'])}", body_style))
            story.append(Paragraph(f"<b>Evidence:</b>", body_style))
            story.append(Paragraph(html.escape(f["evidence"]).replace("\n", "<br/>"), mono_style))
            story.append(Paragraph(f"<b>Recommended Fix:</b> {html.escape(f['remediation'])}", body_style))
            if f.get("ai_explanation"):
                story.append(Paragraph(f"<b>Guidance:</b> {html.escape(f['ai_explanation'])}", body_style))
            story.append(Spacer(1, 10))

        doc.build(story)
        return buffer.getvalue()


report_service = ReportService()
