from typing import Any, Dict, List, Tuple
import httpx
from app.config import settings
from app.services.settings_service import check_ollama_status


class AIService:
    """
    Modular local Ollama integration for security finding explanation and remediation.
    Falls back cleanly to deterministic analysis when Ollama is unavailable.
    """

    def enrich_findings(
        self,
        findings: List[Dict[str, Any]],
        *,
        ollama_base_url: str,
        ollama_model: str,
        ollama_enabled: bool,
    ) -> Tuple[List[Dict[str, Any]], bool, str]:
        """
        Enrich normalized findings with Ollama explanations when reachable.
        Returns (enriched_findings, ai_used, status_message).
        """
        if not findings:
            return findings, False, "No findings to enrich."

        if not ollama_enabled:
            for f in findings:
                f["ai_explanation"] = self._deterministic_explanation(f, reason="AI enrichment disabled in settings.")
            return findings, False, "AI enrichment disabled; deterministic analysis used."

        available, models = check_ollama_status(ollama_base_url)
        if not available:
            for f in findings:
                f["ai_explanation"] = self._deterministic_explanation(
                    f, reason=f"Ollama unavailable at {ollama_base_url}."
                )
            return findings, False, f"Ollama unavailable at {ollama_base_url}; deterministic fallback active."

        chosen_model = ollama_model
        if models and ollama_model not in models:
            # Prefer matching prefix (e.g. llama3.2:latest) before falling back to first pulled model
            matched = [m for m in models if m.startswith(ollama_model)]
            chosen_model = matched[0] if matched else models[0]

        enriched_any = False
        for finding in findings[:12]:  # Cap LLM calls per scan for responsiveness
            explanation = self._query_ollama(
                finding,
                base_url=ollama_base_url,
                model=chosen_model,
            )
            if explanation:
                finding["ai_explanation"] = explanation
                enriched_any = True
            else:
                finding["ai_explanation"] = self._deterministic_explanation(
                    finding, reason=f"Ollama model '{chosen_model}' did not return a response."
                )

        for finding in findings[12:]:
            finding["ai_explanation"] = self._deterministic_explanation(
                finding, reason="Summarized via deterministic rule engine (batch cap reached)."
            )

        if enriched_any:
            return findings, True, f"Enriched using Ollama model '{chosen_model}'."
        return findings, False, "Ollama reachable but generation failed; deterministic fallback active."

    def _query_ollama(self, finding: Dict[str, Any], *, base_url: str, model: str) -> str | None:
        prompt = (
            "You are BugHunter, a defensive application security engineer. "
            "Given ONLY the verified finding evidence below, write a concise 3-4 sentence explanation covering: "
            "(1) why this pattern poses a defensive security risk, and (2) the exact safe remediation.\n"
            f"Title: {finding.get('title')}\n"
            f"Severity: {finding.get('severity')} | CWE: {finding.get('cwe_id') or 'N/A'}\n"
            f"Location: {finding.get('file_or_endpoint')} (line {finding.get('line_number') or 'N/A'})\n"
            f"Evidence: {str(finding.get('evidence', ''))[:400]}\n"
            "Do not invent facts beyond the evidence provided."
        )
        try:
            with httpx.Client(timeout=float(settings.ollama_timeout_seconds)) as client:
                resp = client.post(
                    f"{base_url.rstrip('/')}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False},
                )
                if resp.status_code == 200:
                    text = str(resp.json().get("response", "")).strip()
                    if text:
                        return text
        except Exception:
            return None
        return None

    def _deterministic_explanation(self, finding: Dict[str, Any], *, reason: str) -> str:
        return (
            f"[Deterministic Security Guidance — {reason}] "
            f"{finding.get('description', '')} "
            f"Recommended action: {finding.get('remediation', '')}"
        ).strip()


ai_service = AIService()
