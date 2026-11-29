import json
from pathlib import Path
import pytest
import app.services.ai_service as ai_module
import app.services.bandit_service as bandit_module
import app.services.semgrep_service as semgrep_module
from app.config import DEMO_TARGET_DIR
from app.security.safe_execution import CommandResult, ToolExecutionError
from app.security.file_validation import list_scannable_files
from app.services.ai_service import ai_service
from app.services.bandit_service import bandit_service
from app.services.scan_service import deduplicate_findings
from app.services.semgrep_service import semgrep_service
from app.services.static_analyzer import static_analyzer


def _command_result_stub(result: CommandResult):
    def stub(*args, **kwargs):
        del args, kwargs
        return result

    return stub


def test_static_analyzer_detects_demo_vulnerabilities():
    files = list_scannable_files(DEMO_TARGET_DIR)
    assert len(files) >= 3
    findings = static_analyzer.analyze_files(DEMO_TARGET_DIR, files)
    titles = [f["title"] for f in findings]
    assert any("SQL Injection" in t for t in titles)
    assert any("shell=True" in t for t in titles)
    assert any("pickle" in t.lower() for t in titles)
    assert any("Outdated Dependency" in t for t in titles)


def test_static_analyzer_avoids_naive_keyword_false_positives(tmp_path: Path):
    clean_file = tmp_path / "clean_notes.py"
    clean_file.write_text(
        "# Mentioning password, eval, or sql in comments should never trigger findings.\n"
        "def safe_greet(name: str) -> str:\n"
        "    return f'Hello, {name}'\n",
        encoding="utf-8",
    )
    findings = static_analyzer.analyze_files(tmp_path, [clean_file])
    assert findings == []


def test_bandit_scans_builtin_demo_target():
    findings, message, skipped = bandit_service.run_scan(DEMO_TARGET_DIR, timeout_seconds=90)

    assert not skipped
    assert "Bandit completed" in message
    assert any("[B602]" in finding["title"] for finding in findings)


def test_semgrep_scans_builtin_demo_target():
    findings, message, skipped = semgrep_service.run_scan(DEMO_TARGET_DIR, timeout_seconds=90)

    assert not skipped
    assert "Semgrep completed" in message
    assert any(finding["cwe_id"] == "CWE-78" for finding in findings)


def test_ai_service_falls_back_gracefully_when_ollama_unavailable():
    sample = [
        {
            "title": "Test Finding",
            "description": "Sample issue",
            "remediation": "Use safe API",
            "severity": "Medium",
            "file_or_endpoint": "app.py",
        }
    ]
    enriched, ai_used, msg = ai_service.enrich_findings(
        sample,
        ollama_base_url="http://127.0.0.1:59999",
        ollama_model="llama3.2",
        ollama_enabled=True,
    )
    assert ai_used is False
    assert "fallback" in msg.lower() or "unavailable" in msg.lower()
    assert enriched[0]["ai_explanation"].startswith("[Deterministic Security Guidance")


def test_ai_service_falls_back_when_requested_model_is_unavailable(monkeypatch):
    finding = {
        "title": "Test Finding",
        "description": "Sample issue",
        "remediation": "Use safe API",
        "severity": "Medium",
        "file_or_endpoint": "app.py",
    }

    def no_model_response(item, *, base_url, model):
        del item, base_url, model
        return None

    def available_without_models(base_url):
        del base_url
        return True, []

    monkeypatch.setattr(ai_module, "check_ollama_status", available_without_models)
    monkeypatch.setattr(ai_service, "_query_ollama", no_model_response)

    enriched, ai_used, message = ai_service.enrich_findings(
        [finding],
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="missing-local-model",
        ollama_enabled=True,
    )

    assert not ai_used
    assert "generation failed" in message.lower()
    assert "missing-local-model" in enriched[0]["ai_explanation"]
    assert enriched[0]["ai_explanation"].startswith("[Deterministic Security Guidance")


def test_ai_service_reports_hosted_generation_and_fallback_per_finding(monkeypatch):
    finding = {
        "title": "Test Finding",
        "description": "Sample issue",
        "remediation": "Use safe API",
        "severity": "Medium",
        "file_or_endpoint": "app.py",
        "evidence": "Verified evidence",
    }

    monkeypatch.setattr(
        ai_module,
        "check_openai_compatible_status",
        lambda base_url, api_key: (True, ["hosted-model"], "connected"),
    )
    monkeypatch.setattr(ai_module.settings, "ai_api_key", "backend-only-test-key")
    monkeypatch.setattr(
        ai_service,
        "_query_openai_compatible",
        lambda item, **kwargs: (
            ("Generated explanation from verified evidence.", "")
            if item["title"] == "Test Finding"
            else (None, "Hosted AI provider rate limit reached (HTTP 429).")
        ),
    )

    enriched, ai_used, message = ai_service.enrich_findings(
        [finding, {**finding, "title": "Second Finding"}],
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.2",
        ollama_enabled=True,
        ai_provider="openai-compatible",
        ai_base_url="https://ai.example.test/v1",
        ai_model="hosted-model",
    )

    assert ai_used
    assert enriched[0]["ai_explanation"] == "Generated explanation from verified evidence."
    assert enriched[1]["ai_explanation"].startswith("[Deterministic Security Guidance")
    assert "generated guidance for 1 of 2 finding(s)" in message
    assert "deterministic fallback used for 1" in message


def test_ai_service_marks_hosted_provider_unavailable_as_deterministic(monkeypatch):
    finding = {
        "title": "Test Finding",
        "description": "Sample issue",
        "remediation": "Use safe API",
        "severity": "Medium",
        "file_or_endpoint": "app.py",
    }
    monkeypatch.setattr(
        ai_module,
        "check_openai_compatible_status",
        lambda base_url, api_key: (
            False,
            [],
            "AI_API_KEY is not configured on the backend; deterministic fallback active.",
        ),
    )

    enriched, ai_used, message = ai_service.enrich_findings(
        [finding],
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.2",
        ollama_enabled=True,
        ai_provider="openai-compatible",
        ai_base_url="https://ai.example.test/v1",
        ai_model="hosted-model",
    )

    assert not ai_used
    assert "AI_API_KEY is not configured" in message
    assert enriched[0]["ai_explanation"].startswith("[Deterministic Security Guidance")


def test_bandit_accepts_findings_exit_code_and_normalizes_output(monkeypatch, tmp_path: Path):
    source = tmp_path / "unsafe.py"
    source.write_text("import subprocess\n", encoding="utf-8")
    payload = {
        "results": [
            {
                "issue_severity": "HIGH",
                "issue_confidence": "HIGH",
                "filename": str(source),
                "line_number": 1,
                "issue_cwe": {"id": 78},
                "test_id": "B602",
                "test_name": "subprocess_popen_with_shell_equals_true",
                "issue_text": "subprocess call with shell=True",
                "code": "subprocess.run(command, shell=True)",
            }
        ],
        "errors": [],
    }
    monkeypatch.setattr(bandit_module, "run_safe_command", _command_result_stub(CommandResult(1, json.dumps(payload), "")))

    findings, message, skipped = bandit_service.run_scan(tmp_path)

    assert not skipped
    assert len(findings) == 1
    assert findings[0]["cwe_id"] == "CWE-78"
    assert "1 finding" in message


@pytest.mark.parametrize(
    ("module", "service", "stdout"),
    [
        (semgrep_module, semgrep_service, '{"results": []}'),
        (bandit_module, bandit_service, '{"results": [], "errors": []}'),
    ],
)
def test_security_tool_failure_is_not_reported_as_empty_success(
    monkeypatch, tmp_path: Path, module, service, stdout: str
):
    monkeypatch.setattr(module, "run_safe_command", _command_result_stub(CommandResult(2, stdout, "tool failure")))

    with pytest.raises(ToolExecutionError, match="exited with code 2"):
        service.run_scan(tmp_path)


def test_unavailable_semgrep_is_explicitly_skipped(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        semgrep_module,
        "run_safe_command",
        _command_result_stub(CommandResult(-1, "", "missing", available=False)),
    )

    findings, message, skipped = semgrep_service.run_scan(tmp_path)

    assert findings == []
    assert skipped
    assert "not installed" in message


def test_semgrep_parses_valid_json_results(monkeypatch, tmp_path: Path):
    source = tmp_path / "unsafe.py"
    source.write_text("\n" * 6 + "subprocess.run(command, shell=True)\n", encoding="utf-8")
    payload = {
        "results": [
            {
                "check_id": "bughunter-python-subprocess-shell",
                "path": str(source),
                "start": {"line": 7},
                "extra": {
                    "severity": "ERROR",
                    "metadata": {"cwe": ["CWE-78"], "category": "Command Injection"},
                    "lines": "requires login",
                    "message": "Use a safe subprocess invocation.",
                },
            }
        ],
        "errors": [],
    }
    monkeypatch.setattr(semgrep_module, "run_safe_command", _command_result_stub(CommandResult(0, json.dumps(payload), "")))

    findings, message, skipped = semgrep_service.run_scan(tmp_path)

    assert not skipped
    assert len(findings) == 1
    assert findings[0]["severity"] == "High"
    assert findings[0]["cwe_id"] == "CWE-78"
    assert findings[0]["line_number"] == 7
    assert "subprocess.run(command, shell=True)" in findings[0]["evidence"]
    assert "requires login" not in findings[0]["evidence"]
    assert "1 finding" in message


def test_duplicate_findings_merge_tool_names_but_keep_distinct_lines():
    duplicate = {
        "title": "Possible command injection",
        "category": "Command Injection",
        "severity": "Medium",
        "cwe_id": "CWE-78",
        "tool": "bandit",
        "file_or_endpoint": "app.py",
        "line_number": 12,
    }
    raw_findings = [
        dict(duplicate),
        {**duplicate, "tool": "semgrep", "severity": "High"},
        {**duplicate, "line_number": 13},
    ]

    findings = deduplicate_findings(raw_findings)

    assert len(findings) == 2
    assert findings[0]["severity"] == "High"
    assert findings[0]["tool"] == "bandit, semgrep"
    assert len({finding["fingerprint"] for finding in findings}) == 2


def test_duplicate_fallback_signature_uses_title_when_cwe_is_missing():
    base = {
        "category": "Input Validation",
        "severity": "Medium",
        "tool": "api-lab",
        "file_or_endpoint": "GET /items",
        "line_number": None,
    }

    findings = deduplicate_findings(
        [
            {**base, "title": "Invalid limit"},
            {**base, "title": "Unhandled server exception"},
        ]
    )

    assert len(findings) == 2
