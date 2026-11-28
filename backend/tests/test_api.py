import time
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.finding import Finding
from app.security.safe_execution import ToolExecutionError
import app.services.ai_service as ai_service_module
from app.services import scan_service
from app.services.event_bus import event_bus


def test_health_and_dashboard_and_demo_scan_and_reports(monkeypatch):
    progress_events = []
    publish_sync = event_bus.publish_sync

    def capture_progress(event_type, payload):
        if event_type == "scan_progress":
            progress_events.append(dict(payload))
        publish_sync(event_type, payload)

    monkeypatch.setattr(event_bus, "publish_sync", capture_progress)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        stats = client.get("/api/dashboard/stats")
        assert stats.status_code == 200
        assert "total_scans" in stats.json()

        # Trigger one-click Demo Scan
        scan_resp = client.post(
            "/api/scans",
            json={"scan_type": "demo", "target": "demo", "authorized": True, "enable_ai": False},
        )
        assert scan_resp.status_code == 200
        scan_id = scan_resp.json()["id"]

        # Wait briefly for background scan thread to finish
        detail = None
        for _ in range(120):
            r = client.get(f"/api/scans/{scan_id}")
            assert r.status_code == 200
            detail = r.json()
            if detail["status"] in {"completed", "partial", "failed", "stopped"}:
                break
            time.sleep(0.25)

        assert detail is not None
        assert detail["status"] in {"completed", "partial"}
        assert detail["findings_count"] >= 4
        assert detail["is_demo"] is True
        if detail["status"] == "partial":
            assert "Skipped analyzers:" in detail["summary"]

        # Check findings API
        findings_resp = client.get(f"/api/findings?scan_id={scan_id}")
        assert findings_resp.status_code == 200
        findings = findings_resp.json()
        assert len(findings) >= 4
        assert findings[0]["title"].startswith("[Demo App]")
        db = SessionLocal()
        try:
            persisted_findings = db.query(Finding).filter(Finding.scan_id == scan_id).all()
            assert len(persisted_findings) == len(findings)
            assert len({finding.fingerprint for finding in persisted_findings}) == len(persisted_findings)
        finally:
            db.close()

        # Update finding status
        fid = findings[0]["id"]
        patch_resp = client.patch(f"/api/findings/{fid}/status", json={"status": "resolved"})
        assert patch_resp.status_code == 200
        assert patch_resp.json()["status"] == "resolved"

        # Check JSON, HTML, and PDF reports
        json_rep = client.get(f"/api/reports/{scan_id}/json")
        assert json_rep.status_code == 200
        assert "executive_summary" in json_rep.json()
        assert f'filename="bughunter-report-{scan_id[:8]}.json"' in json_rep.headers["content-disposition"]

        html_rep = client.get(f"/api/reports/{scan_id}/html")
        assert html_rep.status_code == 200
        assert "BugHunter Security Report" in html_rep.text
        assert f'filename="bughunter-report-{scan_id[:8]}.html"' in html_rep.headers["content-disposition"]

        pdf_rep = client.get(f"/api/reports/{scan_id}/pdf")
        assert pdf_rep.status_code == 200
        assert pdf_rep.content.startswith(b"%PDF")
        assert f'filename="bughunter-report-{scan_id[:8]}.pdf"' in pdf_rep.headers["content-disposition"]

        scan_progress = [event for event in progress_events if event["scan_id"] == scan_id]
        assert {event["progress"] for event in scan_progress} >= {10, 25, 48, 68, 82, 100}


def test_vercel_origin_cors_and_websocket_route():
    origin = "https://team404-name-not-found-6qsj.vercel.app"
    with TestClient(app) as client:
        preflight = client.options(
            "/api/dashboard/stats",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == origin

        with client.websocket_connect("/ws/events", headers={"origin": origin}) as websocket:
            assert websocket.receive_json()["type"] == "agent_status"


def test_security_tool_failure_marks_scan_failed(monkeypatch):
    def fail_scan(*args, **kwargs):
        del args, kwargs
        raise ToolExecutionError("Bandit exited with code 2: tool failure")

    monkeypatch.setattr(scan_service.bandit_service, "run_scan", fail_scan)
    with TestClient(app) as client:
        response = client.post(
            "/api/scans",
            json={
                "scan_type": "demo",
                "target": "demo",
                "authorized": True,
                "enable_bandit": True,
                "enable_semgrep": False,
                "enable_ai": False,
            },
        )
        assert response.status_code == 200
        scan_id = response.json()["id"]

        detail = None
        for _ in range(120):
            detail = client.get(f"/api/scans/{scan_id}").json()
            if detail["status"] in {"completed", "partial", "failed", "stopped"}:
                break
            time.sleep(0.25)

        assert detail is not None
        assert detail["status"] == "failed"
        assert "Bandit exited with code 2" in detail["error_message"]
        assert detail["findings_count"] == 0


def test_demo_scan_without_external_tools_or_ollama_is_explicitly_partial(monkeypatch):
    def skip_tool(*args, **kwargs):
        del args, kwargs
        return [], "CLI not installed; skipped.", True

    def ollama_unavailable(base_url):
        del base_url
        return False, []

    monkeypatch.setattr(scan_service.bandit_service, "run_scan", skip_tool)
    monkeypatch.setattr(scan_service.semgrep_service, "run_scan", skip_tool)
    monkeypatch.setattr(ai_service_module, "check_ollama_status", ollama_unavailable)

    with TestClient(app) as client:
        response = client.post(
            "/api/scans",
            json={
                "scan_type": "demo",
                "target": "demo",
                "authorized": True,
                "enable_bandit": True,
                "enable_semgrep": True,
                "enable_ai": True,
            },
        )
        assert response.status_code == 200
        scan_id = response.json()["id"]

        detail = None
        for _ in range(40):
            detail = client.get(f"/api/scans/{scan_id}").json()
            if detail["status"] in {"completed", "partial", "failed", "stopped"}:
                break
            time.sleep(0.25)

        assert detail is not None
        assert detail["status"] == "partial"
        assert detail["findings_count"] >= 4
        assert detail["ai_enriched"] is False
        assert "Skipped analyzers: Bandit:" in detail["summary"]
        assert "Semgrep:" in detail["summary"]
        assert "Ollama unavailable" in detail["summary"]
