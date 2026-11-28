import io
import time
import zipfile
from fastapi.testclient import TestClient
from app.main import app


def test_zip_upload_scan_and_settings_and_directory_inspect():
    with TestClient(app) as client:
        # Directory inspect on demo_target
        inspect_resp = client.post("/api/scans/inspect-directory", json={"path": "demo_target"})
        assert inspect_resp.status_code == 200
        assert inspect_resp.json()["total_files"] >= 3

        # ZIP upload scan
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr(
                "sample.py",
                "import subprocess\ndef run(x):\n    return subprocess.run(x, shell=True)\n",
            )
        buf.seek(0)
        up_resp = client.post(
            "/api/scans/upload-zip",
            files={"file": ("sample_project.zip", buf.getvalue(), "application/zip")},
            data={"authorized": "true", "enable_ai": "false"},
        )
        assert up_resp.status_code == 200
        scan_id = up_resp.json()["id"]

        detail = None
        for _ in range(120):
            r = client.get(f"/api/scans/{scan_id}")
            detail = r.json()
            if detail["status"] in {"completed", "partial", "failed", "stopped"}:
                break
            time.sleep(0.25)

        assert detail is not None
        assert detail["status"] in {"completed", "partial"}
        assert detail["findings_count"] >= 1

        # Settings read/update
        s_get = client.get("/api/settings")
        assert s_get.status_code == 200
        current = s_get.json()
        s_put = client.put(
            "/api/settings",
            json={
                "ollama_base_url": current["ollama_base_url"],
                "ollama_model": current["ollama_model"],
                "ollama_enabled": current["ollama_enabled"],
                "allowed_hosts": ["localhost", "127.0.0.1", "::1"],
                "allow_localhost_only": True,
                "scan_timeout_seconds": 120,
            },
        )
        assert s_put.status_code == 200
        assert s_put.json()["allow_localhost_only"] is True
