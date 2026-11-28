import ipaddress
from typing import Iterable, Optional
from urllib.parse import urlparse


LOCALHOST_HOSTS = {"localhost", "127.0.0.1", "::1"}
BLOCKED_METADATA_HOSTS = {"169.254.169.254", "metadata.google.internal", "100.100.100.200"}


class TargetValidationError(ValueError):
    """Raised when a scan target URL violates allowlist or authorization policy."""


def normalize_hostname(host: str) -> str:
    return host.strip().lower().strip("[]")


def is_ip_blocked(host: str) -> bool:
    clean = normalize_hostname(host)
    if clean in BLOCKED_METADATA_HOSTS:
        return True
    try:
        ip = ipaddress.ip_address(clean)
        if ip.is_link_local or ip.is_multicast:
            return True
    except ValueError:
        pass
    return False


def validate_target_url(
    url: str,
    allowed_hosts: Iterable[str],
    *,
    localhost_only: bool = True,
    operator_authorized: bool = False,
) -> str:
    """Validate that a target URL is HTTP(S), explicitly authorized, and on the allowlist."""
    if not operator_authorized:
        raise TargetValidationError(
            "Explicit operator authorization confirmation is required before testing any target."
        )

    if not url or not isinstance(url, str):
        raise TargetValidationError("Target URL must be a non-empty string.")

    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise TargetValidationError("Only http:// and https:// URLs are permitted.")

    if not parsed.hostname:
        raise TargetValidationError("Target URL must include a valid hostname.")

    if parsed.username or parsed.password:
        raise TargetValidationError("Embedded credentials in URLs are not permitted.")

    host = normalize_hostname(parsed.hostname)
    if is_ip_blocked(host):
        raise TargetValidationError(f"Host '{host}' is blocked by security policy.")

    normalized_allowlist = {normalize_hostname(h) for h in allowed_hosts if h and h.strip()}

    if localhost_only and host not in LOCALHOST_HOSTS:
        raise TargetValidationError(
            f"Target host '{host}' is blocked because localhost-only mode is enabled. "
            "Configure local targets or explicitly update settings with authorization."
        )

    if host not in normalized_allowlist and host not in LOCALHOST_HOSTS:
        raise TargetValidationError(
            f"Target host '{host}' is not in the configured allowlist ({', '.join(sorted(normalized_allowlist))})."
        )

    return parsed.geturl()


def validate_origin_or_host_entry(entry: str) -> Optional[str]:
    clean = entry.strip().lower()
    if not clean:
        return None
    if "://" in clean:
        parsed = urlparse(clean)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise TargetValidationError(f"Invalid allowlist entry: {entry}")
        clean = normalize_hostname(parsed.hostname)
    else:
        clean = normalize_hostname(clean.split(":")[0])
    if is_ip_blocked(clean):
        raise TargetValidationError(f"Host '{clean}' cannot be allowlisted.")
    return clean
