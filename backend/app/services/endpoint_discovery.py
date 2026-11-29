import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse
import httpx
from sqlalchemy.orm import Session
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.schemas.api_security import ApiDiscoverRequest, ApiDiscoverResponse, EndpointCheckResult
from app.security.target_allowlist import validate_target_url
from app.services.agent_service import agent_manager
from app.services.ai_service import ai_service
from app.services.scan_service import compute_security_score, deduplicate_findings
from app.services.settings_service import get_runtime_settings


RECOMMENDED_HEADERS = {
    "x-content-type-options": "Set `X-Content-Type-Options: nosniff` to prevent MIME-type sniffing.",
    "x-frame-options": "Set `X-Frame-Options: DENY` or `SAMEORIGIN` (or CSP `frame-ancestors`) to mitigate clickjacking.",
    "content-security-policy": "Define a `Content-Security-Policy` header restricting script and frame sources.",
    "referrer-policy": "Set `Referrer-Policy: strict-origin-when-cross-origin` to limit referrer leakage.",
}


class EndpointDiscoveryService:
    """Discovers API routes from OpenAPI specs and safe allowlisted endpoints, checking headers and auth/validation."""

    def discover_and_assess(self, db: Session, req: ApiDiscoverRequest) -> ApiDiscoverResponse:
        runtime = get_runtime_settings(db)
        validated_url = validate_target_url(
            req.target_url,
            runtime["allowed_hosts"],
            localhost_only=runtime["allow_localhost_only"],
            operator_authorized=req.authorized,
        )

        is_demo = "/demo-target" in validated_url
        project = Project(name=f"API: {urlparse(validated_url).netloc}", source_type="url", target_url=validated_url)
        db.add(project)
        db.flush()

        scan = Scan(
            project_id=project.id,
            scan_type="api",
            target=validated_url,
            status="running",
            progress=15,
            current_stage="Discovering API endpoints",
            is_demo=is_demo,
            started_at=datetime.now(timezone.utc),
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        agent_manager.set_state(
            "scanning",
            task=f"Inspecting API endpoints at {validated_url}",
            stage="API Discovery",
            progress=20,
            scan_id=scan.id,
        )
        agent_manager.add_log("info", f"Starting authorized API security check for {validated_url}", stage="API Discovery")

        base = validated_url.rstrip("/") + "/"
        discovered_targets: List[tuple[str, str]] = []  # (method, full_url)

        # 1. Try OpenAPI spec discovery
        spec_candidates = []
        if req.openapi_url:
            spec_candidates.append(
                validate_target_url(
                    req.openapi_url,
                    runtime["allowed_hosts"],
                    localhost_only=runtime["allow_localhost_only"],
                    operator_authorized=req.authorized,
                )
            )
        else:
            spec_candidates.extend([urljoin(base, "openapi.json"), urljoin(base, "swagger.json")])

        with httpx.Client(timeout=8.0, follow_redirects=False) as client:
            for spec_url in spec_candidates:
                try:
                    resp = client.get(spec_url)
                    if resp.status_code == 200 and "paths" in resp.text:
                        spec = resp.json()
                        for path_str, methods_obj in (spec.get("paths") or {}).items():
                            if isinstance(methods_obj, dict):
                                for m in methods_obj.keys():
                                    m_upper = m.upper()
                                    if m_upper in {"GET", "HEAD", "OPTIONS"}:
                                        discovered_targets.append((m_upper, urljoin(base, path_str.lstrip("/"))))
                        agent_manager.add_log("info", f"Parsed OpenAPI spec from {spec_url}", stage="API Discovery")
                        break
                except Exception:
                    continue

            # 2. Add explicit candidate paths & default safe discovery paths
            default_paths = ["", "health", "api/health", "api/items", "profile", "login"]
            for p in [*req.candidate_paths, *default_paths]:
                clean_p = p.strip().lstrip("/")
                full = urljoin(base, clean_p)
                if ("GET", full) not in discovered_targets:
                    discovered_targets.append(("GET", full))

            # Cap probes to 20 safe endpoints
            discovered_targets = discovered_targets[:20]
            endpoint_results: List[EndpointCheckResult] = []
            raw_findings: List[Dict[str, Any]] = []

            for method, full_url in discovered_targets:
                ep_path = urlparse(full_url).path or "/"
                t0 = time.perf_counter()
                try:
                    resp = client.request(method, full_url)
                except Exception as exc:
                    agent_manager.add_log("warning", f"Could not reach {full_url}: {exc}", stage="API Probe")
                    continue
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

                if resp.status_code == 404:
                    continue

                lower_headers = {k.lower(): v for k, v in resp.headers.items()}
                missing_headers = [h for h in RECOMMENDED_HEADERS if h not in lower_headers]
                present_headers = {h: lower_headers[h] for h in RECOMMENDED_HEADERS if h in lower_headers}
                ep_findings_count = 0

                if missing_headers:
                    ep_findings_count += 1
                    raw_findings.append(
                        {
                            "title": f"Missing Security Headers on {ep_path}",
                            "category": "Security Headers",
                            "severity": "Medium" if "content-security-policy" in missing_headers else "Low",
                            "confidence": "High",
                            "cwe_id": "CWE-693",
                            "tool": "api-lab",
                            "file_or_endpoint": f"{method} {ep_path}",
                            "line_number": None,
                            "description": f"Response from `{method} {ep_path}` omitted recommended defensive HTTP headers: {', '.join(missing_headers)}.",
                            "evidence": f"HTTP {resp.status_code} response headers present: {list(lower_headers.keys())[:10]}",
                            "reproduction": f"Send `GET {full_url}` in the authorized local environment and inspect response headers.",
                            "remediation": "Configure middleware to attach `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`, and `Referrer-Policy`.",
                            "fix_code_example": 'response.headers["X-Content-Type-Options"] = "nosniff"\nresponse.headers["X-Frame-Options"] = "DENY"',
                        }
                    )

                # Check wildcard CORS
                if lower_headers.get("access-control-allow-origin") == "*":
                    ep_findings_count += 1
                    raw_findings.append(
                        {
                            "title": f"Permissive Wildcard CORS Header on {ep_path}",
                            "category": "CORS Misconfiguration",
                            "severity": "Medium",
                            "confidence": "High",
                            "cwe_id": "CWE-942",
                            "tool": "api-lab",
                            "file_or_endpoint": f"{method} {ep_path}",
                            "line_number": None,
                            "description": "Endpoint returned `Access-Control-Allow-Origin: *`, allowing arbitrary websites to read responses.",
                            "evidence": f"Header `Access-Control-Allow-Origin: *` observed on `{full_url}`.",
                            "reproduction": f"Issue `GET {full_url}` and check `Access-Control-Allow-Origin`.",
                            "remediation": "Restrict CORS origins to explicitly trusted frontend URLs.",
                            "fix_code_example": 'CORSMiddleware(app, allow_origins=["http://127.0.0.1:5173"])',
                        }
                    )

                # Non-destructive input validation check on GET endpoints
                validation_notes: List[str] = []
                if req.run_safe_input_checks and method == "GET":
                    probe_url = f"{full_url}{'&' if '?' in full_url else '?'}q=bughunter_boundary_check_12345&limit=invalid_int"
                    try:
                        probe_resp = client.get(probe_url)
                        if probe_resp.status_code >= 500:
                            ep_findings_count += 1
                            validation_notes.append(f"Unhandled HTTP {probe_resp.status_code} on boundary query parameter.")
                            raw_findings.append(
                                {
                                    "title": f"Unhandled Server Error on Invalid Query Input ({ep_path})",
                                    "category": "Input Validation",
                                    "severity": "Medium",
                                    "confidence": "High",
                                    "cwe_id": "CWE-20",
                                    "tool": "api-lab",
                                    "file_or_endpoint": f"GET {ep_path}",
                                    "line_number": None,
                                    "description": "Supplying a non-numeric `limit` query value triggered an unhandled 5xx server error.",
                                    "evidence": f"`GET {probe_url}` returned HTTP {probe_resp.status_code}.",
                                    "reproduction": f"Request `{probe_url}` in the local test target.",
                                    "remediation": "Validate query parameters with strict Pydantic/FastAPI types and return HTTP 422.",
                                    "fix_code_example": "def list_items(limit: int = Query(default=20, ge=1, le=100)): ...",
                                }
                            )
                        else:
                            validation_notes.append(f"Boundary query handled cleanly (HTTP {probe_resp.status_code}).")
                    except Exception:
                        pass

                # Controlled auth check (compare unauthenticated vs provided test header, or flag profile/admin endpoints returning 200 unauthenticated)
                auth_required: Optional[bool] = None
                if any(tok in ep_path.lower() for tok in ("profile", "account", "admin", "user", "private")):
                    if resp.status_code == 200:
                        auth_required = False
                        ep_findings_count += 1
                        raw_findings.append(
                            {
                                "title": f"Missing Authentication Check on Sensitive Route ({ep_path})",
                                "category": "Broken Access Control",
                                "severity": "High",
                                "confidence": "High",
                                "cwe_id": "CWE-306",
                                "tool": "api-lab",
                                "file_or_endpoint": f"{method} {ep_path}",
                                "line_number": None,
                                "description": f"Unauthenticated request to `{ep_path}` returned HTTP 200 with payload instead of HTTP 401/403.",
                                "evidence": f"`{method} {full_url}` without credentials returned HTTP 200 ({len(resp.text)} bytes).",
                                "reproduction": f"Request `{full_url}` without an Authorization header in the local test target.",
                                "remediation": "Require verified session/token authentication dependencies on all user-scoped routes.",
                                "fix_code_example": "def get_profile(current_user: User = Depends(require_authenticated_user)): ...",
                            }
                        )
                    elif resp.status_code in {401, 403}:
                        auth_required = True
                        if req.test_account_header and req.test_account_token:
                            try:
                                authed_resp = client.request(
                                    method, full_url, headers={req.test_account_header: req.test_account_token}
                                )
                                validation_notes.append(f"Controlled test account returned HTTP {authed_resp.status_code}.")
                            except Exception:
                                pass

                endpoint_results.append(
                    EndpointCheckResult(
                        url=full_url,
                        path=ep_path,
                        method=method,
                        status_code=resp.status_code,
                        content_type=lower_headers.get("content-type"),
                        response_time_ms=elapsed_ms,
                        missing_security_headers=missing_headers,
                        present_security_headers=present_headers,
                        auth_required_observed=auth_required,
                        input_validation_notes=validation_notes,
                        findings_created=ep_findings_count,
                    )
                )

        deduped = deduplicate_findings(raw_findings)
        if deduped:
            agent_manager.set_state(
                "vulnerability_found",
                task=f"API Lab found {len(deduped)} issue(s) across {len(endpoint_results)} endpoints",
                stage="AI Remediation",
                progress=80,
                scan_id=scan.id,
            )
        else:
            agent_manager.set_state(
                "analysing",
                task="Correlating API security results",
                stage="AI Remediation",
                progress=80,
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
        scan.status = "completed"
        scan.progress = 100
        scan.current_stage = "Completed"
        scan.endpoints_discovered = len(endpoint_results)
        scan.security_score = score
        scan.ai_enriched = ai_used
        scan.ai_model = runtime["ai_model"] if ai_used else None
        scan.completed_at = datetime.now(timezone.utc)
        scan.summary = (
            f"Discovered {len(endpoint_results)} reachable endpoint(s) and recorded {len(enriched)} finding(s). {ai_msg}"
        )
        db.commit()

        agent_manager.add_log("success", scan.summary, stage="API Security")
        agent_manager.set_state(
            "completed",
            task=f"API inspection complete — {len(enriched)} finding(s)",
            stage="Completed",
            progress=100,
            scan_id=scan.id,
        )

        return ApiDiscoverResponse(
            scan_id=scan.id,
            target_url=validated_url,
            endpoints_discovered=len(endpoint_results),
            endpoints=endpoint_results,
            findings_count=len(enriched),
            summary=scan.summary,
        )


endpoint_discovery_service = EndpointDiscoveryService()
