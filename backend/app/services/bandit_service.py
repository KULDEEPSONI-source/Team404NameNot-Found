import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.security.safe_execution import ToolExecutionError, run_safe_command


SEVERITY_MAP = {
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
}

CONFIDENCE_MAP = {
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
}


class BanditService:
    """Runs Bandit Python security linter safely using argument arrays."""

    def run_scan(
        self,
        target_dir: Path,
        *,
        timeout_seconds: int = 90,
        cancel_event: Optional[threading.Event] = None,
    ) -> tuple[List[Dict[str, Any]], str, bool]:
        args = [
            "bandit",
            "-r",
            str(target_dir),
            "-f",
            "json",
            "-q",
            "-x",
            ".venv,venv,node_modules,.git,__pycache__",
        ]
        res = run_safe_command(
            args,
            timeout_seconds=timeout_seconds,
            cancel_event=cancel_event,
        )
        if not res.available:
            return [], "Bandit CLI not installed; skipped Bandit stage.", True
        if res.cancelled:
            return [], "Bandit scan cancelled.", False
        if res.timed_out:
            raise ToolExecutionError("Bandit scan timed out.")

        if not res.stdout.strip():
            raise ToolExecutionError(
                f"Bandit exited with code {res.returncode} without JSON output."
            )

        try:
            payload = json.loads(res.stdout)
        except json.JSONDecodeError as exc:
            raise ToolExecutionError("Bandit output could not be parsed as JSON.") from exc

        if not isinstance(payload, dict):
            raise ToolExecutionError("Bandit returned an invalid JSON result.")
        if payload.get("errors"):
            raise ToolExecutionError(f"Bandit reported errors: {payload['errors']!r}"[:1200])
        if res.returncode not in {0, 1} or (res.returncode == 1 and not payload.get("results")):
            detail = res.stderr.strip()[:1000]
            suffix = f": {detail}" if detail else ""
            raise ToolExecutionError(f"Bandit exited with code {res.returncode}{suffix}")

        findings: List[Dict[str, Any]] = []
        for item in payload.get("results", []):
            raw_sev = str(item.get("issue_severity", "MEDIUM")).upper()
            raw_conf = str(item.get("issue_confidence", "MEDIUM")).upper()
            rel_path = self._relpath(target_dir, item.get("filename", ""))
            line = item.get("line_number")
            cwe_obj = item.get("issue_cwe") or {}
            cwe_id = f"CWE-{cwe_obj['id']}" if isinstance(cwe_obj, dict) and cwe_obj.get("id") else None
            test_id = item.get("test_id", "B000")
            test_name = item.get("test_name", "bandit_check")

            findings.append(
                {
                    "title": f"Bandit [{test_id}]: {test_name.replace('_', ' ').title()}",
                    "category": "Python Security",
                    "severity": SEVERITY_MAP.get(raw_sev, "Medium"),
                    "confidence": CONFIDENCE_MAP.get(raw_conf, "Medium"),
                    "cwe_id": cwe_id,
                    "tool": "bandit",
                    "file_or_endpoint": rel_path,
                    "line_number": int(line) if line else None,
                    "description": item.get("issue_text", "Bandit identified an insecure Python pattern."),
                    "evidence": f"Test {test_id} ({test_name}) at line {line}:\n{item.get('code', '').strip()}".strip(),
                    "reproduction": f"Open `{rel_path}` at line {line} and inspect the flagged `{test_name}` call.",
                    "remediation": f"Replace the insecure pattern flagged by Bandit {test_id} with a hardened alternative.",
                    "fix_code_example": None,
                }
            )

        return findings, f"Bandit completed with {len(findings)} finding(s).", False

    @staticmethod
    def _relpath(root: Path, file_path: str) -> str:
        try:
            return str(Path(file_path).resolve().relative_to(root.resolve())).replace("\\", "/")
        except Exception:
            return file_path.replace("\\", "/")


bandit_service = BanditService()
