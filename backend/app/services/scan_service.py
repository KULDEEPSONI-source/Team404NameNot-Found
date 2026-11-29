import hashlib
import json
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.config import DEMO_TARGET_DIR
from app.database import SessionLocal
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.security.file_validation import list_scannable_files
from app.services.agent_service import agent_manager
from app.services.ai_service import ai_service
from app.services.bandit_service import bandit_service
from app.services.event_bus import event_bus
from app.services.semgrep_service import semgrep_service
from app.services.settings_service import get_runtime_settings
from app.services.static_analyzer import static_analyzer


SEVERITY_PENALTIES = {
    "Critical": 18.0,
    "High": 11.0,
    "Medium": 5.0,
    "Low": 2.0,
    "Informational": 0.5,
}


def compute_security_score(findings: List[Dict[str, Any]]) -> float:
    score = 100.0
    for f in findings:
        score -= SEVERITY_PENALTIES.get(f.get("severity", "Low"), 2.0)
    return round(max(5.0, min(100.0, score)), 1)


def deduplicate_findings(raw_findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Merge duplicate findings sharing file/endpoint, line, and CWE/title signature."""
    seen: Dict[str, Dict[str, Any]] = {}
    severity_rank = {"Critical": 5, "High": 4, "Medium": 3, "Low": 2, "Informational": 1}

    for item in raw_findings:
        cwe_id = item.get("cwe_id")
        signature = (
            f"cwe:{cwe_id}"
            if cwe_id
            else f"{item.get('category', '')}:{item.get('title', '').strip().lower()}"
        )
        key_base = f"{item.get('file_or_endpoint', '')}|{item.get('line_number', '')}|{signature}"
        fingerprint = hashlib.sha256(key_base.encode("utf-8")).hexdigest()[:24]
        item["fingerprint"] = fingerprint

        if fingerprint not in seen:
            seen[fingerprint] = item
        else:
            existing = seen[fingerprint]
            existing_tools = [tool.strip() for tool in existing["tool"].split(",")]
            if item["tool"] not in existing_tools:
                merged_tools = f"{existing['tool']}, {item['tool']}"
            else:
                merged_tools = existing["tool"]
            if severity_rank.get(item.get("severity", "Low"), 1) > severity_rank.get(existing.get("severity", "Low"), 1):
                item["tool"] = merged_tools
                seen[fingerprint] = item
            else:
                existing["tool"] = merged_tools
    return list(seen.values())


class ScanOrchestrator:
    """Coordinates background code/demo scans with cancellation, progress events, and DB persistence."""

    def __init__(self) -> None:
        self._cancel_events: Dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def create_and_start_code_scan(
        self,
        db: Session,
        *,
        target_dir: Path,
        display_target: str,
        project_name: str,
        scan_type: str = "code",
        is_demo: bool = False,
        cleanup_temp_root: Optional[Path] = None,
        enable_semgrep: bool = True,
        enable_bandit: bool = True,
        enable_ai: bool = True,
    ) -> Scan:
        project = Project(
            name=project_name,
            source_type="demo" if is_demo else "local_dir",
            target_path=display_target,
        )
        db.add(project)
        db.flush()

        scan = Scan(
            project_id=project.id,
            scan_type=scan_type,
            target=display_target,
            status="queued",
            progress=0,
            current_stage="Queued",
            is_demo=is_demo,
            config_json=json.dumps(
                {
                    "enable_semgrep": enable_semgrep,
                    "enable_bandit": enable_bandit,
                    "enable_ai": enable_ai,
                    "is_demo": is_demo,
                }
            ),
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        cancel_event = threading.Event()
        with self._lock:
            self._cancel_events[scan.id] = cancel_event

        thread = threading.Thread(
            target=self._run_code_scan_worker,
            args=(scan.id, target_dir, cleanup_temp_root, cancel_event, enable_semgrep, enable_bandit, enable_ai),
            daemon=True,
        )
        thread.start()
        return scan

    def stop_scan(self, db: Session, scan_id: str) -> Optional[Scan]:
        scan = db.get(Scan, scan_id)
        if not scan:
            return None
        with self._lock:
            ev = self._cancel_events.get(scan_id)
            if ev:
                ev.set()
        if scan.status in {"queued", "running", "analysing"}:
            scan.status = "stopped"
            scan.current_stage = "Stopped by operator"
            scan.completed_at = datetime.now(timezone.utc)
            db.commit()
            agent_manager.add_log("warning", f"Scan {scan_id[:8]} stopped by operator.", stage="Stopped")
            agent_manager.set_state(
                "idle",
                task="Standby — Scan stopped by operator",
                stage="Stopped",
                progress=scan.progress,
                scan_id=scan.id,
            )
        return scan

    def _run_code_scan_worker(
        self,
        scan_id: str,
        target_dir: Path,
        cleanup_temp_root: Optional[Path],
        cancel_event: threading.Event,
        enable_semgrep: bool,
        enable_bandit: bool,
        enable_ai: bool,
    ) -> None:
        db = SessionLocal()
        try:
            scan = db.get(Scan, scan_id)
            if not scan:
                return
            runtime = get_runtime_settings(db)
            timeout_sec = int(runtime.get("scan_timeout_seconds", 120))

            scan.status = "running"
            scan.started_at = datetime.now(timezone.utc)
            scan.progress = 10
            scan.current_stage = "Discovering source files"
            db.commit()
            event_bus.publish_sync(
                "scan_progress",
                {"scan_id": scan_id, "progress": 10, "stage": scan.current_stage, "status": "running"},
            )

            agent_manager.set_state(
                "scanning",
                task=f"Scanning {'Demo Target' if scan.is_demo else scan.target}",
                stage="File Discovery",
                progress=10,
                scan_id=scan_id,
            )
            agent_manager.add_log("info", f"Enumerating scannable source files in {scan.target}", stage="File Discovery")

            files = list_scannable_files(target_dir)
            scan.files_scanned = len(files)
            scan.progress = 25
            scan.current_stage = f"AST & Secret Analysis ({len(files)} files)"
            db.commit()
            event_bus.publish_sync("scan_progress", {"scan_id": scan_id, "progress": 25, "stage": scan.current_stage, "status": "running"})

            if cancel_event.is_set():
                return self._finalize_stopped(db, scan)

            raw_findings: List[Dict[str, Any]] = []
            skipped_tools: List[str] = []

            # Stage 1: Built-in AST + Config + Secret analyzer
            ast_findings = static_analyzer.analyze_files(target_dir, files)
            raw_findings.extend(ast_findings)
            agent_manager.add_log("info", f"Built-in AST & configuration engine produced {len(ast_findings)} observation(s).", stage="AST Analysis")

            if cancel_event.is_set():
                return self._finalize_stopped(db, scan)

            # Stage 2: Bandit
            scan.progress = 48
            scan.current_stage = "Running Bandit Python security checks"
            db.commit()
            event_bus.publish_sync("scan_progress", {"scan_id": scan_id, "progress": 48, "stage": scan.current_stage, "status": "running"})
            if enable_bandit:
                agent_manager.add_log("info", "Executing Bandit static analyzer...", stage="Bandit")
                bandit_findings, bandit_msg, bandit_skipped = bandit_service.run_scan(
                    target_dir, timeout_seconds=timeout_sec, cancel_event=cancel_event
                )
                raw_findings.extend(bandit_findings)
                if bandit_skipped:
                    skipped_tools.append(f"Bandit: {bandit_msg}")
                agent_manager.add_log("info", bandit_msg, stage="Bandit")

            if cancel_event.is_set():
                return self._finalize_stopped(db, scan)

            # Stage 3: Semgrep
            scan.progress = 68
            scan.current_stage = "Running Semgrep pattern analysis"
            db.commit()
            event_bus.publish_sync("scan_progress", {"scan_id": scan_id, "progress": 68, "stage": scan.current_stage, "status": "running"})
            if enable_semgrep:
                agent_manager.add_log("info", "Executing Semgrep offline security ruleset...", stage="Semgrep")
                semgrep_findings, semgrep_msg, semgrep_skipped = semgrep_service.run_scan(
                    target_dir, timeout_seconds=timeout_sec, cancel_event=cancel_event
                )
                raw_findings.extend(semgrep_findings)
                if semgrep_skipped:
                    skipped_tools.append(f"Semgrep: {semgrep_msg}")
                agent_manager.add_log("info", semgrep_msg, stage="Semgrep")

            if cancel_event.is_set():
                return self._finalize_stopped(db, scan)

            # Stage 4: Normalize, deduplicate, and AI enrichment
            scan.status = "analysing"
            scan.progress = 82
            scan.current_stage = "Correlating evidence & AI remediation"
            db.commit()
            event_bus.publish_sync(
                "scan_progress",
                {"scan_id": scan_id, "progress": 82, "stage": scan.current_stage, "status": "analysing"},
            )

            deduped = deduplicate_findings(raw_findings)
            if deduped:
                agent_manager.set_state(
                    "vulnerability_found",
                    task=f"Detected {len(deduped)} security finding(s) — correlating evidence",
                    stage="Vulnerability Correlation",
                    progress=82,
                    scan_id=scan_id,
                )
            else:
                agent_manager.set_state(
                    "analysing",
                    task="Correlating findings and verifying posture",
                    stage="AI Correlation",
                    progress=82,
                    scan_id=scan_id,
                )

            enriched, ai_used, ai_msg = ai_service.enrich_findings(
                deduped,
                ollama_base_url=runtime["ollama_base_url"],
                ollama_model=runtime["ollama_model"],
                ollama_enabled=enable_ai and runtime["ollama_enabled"],
                ai_provider=runtime["ai_provider"],
                ai_base_url=runtime["ai_base_url"],
                ai_model=runtime["ai_model"],
            )
            agent_manager.add_log("info", ai_msg, stage="AI Engine")

            # Persist findings
            existing_count = db.query(Finding).count()
            for idx, item in enumerate(enriched, start=1):
                code = f"BH-{existing_count + idx:03d}"
                if scan.is_demo and "[Demo App]" not in item["title"]:
                    item["title"] = f"[Demo App] {item['title']}"
                db.add(
                    Finding(
                        finding_code=code,
                        scan_id=scan.id,
                        title=item["title"][:255],
                        category=item["category"],
                        severity=item["severity"],
                        confidence=item["confidence"],
                        cwe_id=item.get("cwe_id"),
                        tool=item["tool"],
                        file_or_endpoint=item["file_or_endpoint"],
                        line_number=item.get("line_number"),
                        description=item["description"],
                        evidence=item["evidence"],
                        reproduction=item["reproduction"],
                        remediation=item["remediation"],
                        fix_code_example=item.get("fix_code_example"),
                        ai_explanation=item.get("ai_explanation"),
                        status="open",
                        is_demo=scan.is_demo,
                        fingerprint=item["fingerprint"],
                    )
                )

            score = compute_security_score(enriched)
            scan.status = "partial" if skipped_tools else "completed"
            scan.progress = 100
            scan.current_stage = "Completed with skipped tools" if skipped_tools else "Completed"
            scan.security_score = score
            scan.ai_enriched = ai_used
            scan.ai_model = runtime["ai_model"] if ai_used else None
            scan.completed_at = datetime.now(timezone.utc)
            skipped_summary = f" Skipped analyzers: {'; '.join(skipped_tools)}." if skipped_tools else ""
            completion = "Partially completed" if skipped_tools else "Completed"
            scan.summary = (
                f"Scan {completion.lower()}: scanned {len(files)} file(s) and identified "
                f"{len(enriched)} unique finding(s). Security score: {score}/100."
                f"{skipped_summary} {ai_msg}"
            )
            db.commit()

            event_bus.publish_sync(
                "scan_progress",
                {
                    "scan_id": scan_id,
                    "progress": 100,
                    "stage": scan.current_stage,
                    "status": scan.status,
                    "findings_count": len(enriched),
                    "security_score": score,
                },
            )
            agent_manager.add_log("warning" if skipped_tools else "success", scan.summary, stage=scan.current_stage)
            agent_manager.set_state(
                "completed",
                task=(
                    f"Scan finished with skipped analyzer(s) — {len(enriched)} finding(s)"
                    if skipped_tools
                    else f"Scan completed — {len(enriched)} finding(s), score {score}/100"
                ),
                stage=scan.current_stage,
                progress=100,
                scan_id=scan_id,
            )
        except Exception as exc:
            scan = db.get(Scan, scan_id)
            if scan:
                scan.status = "failed"
                scan.error_message = str(exc)
                scan.current_stage = "Failed"
                scan.completed_at = datetime.now(timezone.utc)
                db.commit()
            event_bus.publish_sync(
                "scan_progress",
                {
                    "scan_id": scan_id,
                    "progress": scan.progress if scan else 0,
                    "stage": "Failed",
                    "status": "failed",
                    "error_message": str(exc),
                },
            )
            agent_manager.add_log("error", f"Scan failed: {exc}", stage="Error")
            agent_manager.set_state("idle", task="Standby — Last scan failed", stage="Failed", progress=0, scan_id=scan_id)
        finally:
            with self._lock:
                self._cancel_events.pop(scan_id, None)
            if cleanup_temp_root:
                shutil.rmtree(cleanup_temp_root, ignore_errors=True)
            db.close()

    def _finalize_stopped(self, db: Session, scan: Scan) -> None:
        scan.status = "stopped"
        scan.current_stage = "Stopped by operator"
        scan.completed_at = datetime.now(timezone.utc)
        db.commit()
        event_bus.publish_sync("scan_progress", {"scan_id": scan.id, "progress": scan.progress, "stage": "Stopped", "status": "stopped"})


scan_orchestrator = ScanOrchestrator()
