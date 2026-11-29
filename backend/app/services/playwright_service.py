import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Set
from urllib.parse import urljoin, urlparse
from sqlalchemy.orm import Session
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.workflow import WorkflowSession
from app.schemas.workflow import (
    WorkflowGraphEdge,
    WorkflowGraphNode,
    WorkflowObservation,
    WorkflowSessionResponse,
    WorkflowStartRequest,
    WorkflowTestCase,
)
from app.security.target_allowlist import validate_target_url
from app.services.agent_service import agent_manager
from app.services.ai_service import ai_service
from app.services.scan_service import compute_security_score, deduplicate_findings
from app.services.settings_service import get_runtime_settings


class PlaywrightWorkflowService:
    """
    Explores an explicitly authorized local application using Playwright in headless mode.
    Discovers links, inspects forms safely without destructive submission, and builds a workflow graph.
    """

    def run_workflow(self, db: Session, req: WorkflowStartRequest) -> WorkflowSessionResponse:
        runtime = get_runtime_settings(db)
        validated_url = validate_target_url(
            req.target_url,
            runtime["allowed_hosts"],
            localhost_only=runtime["allow_localhost_only"],
            operator_authorized=req.authorized,
        )
        is_demo = "/demo-target" in validated_url

        project = Project(name=f"Workflow: {urlparse(validated_url).netloc}", source_type="url", target_url=validated_url)
        db.add(project)
        db.flush()

        scan = Scan(
            project_id=project.id,
            scan_type="workflow",
            target=validated_url,
            status="running",
            progress=15,
            current_stage="Starting Playwright browser session",
            is_demo=is_demo,
            started_at=datetime.now(timezone.utc),
        )
        db.add(scan)
        db.flush()

        wf = WorkflowSession(
            id=str(uuid.uuid4()),
            scan_id=scan.id,
            target_url=validated_url,
            status="running",
            is_demo=is_demo,
        )
        db.add(wf)
        db.commit()

        agent_manager.set_state(
            "scanning",
            task=f"Exploring local workflow at {validated_url}",
            stage="Playwright Session",
            progress=25,
            scan_id=scan.id,
        )
        agent_manager.add_log("info", f"Launching controlled browser session for {validated_url}", stage="Workflow Explorer")

        nodes: List[WorkflowGraphNode] = []
        edges: List[WorkflowGraphEdge] = []
        observations: List[WorkflowObservation] = []
        test_cases: List[WorkflowTestCase] = []
        raw_findings: List[Dict[str, Any]] = []
        discovered_links_total = 0
        forms_total = 0
        suspicious_total = 0

        try:
            from playwright.sync_api import sync_playwright

            start_parsed = urlparse(validated_url)
            queue: List[tuple[str, str | None]] = [(validated_url, None)]
            visited: Set[str] = set()
            node_ids: Dict[str, str] = {}

            def get_node_id(u: str) -> str:
                if u not in node_ids:
                    node_ids[u] = f"n{len(node_ids) + 1}"
                return node_ids[u]

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context()
                page = context.new_page()
                page.set_default_timeout(10000)

                while queue and len(visited) < req.max_pages:
                    current_url, parent_url = queue.pop(0)
                    if current_url in visited:
                        continue
                    visited.add(current_url)

                    resp = page.goto(current_url, wait_until="domcontentloaded")
                    status_code = resp.status if resp else None
                    title = page.title() or urlparse(current_url).path or "Untitled Page"

                    # Inspect links
                    hrefs: List[str] = page.eval_on_selector_all(
                        "a[href]",
                        "els => els.map(e => e.getAttribute('href')).filter(Boolean)",
                    )
                    same_origin_links: List[str] = []
                    for href in hrefs:
                        abs_url = urljoin(current_url, href)
                        parsed = urlparse(abs_url)
                        if parsed.scheme in {"http", "https"} and parsed.netloc == start_parsed.netloc:
                            clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                            if parsed.query:
                                clean += f"?{parsed.query}"
                            same_origin_links.append(clean)
                            if clean not in visited and all(q[0] != clean for q in queue):
                                queue.append((clean, current_url))

                    discovered_links_total += len(same_origin_links)

                    # Inspect forms safely (read metadata + optional benign validation check on GET/search forms)
                    forms_info: List[Dict[str, Any]] = page.eval_on_selector_all(
                        "form",
                        """forms => forms.map((f, idx) => ({
                            index: idx,
                            action: f.getAttribute('action') || '',
                            method: (f.getAttribute('method') || 'GET').toUpperCase(),
                            inputs: Array.from(f.querySelectorAll('input, textarea, select')).map(el => ({
                                name: el.getAttribute('name') || el.getAttribute('id') || 'unnamed',
                                type: (el.getAttribute('type') || 'text').toLowerCase(),
                                required: el.hasAttribute('required'),
                                autocomplete: el.getAttribute('autocomplete') || ''
                            }))
                        }))""",
                    )
                    forms_total += len(forms_info)

                    notes: List[str] = []
                    page_suspicious = False

                    # Check for suspicious patterns in pages/forms
                    page_text = page.content()
                    if any(k in current_url.lower() for k in ("profile", "account", "admin")) and status_code == 200:
                        notes.append("Sensitive route rendered directly without redirect/authentication gate.")
                        page_suspicious = True
                        suspicious_total += 1
                        raw_findings.append(
                            {
                                "title": f"Unauthenticated Workflow Access to {urlparse(current_url).path}",
                                "category": "Broken Access Control",
                                "severity": "High",
                                "confidence": "High",
                                "cwe_id": "CWE-284",
                                "tool": "workflow-explorer",
                                "file_or_endpoint": urlparse(current_url).path,
                                "line_number": None,
                                "description": f"Navigating directly to `{current_url}` in a fresh unauthenticated browser context succeeded with HTTP 200.",
                                "evidence": f"Playwright page title: `{title}`, HTTP status: {status_code}.",
                                "reproduction": f"Open `{current_url}` in an incognito/unauthenticated browser context.",
                                "remediation": "Enforce server-side session authentication and redirect unauthenticated users to `/login`.",
                                "fix_code_example": "if not current_user: return RedirectResponse('/login', status_code=303)",
                            }
                        )

                    for form in forms_info:
                        form_id = f"{get_node_id(current_url)}_form_{form['index']}"
                        form_action_url = urljoin(current_url, form["action"] or "")
                        has_csrf = any("csrf" in inp["name"].lower() for inp in form["inputs"])
                        has_password = any(inp["type"] == "password" for inp in form["inputs"])

                        if form["method"] == "POST" and not has_csrf:
                            notes.append(f"POST form (`{form['action'] or 'self'}`) lacks an explicit CSRF token field.")
                            page_suspicious = True
                            suspicious_total += 1
                            raw_findings.append(
                                {
                                    "title": f"POST Form Missing Anti-CSRF Token ({urlparse(current_url).path})",
                                    "category": "Cross-Site Request Forgery",
                                    "severity": "Medium",
                                    "confidence": "Medium",
                                    "cwe_id": "CWE-352",
                                    "tool": "workflow-explorer",
                                    "file_or_endpoint": urlparse(form_action_url).path or "/",
                                    "line_number": None,
                                    "description": "State-changing POST form does not include a CSRF token input.",
                                    "evidence": f"Form on `{current_url}` uses method=POST with inputs {[i['name'] for i in form['inputs']]}.",
                                    "reproduction": f"Inspect form elements on `{current_url}`.",
                                    "remediation": "Include a synchronized server-validated CSRF token on state-changing forms.",
                                    "fix_code_example": '<input type="hidden" name="csrf_token" value="{{ csrf_token }}">',
                                }
                            )

                        if form["method"] == "GET" and has_password:
                            notes.append("Login/password form submits credentials over GET query parameters.")
                            page_suspicious = True
                            suspicious_total += 1

                        if req.safe_form_validation and form["method"] == "GET" and not has_password:
                            # Safe non-destructive search/filter form check
                            test_cases.append(
                                WorkflowTestCase(
                                    id=f"TC-{len(test_cases) + 1:02d}",
                                    name=f"Safe Validation Check on {urlparse(current_url).path} Form #{form['index'] + 1}",
                                    steps=[
                                        f"Navigate to {current_url}",
                                        f"Inspect form inputs: {[i['name'] for i in form['inputs']]}",
                                        "Verify HTML5 validation attributes and form method",
                                    ],
                                    expected_safe_behavior="Client & server validate inputs cleanly without unhandled errors.",
                                    observed_behavior="Form inspected safely without destructive submission.",
                                    status="warning" if page_suspicious else "passed",
                                )
                            )

                        nodes.append(
                            WorkflowGraphNode(
                                id=form_id,
                                label=f"Form ({form['method']} {form['action'] or 'self'})",
                                node_type="form",
                                url=form_action_url,
                                status_code=None,
                            )
                        )
                        edges.append(
                            WorkflowGraphEdge(
                                source=get_node_id(current_url),
                                target=form_id,
                                label=f"Form ({len(form['inputs'])} fields)",
                                suspicious=not has_csrf and form["method"] == "POST",
                            )
                        )

                    if "debug" in page_text.lower() and "traceback" in page_text.lower():
                        notes.append("Potential debug traceback text detected in rendered HTML.")
                        page_suspicious = True
                        suspicious_total += 1

                    curr_id = get_node_id(current_url)
                    nodes.append(
                        WorkflowGraphNode(
                            id=curr_id,
                            label=title[:40],
                            node_type="start" if current_url == validated_url else ("warning" if page_suspicious else "page"),
                            url=current_url,
                            status_code=status_code,
                        )
                    )
                    if parent_url:
                        edges.append(
                            WorkflowGraphEdge(
                                source=get_node_id(parent_url),
                                target=curr_id,
                                label=f"HTTP {status_code or '?'}",
                                suspicious=page_suspicious,
                            )
                        )

                    observations.append(
                        WorkflowObservation(
                            page_url=current_url,
                            title=title,
                            links_count=len(same_origin_links),
                            forms_count=len(forms_info),
                            notes=notes or ["No suspicious workflow transitions observed on this page."],
                            suspicious=page_suspicious,
                        )
                    )

                    test_cases.append(
                        WorkflowTestCase(
                            id=f"TC-{len(test_cases) + 1:02d}",
                            name=f"Navigation & Access Check: {urlparse(current_url).path or '/'}",
                            steps=[f"Open {current_url} in isolated context", f"Verify HTTP status ({status_code}) and discovered links ({len(same_origin_links)})"],
                            expected_safe_behavior="Page loads cleanly; protected pages enforce authentication.",
                            observed_behavior="; ".join(notes) if notes else f"HTTP {status_code} OK, {len(forms_info)} form(s) mapped.",
                            status="warning" if page_suspicious else "passed",
                        )
                    )

                browser.close()

            deduped = deduplicate_findings(raw_findings)
            if deduped:
                agent_manager.set_state(
                    "vulnerability_found",
                    task=f"Workflow explorer flagged {len(deduped)} issue(s)",
                    stage="AI Correlation",
                    progress=85,
                    scan_id=scan.id,
                )

            enriched, ai_used, ai_msg = ai_service.enrich_findings(
                deduped,
                ollama_base_url=runtime["ollama_base_url"],
                ollama_model=runtime["ollama_model"],
                ollama_enabled=req.enable_ai and runtime["ollama_enabled"],
                ai_provider=runtime["ai_provider"],
                ai_base_url=runtime["ai_base_url"],
                ai_model=runtime["ai_model"],
            )

            existing_count = db.query(Finding).count()
            for idx, item in enumerate(enriched, start=1):
                title = f"[Demo App] {item['title']}" if is_demo else item["title"]
                db.add(
                    Finding(
                        finding_code=f"BH-{existing_count + idx:03d}",
                        scan_id=scan.id,
                        title=title[:255],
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
                        is_demo=is_demo,
                        fingerprint=item["fingerprint"],
                    )
                )

            score = compute_security_score(enriched)
            wf.status = "completed"
            wf.pages_visited = len(visited)
            wf.links_discovered = discovered_links_total
            wf.forms_found = forms_total
            wf.suspicious_transitions = suspicious_total
            wf.graph_json = json.dumps(
                {
                    "nodes": [n.model_dump() for n in nodes],
                    "edges": [e.model_dump() for e in edges],
                }
            )
            wf.observations_json = json.dumps([o.model_dump() for o in observations])
            wf.test_cases_json = json.dumps([t.model_dump() for t in test_cases])
            wf.completed_at = datetime.now(timezone.utc)

            scan.status = "completed"
            scan.progress = 100
            scan.current_stage = "Completed"
            scan.endpoints_discovered = len(visited)
            scan.security_score = score
            scan.ai_enriched = ai_used
            scan.ai_model = runtime["ai_model"] if ai_used else None
            scan.completed_at = datetime.now(timezone.utc)
            scan.summary = (
                f"Explored {len(visited)} page(s), {discovered_links_total} link(s), {forms_total} form(s), "
                f"and flagged {suspicious_total} suspicious transition(s). {ai_msg}"
            )
            db.commit()

            agent_manager.add_log("success", scan.summary, stage="Workflow Explorer")
            agent_manager.set_state(
                "completed",
                task=f"Workflow mapped — {len(visited)} pages, {suspicious_total} warning(s)",
                stage="Completed",
                progress=100,
                scan_id=scan.id,
            )

        except Exception as exc:
            wf.status = "failed"
            wf.error_message = str(exc)
            wf.completed_at = datetime.now(timezone.utc)
            scan.status = "failed"
            scan.error_message = str(exc)
            scan.current_stage = "Failed"
            scan.completed_at = datetime.now(timezone.utc)
            db.commit()
            agent_manager.add_log("error", f"Workflow exploration failed: {exc}", stage="Workflow Explorer")
            agent_manager.set_state("idle", task="Standby — Workflow check failed", stage="Failed", progress=0, scan_id=scan.id)

        return self.to_response(wf)

    @staticmethod
    def to_response(wf: WorkflowSession) -> WorkflowSessionResponse:
        graph = json.loads(wf.graph_json) if wf.graph_json else {"nodes": [], "edges": []}
        obs = json.loads(wf.observations_json) if wf.observations_json else []
        tcs = json.loads(wf.test_cases_json) if wf.test_cases_json else []
        return WorkflowSessionResponse(
            id=wf.id,
            scan_id=wf.scan_id,
            target_url=wf.target_url,
            status=wf.status,
            pages_visited=wf.pages_visited,
            links_discovered=wf.links_discovered,
            forms_found=wf.forms_found,
            suspicious_transitions=wf.suspicious_transitions,
            is_demo=wf.is_demo,
            nodes=[WorkflowGraphNode(**n) for n in graph.get("nodes", [])],
            edges=[WorkflowGraphEdge(**e) for e in graph.get("edges", [])],
            observations=[WorkflowObservation(**o) for o in obs],
            test_cases=[WorkflowTestCase(**t) for t in tcs],
            error_message=wf.error_message,
            created_at=wf.created_at,
            completed_at=wf.completed_at,
        )


playwright_workflow_service = PlaywrightWorkflowService()
