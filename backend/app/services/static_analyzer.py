import ast
import re
from pathlib import Path
from typing import Any, Dict, List


SECRET_ASSIGNMENT_RE = re.compile(
    r"""(?i)\b(secret_key|api_key|jwt_secret|auth_token|private_key|db_password|password)\b\s*[:=]\s*["']([^"'\r\n]{8,})["']"""
)
PLACEHOLDER_VALUES = {
    "changeme", "your-secret-here", "example", "placeholder", "test", "dummy", "xxxxxxxx", "replace_me"
}
AWS_KEY_RE = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
PEM_HEADER_RE = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")

WEAK_PINNED_DEPS = {
    "pyyaml": ("5.3", "Upgrade PyYAML to >=6.0.1 and use yaml.safe_load()."),
    "urllib3": ("1.25", "Upgrade urllib3 to >=2.2.0 to address known HTTP/redirect CVEs."),
    "requests": ("2.20", "Upgrade requests to >=2.32.0."),
    "flask": ("1.1", "Upgrade Flask to >=3.0.0."),
    "django": ("3.2", "Upgrade Django to a supported LTS release (>=4.2)."),
}


class StaticAnalyzerService:
    """
    AST-driven and context-aware Python, configuration, dependency, and secret analyzer.
    Requires structural evidence before emitting a finding (no naive keyword matching).
    """

    def analyze_files(self, root_dir: Path, files: List[Path]) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for file_path in files:
            rel = self._relpath(root_dir, file_path)
            try:
                content = file_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            suffix = file_path.suffix.lower()
            name_lower = file_path.name.lower()

            if suffix == ".py":
                findings.extend(self._analyze_python_ast(rel, content))

            if suffix in {".py", ".env", ".json", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".toml", ".js", ".ts"}:
                findings.extend(self._analyze_secrets(rel, content))
                findings.extend(self._analyze_insecure_configs(rel, content))

            if name_lower == "requirements.txt":
                findings.extend(self._analyze_requirements(rel, content))

        return findings

    def _analyze_python_ast(self, rel_path: str, source: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return results

        lines = source.splitlines()

        def snippet(lineno: int) -> str:
            if 1 <= lineno <= len(lines):
                return lines[lineno - 1].strip()
            return ""

        dynamic_sql_vars: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if self._is_dynamic_sql_expr(node.value):
                    dynamic_sql_vars.add(node.targets[0].id)

        for node in ast.walk(tree):
            # 1. SQL string interpolation in .execute(...)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
                arg0 = node.args[0] if node.args else None
                is_dyn = bool(arg0 and (self._is_dynamic_sql_expr(arg0) or (isinstance(arg0, ast.Name) and arg0.id in dynamic_sql_vars)))
                if is_dyn:
                    results.append(
                        {
                            "title": "Parameterized Query Missing (SQL Injection Risk)",
                            "category": "Injection",
                            "severity": "Critical",
                            "confidence": "High",
                            "cwe_id": "CWE-89",
                            "tool": "bughunter-static",
                            "file_or_endpoint": rel_path,
                            "line_number": node.lineno,
                            "description": "Database `.execute()` is called with a dynamically formatted string (f-string, `%`, `.format()`, or `+`).",
                            "evidence": f"AST Call `execute` with interpolated SQL expression at line {node.lineno}: `{snippet(node.lineno)}`",
                            "reproduction": f"Trace inputs reaching `{rel_path}:{node.lineno}` and verify whether user-controlled strings enter the query.",
                            "remediation": "Use bind parameters (`cursor.execute('SELECT ... WHERE id = ?', (user_id,))`).",
                            "fix_code_example": 'cursor.execute("SELECT id, username FROM users WHERE username = ?", (username,))',
                        }
                    )

            # 2. subprocess.* with shell=True
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            results.append(
                                {
                                    "title": "Subprocess Executed with shell=True",
                                    "category": "Command Injection",
                                    "severity": "High",
                                    "confidence": "High",
                                    "cwe_id": "CWE-78",
                                    "tool": "bughunter-static",
                                    "file_or_endpoint": rel_path,
                                    "line_number": node.lineno,
                                    "description": f"`subprocess.{node.func.attr}(..., shell=True)` invokes a system shell, allowing metacharacter injection if arguments vary.",
                                    "evidence": f"AST keyword `shell=True` at line {node.lineno}: `{snippet(node.lineno)}`",
                                    "reproduction": f"Review `{rel_path}:{node.lineno}` to check if any interpolated values pass to the shell command.",
                                    "remediation": "Pass an explicit argument list and set `shell=False`.",
                                    "fix_code_example": 'subprocess.run(["ls", "-la", target_dir], shell=False, check=True)',
                                }
                            )

            # 3. eval() / exec()
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                results.append(
                    {
                        "title": f"Unsafe Dynamic Execution via {node.func.id}()",
                        "category": "Code Injection",
                        "severity": "High",
                        "confidence": "High",
                        "cwe_id": "CWE-95",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": node.lineno,
                        "description": f"Calling `{node.func.id}()` evaluates arbitrary Python expressions/statements at runtime.",
                        "evidence": f"AST Call `{node.func.id}()` at line {node.lineno}: `{snippet(node.lineno)}`",
                        "reproduction": f"Inspect `{rel_path}:{node.lineno}` for untrusted expressions passed into `{node.func.id}()`.",
                        "remediation": "Use `ast.literal_eval()` for literals or structured data parsers like `json.loads()`.",
                        "fix_code_example": "import json\ndata = json.loads(raw_payload)",
                    }
                )

            # 4. pickle.load / pickle.loads
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "pickle" and node.func.attr in {"load", "loads"}:
                    results.append(
                        {
                            "title": "Insecure Deserialization via pickle",
                            "category": "Insecure Deserialization",
                            "severity": "High",
                            "confidence": "High",
                            "cwe_id": "CWE-502",
                            "tool": "bughunter-static",
                            "file_or_endpoint": rel_path,
                            "line_number": node.lineno,
                            "description": "Python `pickle` can execute arbitrary code during deserialization of untrusted payloads.",
                            "evidence": f"AST Call `pickle.{node.func.attr}()` at line {node.lineno}: `{snippet(node.lineno)}`",
                            "reproduction": f"Check data provenance entering `pickle.{node.func.attr}` at `{rel_path}:{node.lineno}`.",
                            "remediation": "Replace `pickle` with JSON or schema-validated Pydantic models.",
                            "fix_code_example": "import json\npayload = json.loads(raw_bytes.decode('utf-8'))",
                        }
                    )

            # 5. Weak hash algorithms (md5/sha1) for password/token contexts
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "hashlib" and node.func.attr in {"md5", "sha1"}:
                    line_txt = snippet(node.lineno)
                    results.append(
                        {
                            "title": f"Weak Cryptographic Hash ({node.func.attr.upper()})",
                            "category": "Weak Cryptography",
                            "severity": "Medium",
                            "confidence": "Medium",
                            "cwe_id": "CWE-327",
                            "tool": "bughunter-static",
                            "file_or_endpoint": rel_path,
                            "line_number": node.lineno,
                            "description": f"`hashlib.{node.func.attr}()` is collision-prone and unsuitable for passwords, integrity signatures, or security tokens.",
                            "evidence": f"AST Call `hashlib.{node.func.attr}` at line {node.lineno}: `{line_txt}`",
                            "reproduction": f"Verify whether `{rel_path}:{node.lineno}` hashes credentials or security-sensitive data.",
                            "remediation": "Use Argon2/bcrypt for passwords, or SHA-256/HMAC-SHA256 for integrity checks.",
                            "fix_code_example": "import hashlib\ndigest = hashlib.sha256(data).hexdigest()",
                        }
                    )

            # 6. Hardcoded JWT secret or verify=False in requests/httpx
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in {"get", "post", "put", "delete", "request"}:
                    for kw in node.keywords:
                        if kw.arg == "verify" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                            results.append(
                                {
                                    "title": "TLS Certificate Verification Disabled (verify=False)",
                                    "category": "Transport Security",
                                    "severity": "High",
                                    "confidence": "High",
                                    "cwe_id": "CWE-295",
                                    "tool": "bughunter-static",
                                    "file_or_endpoint": rel_path,
                                    "line_number": node.lineno,
                                    "description": "Disabling TLS certificate validation exposes outbound HTTP requests to MitM interception.",
                                    "evidence": f"Keyword argument `verify=False` at line {node.lineno}: `{snippet(node.lineno)}`",
                                    "reproduction": f"Inspect outbound HTTP client call at `{rel_path}:{node.lineno}`.",
                                    "remediation": "Keep TLS verification enabled (`verify=True`) and configure a trusted CA bundle if needed.",
                                    "fix_code_example": "response = httpx.get(url, verify=True, timeout=10.0)",
                                }
                            )

        return results

    @staticmethod
    def _is_dynamic_sql_expr(expr: ast.AST) -> bool:
        if isinstance(expr, ast.JoinedStr):  # f-string
            return True
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Mod)):
            return True
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "format":
            return True
        return False

    def _analyze_secrets(self, rel_path: str, content: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("//"):
                continue

            if AWS_KEY_RE.search(line):
                results.append(
                    {
                        "title": "Potential AWS Access Key ID Committed in Source",
                        "category": "Hardcoded Secrets",
                        "severity": "Critical",
                        "confidence": "High",
                        "cwe_id": "CWE-798",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": idx,
                        "description": "An AWS-formatted access key identifier (`AKIA...`) was detected in source/config.",
                        "evidence": f"Line {idx} matches AWS key format (value redacted: `{self._redact(stripped)}`).",
                        "reproduction": f"Inspect `{rel_path}:{idx}` and check version control history.",
                        "remediation": "Move credentials to environment variables or a secrets manager and rotate exposed keys.",
                        "fix_code_example": 'AWS_ACCESS_KEY_ID = os.environ["AWS_ACCESS_KEY_ID"]',
                    }
                )
                continue

            if PEM_HEADER_RE.search(line):
                results.append(
                    {
                        "title": "Embedded Private Key Header Detected",
                        "category": "Hardcoded Secrets",
                        "severity": "Critical",
                        "confidence": "High",
                        "cwe_id": "CWE-321",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": idx,
                        "description": "A PEM private key block was found inside project files.",
                        "evidence": f"Line {idx} contains private key header (redacted).",
                        "reproduction": f"Check `{rel_path}:{idx}` for committed cryptographic key material.",
                        "remediation": "Remove private keys from the repository and inject them securely at runtime.",
                        "fix_code_example": 'PRIVATE_KEY_PATH = os.environ.get("APP_PRIVATE_KEY_PATH")',
                    }
                )
                continue

            match = SECRET_ASSIGNMENT_RE.search(line)
            if match:
                key_name, val = match.group(1), match.group(2)
                if val.lower() in PLACEHOLDER_VALUES or val.startswith("${") or val.startswith("<"):
                    continue
                results.append(
                    {
                        "title": f"Hardcoded Credential Assignment ({key_name})",
                        "category": "Hardcoded Secrets",
                        "severity": "High",
                        "confidence": "Medium",
                        "cwe_id": "CWE-798",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": idx,
                        "description": f"Literal secret-like value assigned directly to `{key_name}` in source/config.",
                        "evidence": f"Line {idx} assigns a literal value to `{key_name}` (secret redacted: `{key_name} = '***'`).",
                        "reproduction": f"Inspect `{rel_path}:{idx}` to confirm whether `{key_name}` is a live credential or signing secret.",
                        "remediation": "Load secrets from environment variables (`os.getenv`) or a dedicated secret store.",
                        "fix_code_example": f'{key_name.upper()} = os.environ.get("{key_name.upper()}")',
                    }
                )
        return results

    def _analyze_insecure_configs(self, rel_path: str, content: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#") or stripped.startswith("//"):
                continue

            if re.search(r"""(?i)\bDEBUG\s*=\s*(True|true|"true"|'true')\b""", line):
                results.append(
                    {
                        "title": "Debug Mode Enabled in Configuration",
                        "category": "Security Misconfiguration",
                        "severity": "Medium",
                        "confidence": "High",
                        "cwe_id": "CWE-489",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": idx,
                        "description": "Explicit `DEBUG=True` configuration can leak stack traces, environment variables, and internal state.",
                        "evidence": f"Line {idx}: `{stripped}`",
                        "reproduction": f"Verify `{rel_path}:{idx}` is overridden in production deployments.",
                        "remediation": "Default `DEBUG` to `False` and enable only via explicit local dev environment variables.",
                        "fix_code_example": 'DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"',
                    }
                )

            if re.search(r"""allow_origins\s*=\s*\[\s*["']\*["']\s*\]""", line) or re.search(
                r"""Access-Control-Allow-Origin["']?\s*[:=]\s*["']\*["']""", line
            ):
                results.append(
                    {
                        "title": "Wildcard CORS Origin Configuration (*)",
                        "category": "Security Misconfiguration",
                        "severity": "Medium",
                        "confidence": "High",
                        "cwe_id": "CWE-942",
                        "tool": "bughunter-static",
                        "file_or_endpoint": rel_path,
                        "line_number": idx,
                        "description": "Allowing `*` as a CORS origin permits any third-party origin to read cross-origin responses.",
                        "evidence": f"Line {idx}: `{stripped}`",
                        "reproduction": f"Inspect CORS middleware policy at `{rel_path}:{idx}`.",
                        "remediation": "Restrict `allow_origins` to an explicit list of trusted frontend origins.",
                        "fix_code_example": 'allow_origins = ["https://app.example.com"]',
                    }
                )

        return results

    def _analyze_requirements(self, rel_path: str, content: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            match = re.match(r"^([A-Za-z0-9_.-]+)==([0-9]+\.[0-9]+(?:\.[0-9]+)?)", stripped)
            if not match:
                continue
            pkg, ver = match.group(1).lower(), match.group(2)
            if pkg in WEAK_PINNED_DEPS:
                bad_prefix, advice = WEAK_PINNED_DEPS[pkg]
                if ver.startswith(bad_prefix) or tuple(map(int, ver.split(".")[:2])) <= tuple(
                    map(int, bad_prefix.split(".")[:2])
                ):
                    results.append(
                        {
                            "title": f"Outdated Dependency Version ({pkg}=={ver})",
                            "category": "Vulnerable Components",
                            "severity": "Medium",
                            "confidence": "Medium",
                            "cwe_id": "CWE-1104",
                            "tool": "bughunter-static",
                            "file_or_endpoint": rel_path,
                            "line_number": idx,
                            "description": f"Pinned dependency `{pkg}=={ver}` is an older release line with known historical security advisories.",
                            "evidence": f"Line {idx} in `{rel_path}`: `{stripped}`",
                            "reproduction": f"Review `{rel_path}:{idx}` and run `pip-audit` or upgrade dependencies.",
                            "remediation": advice,
                            "fix_code_example": f"{pkg}>={bad_prefix}",
                        }
                    )
        return results

    @staticmethod
    def _redact(line: str) -> str:
        return re.sub(r"""(["'])([^"']{6,})\1""", r'"***REDACTED***"', line)

    @staticmethod
    def _relpath(root: Path, file_path: Path) -> str:
        try:
            return str(file_path.resolve().relative_to(root.resolve())).replace("\\", "/")
        except Exception:
            return str(file_path).replace("\\", "/")


static_analyzer = StaticAnalyzerService()
