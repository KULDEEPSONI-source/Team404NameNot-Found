"""
INTENTIONALLY VULNERABLE SAMPLE APPLICATION (DEMO TARGET ONLY)
Isolated static example used by BugHunter's One-Click Demo Scan.
Do not deploy or use in production.
"""
import hashlib
import pickle
import sqlite3
import subprocess


def authenticate_demo_user(username: str, password: str) -> dict | None:
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    # Intentionally insecure SQL string interpolation (CWE-89)
    query = f"SELECT id, username FROM users WHERE username = '{username}'"
    cursor.execute(query)
    # Intentionally weak password hash (CWE-327)
    digest = hashlib.md5(password.encode("utf-8")).hexdigest()
    return {"user": cursor.fetchone(), "digest": digest}


def run_diagnostic_ping(host: str) -> str:
    # Intentionally insecure shell=True usage (CWE-78)
    output = subprocess.check_output(f"echo Checking {host}", shell=True, text=True)
    return output


def restore_demo_session(raw_blob: bytes) -> object:
    # Intentionally insecure pickle deserialization (CWE-502)
    return pickle.loads(raw_blob)


def evaluate_demo_rule(rule_expr: str) -> object:
    # Intentionally insecure dynamic eval (CWE-95)
    return eval(rule_expr)
