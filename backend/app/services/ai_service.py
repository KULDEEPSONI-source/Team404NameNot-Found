from typing import Any, Dict, List, Tuple

import httpx

from app.config import settings
from app.services.settings_service import check_ollama_status, check_openai_compatible_status


class AIService:
    """Enrich verified findings with a configured model, or deterministic guidance."""

    def enrich_findings(
        self,
        findings: List[Dict[str, Any]],
        *,
        ollama_base_url: str,
        ollama_model: str,
        ollama_enabled: bool,
        ai_provider: str = "ollama",
        ai_base_url: str | None = None,
        ai_model: str | None = None,
    ) -> Tuple[List[Dict[str, Any]], bool, str]:
        if not findings:
            return findings, False, "No findings to enrich."

        if not ollama_enabled:
            for finding in findings:
                finding["ai_explanation"] = self._deterministic_explanation(
                    finding, reason="AI enrichment disabled in settings."
                )
            return findings, False, "AI enrichment disabled; deterministic analysis used."

        provider = ai_provider.strip().lower()
        base_url = (ai_base_url or ollama_base_url).rstrip("/")
        model = (ai_model or ollama_model).strip()
        if provider == "ollama":
            available, models = check_ollama_status(base_url)
            provider_name = "Ollama"
        elif provider == "openai-compatible":
            if not model:
                return self._fallback_all(
                    findings, "AI_MODEL is not configured on the backend; deterministic fallback active."
                )
            available, models, status_message = check_openai_compatible_status(
                base_url, settings.ai_api_key
            )
            provider_name = "hosted AI provider"
            if not available:
                return self._fallback_all(findings, status_message)
        else:
            return self._fallback_all(
                findings,
                f"Unsupported AI provider '{provider}'; deterministic fallback active.",
            )

        if not available:
            reason = (
                f"Ollama unavailable at {base_url}; deterministic fallback active."
                if provider == "ollama"
                else f"{provider_name} is unreachable at {base_url}; deterministic fallback active."
            )
            return self._fallback_all(findings, reason)

        chosen_model = model
        if provider == "ollama" and models and model not in models:
            matched = [available_model for available_model in models if available_model.startswith(model)]
            chosen_model = matched[0] if matched else models[0]

        ai_count = 0
        last_error = ""
        for finding in findings[:12]:
            if provider == "ollama":
                explanation = self._query_ollama(finding, base_url=base_url, model=chosen_model)
                error = f"{provider_name} model '{chosen_model}' did not return a response."
            else:
                explanation, error = self._query_openai_compatible(
                    finding,
                    base_url=base_url,
                    model=chosen_model,
                    api_key=settings.ai_api_key,
                )
            if explanation:
                finding["ai_explanation"] = explanation
                ai_count += 1
            else:
                last_error = error
                finding["ai_explanation"] = self._deterministic_explanation(finding, reason=error)

        fallback_count = len(findings) - ai_count
        for finding in findings[12:]:
            finding["ai_explanation"] = self._deterministic_explanation(
                finding, reason="Deterministic fallback used because the per-scan AI limit was reached."
            )

        if ai_count and fallback_count:
            return (
                findings,
                True,
                f"AI generated guidance for {ai_count} of {len(findings)} finding(s) using "
                f"{provider_name} model '{chosen_model}'; deterministic fallback used for {fallback_count}.",
            )
        if ai_count:
            return (
                findings,
                True,
                f"AI generated guidance for all {ai_count} finding(s) using {provider_name} model '{chosen_model}'.",
            )
        return (
            findings,
            False,
            f"{provider_name} was reachable but generation failed and produced no guidance"
            f"{f' ({last_error})' if last_error else ''}; deterministic fallback used for all {len(findings)} finding(s).",
        )

    def _fallback_all(
        self, findings: List[Dict[str, Any]], status_message: str
    ) -> Tuple[List[Dict[str, Any]], bool, str]:
        for finding in findings:
            finding["ai_explanation"] = self._deterministic_explanation(finding, reason=status_message)
        return findings, False, status_message

    def _query_ollama(self, finding: Dict[str, Any], *, base_url: str, model: str) -> str | None:
        prompt = self._build_prompt(finding)
        try:
            with httpx.Client(timeout=httpx.Timeout(float(settings.ollama_timeout_seconds))) as client:
                response = client.post(
                    f"{base_url}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False},
                )
            if response.status_code == 200:
                text = str(response.json().get("response", "")).strip()
                return text or None
        except (httpx.RequestError, ValueError, TypeError, KeyError, AttributeError):
            return None
        return None

    def _query_openai_compatible(
        self, finding: Dict[str, Any], *, base_url: str, model: str, api_key: str
    ) -> Tuple[str | None, str]:
        try:
            with httpx.Client(timeout=httpx.Timeout(float(settings.ai_timeout_seconds))) as client:
                response = client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": self._build_prompt(finding)}],
                        "temperature": 0.2,
                        "max_tokens": 220,
                    },
                )
            if response.status_code in {401, 403}:
                return None, f"Hosted AI provider rejected the backend API key (HTTP {response.status_code})."
            if response.status_code == 429:
                return None, "Hosted AI provider rate limit reached (HTTP 429)."
            if response.status_code >= 400:
                return None, f"Hosted AI provider request failed (HTTP {response.status_code})."
            content = response.json()["choices"][0]["message"]["content"]
            if isinstance(content, str) and content.strip():
                return content.strip(), ""
            return None, "Hosted AI provider returned an empty response."
        except httpx.TimeoutException:
            return None, "Hosted AI provider request timed out."
        except httpx.RequestError:
            return None, "Hosted AI provider is unreachable from the backend."
        except (ValueError, KeyError, IndexError, TypeError):
            return None, "Hosted AI provider returned an invalid response."

    @staticmethod
    def _build_prompt(finding: Dict[str, Any]) -> str:
        return (
            "You are BugHunter, a defensive application security engineer. "
            "Given ONLY the verified finding evidence below, write a concise 3-4 sentence explanation covering: "
            "(1) why this pattern poses a defensive security risk, and (2) the exact safe remediation.\n"
            f"Title: {finding.get('title')}\n"
            f"Severity: {finding.get('severity')} | CWE: {finding.get('cwe_id') or 'N/A'}\n"
            f"Location: {finding.get('file_or_endpoint')} (line {finding.get('line_number') or 'N/A'})\n"
            f"Evidence: {str(finding.get('evidence', ''))[:400]}\n"
            "Do not invent facts beyond the evidence provided."
        )

    def _deterministic_explanation(self, finding: Dict[str, Any], *, reason: str) -> str:
        return (
            f"[Deterministic Security Guidance — {reason}] "
            f"{finding.get('description', '')} "
            f"Recommended action: {finding.get('remediation', '')}"
        ).strip()


ai_service = AIService()
