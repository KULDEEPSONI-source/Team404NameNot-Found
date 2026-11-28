import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.security.safe_execution import ToolExecutionError, run_safe_command


RULES_PATH = Path(__file__).resolve().parent.parent / "security" / "semgrep_rules.yml"

SEVERITY_MAP = {
    "ERROR": "High",
    "WARNING": "Medium",
    "INFO": "Low",
}


class SemgrepService:
    """Runs Semgrep safely with argument arrays and local offline rules."""

    def run_scan(
        self,
        target_dir: Path,
        *,
        timeout_seconds: int = 90,
        cancel_event: Optional[threading.Event] = None,
    ) -> tuple[List[Dict[str, Any]], str, bool]:
        args = [
            "semgrep",
            "--config",
            str(RULES_PATH),
            "--json",
            "--no-git-ignore",
            "--quiet",
            str(target_dir),
        ]
        res = run_safe_command(
            args,
            timeout_seconds=timeout_seconds,
            cancel_event=cancel_event,
        )
        if not res.available:
            return [], "Semgrep CLI not installed; skipped Semgrep stage.", True
        if res.cancelled:
            return [], "Semgrep scan cancelled.", False
        if res.timed_out:
            raise ToolExecutionError("Semgrep scan timed out.")

        if not res.stdout.strip():
            raise ToolExecutionError(
                f"Semgrep exited with code {res.returncode} without JSON output."
            )

        try:
            payload = json.loads(res.stdout)
        except json.JSONDecodeError as exc:
            raise ToolExecutionError("Semgrep output could not be parsed as JSON.") from exc

        if not isinstance(payload, dict):
            raise ToolExecutionError("Semgrep returned an invalid JSON result.")
        if res.returncode != 0:
            detail = res.stderr.strip()[:1000]
            suffix = f": {detail}" if detail else ""
            raise ToolExecutionError(f"Semgrep exited with code {res.returncode}{suffix}")
        if payload.get("errors"):
            raise ToolExecutionError(f"Semgrep reported errors: {payload['errors']!r}"[:1200])

        findings: List[Dict[str, Any]] = []
        for item in payload.get("results", []):
            extra = item.get("extra", {})
            meta = extra.get("metadata", {})
            raw_sev = str(extra.get("severity", "WARNING")).upper()
            rel_path = self._relpath(target_dir, item.get("path", ""))
            line = item.get("start", {}).get("line")
            lines_snippet = extra.get("lines") or ""
            if str(lines_snippet).strip().lower() == "requires login":
                lines_snippet = self._read_source_line(target_dir, item.get("path", ""), line) or (
                    "Source excerpt unavailable."
                )
            cwe = meta.get("cwe")
            if isinstance(cwe, list):
                cwe = cwe[0] if cwe else None

            findings.append(
                {
                    "title": f"Semgrep: {item.get('check_id', 'rule').split('.')[-1].replace('-', ' ').title()}",
                    "category": meta.get("category", "Static Analysis"),
                    "severity": SEVERITY_MAP.get(raw_sev, "Medium"),
                    "confidence": "High" if raw_sev == "ERROR" else "Medium",
                    "cwe_id": str(cwe) if cwe else None,
                    "tool": "semgrep",
                    "file_or_endpoint": rel_path,
                    "line_number": int(line) if line else None,
                    "description": extra.get("message", "Semgrep static analysis rule matched."),
                    "evidence": f"Rule: {item.get('check_id')}\nLine {line}: {lines_snippet.strip()}".strip(),
                    "reproduction": f"Inspect `{rel_path}` around line {line} in the authorized source workspace.",
                    "remediation": extra.get("message", "Refactor the flagged pattern to use a safe API."),
                    "fix_code_example": None,
                }
            )

        return findings, f"Semgrep completed with {len(findings)} finding(s).", False

    @staticmethod
    def _relpath(root: Path, file_path: str) -> str:
        try:
            return str(Path(file_path).resolve().relative_to(root.resolve())).replace("\\", "/")
        except Exception:
            return file_path.replace("\\", "/")

    @staticmethod
    def _read_source_line(root: Path, file_path: str, line_number: Optional[int]) -> Optional[str]:
        if not file_path or not line_number:
            return None

        root_path = root.resolve()
        path = Path(file_path)
        candidates = [path] if path.is_absolute() else [Path.cwd() / path, root_path / path]
        for candidate in candidates:
            try:
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(root_path)
                if not resolved.is_file():
                    continue
                with resolved.open("r", encoding="utf-8", errors="replace") as source:
                    for current_line, text in enumerate(source, start=1):
                        if current_line == line_number:
                            return text.strip()[:1000]
            except (OSError, RuntimeError, ValueError):
                continue
        return None


semgrep_service = SemgrepService()
