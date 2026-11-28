from fastapi import APIRouter, Form, Query, Response
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter(prefix="/demo-target", tags=["demo-target"])

DEMO_ITEMS = [
    {"id": 1, "name": "Demo Sandbox Asset A", "tier": "public"},
    {"id": 2, "name": "Demo Telemetry Record B", "tier": "internal"},
]


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def demo_home(response: Response):
    # Intentionally omits strict security headers for BugHunter API Lab demonstration
    response.headers["Access-Control-Allow-Origin"] = "*"
    return """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>BugHunter Demo Target App</title></head>
<body style="font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:32px;">
  <h1>Demo Vulnerable Target (Isolated Local Sandbox)</h1>
  <p>This intentionally flawed local target lets BugHunter safely demonstrate API discovery and workflow mapping.</p>
  <nav style="display:flex;gap:16px;margin:16px 0;">
    <a href="/demo-target/login" style="color:#38bdf8;">Simulated Login Flow</a>
    <a href="/demo-target/profile" style="color:#38bdf8;">Unauthenticated Profile Example</a>
    <a href="/demo-target/api/items" style="color:#38bdf8;">Sample API Endpoint</a>
  </nav>
  <form method="GET" action="/demo-target/search" style="margin-top:20px;">
    <label>Search Demo Catalog: <input type="text" name="q" placeholder="asset name" /></label>
    <button type="submit">Search</button>
  </form>
</body>
</html>"""


@router.get("/login", response_class=HTMLResponse)
def demo_login_page():
    return """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Demo Login Flow</title></head>
<body style="font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:32px;">
  <h2>Simulated Login (Demo Only — No Real Accounts)</h2>
  <!-- Intentionally missing CSRF token for BugHunter Workflow Explorer demonstration -->
  <form method="POST" action="/demo-target/login">
    <label>Username: <input type="text" name="username" required /></label><br/><br/>
    <label>Password: <input type="password" name="password" required /></label><br/><br/>
    <button type="submit">Sign In</button>
  </form>
  <p><a href="/demo-target/" style="color:#38bdf8;">Back to Demo Home</a></p>
</body>
</html>"""


@router.post("/login", response_class=HTMLResponse)
def demo_login_submit(username: str = Form(default="demo_guest")):
    return f"<html><body><h3>Simulated Demo Session for {username}</h3><a href='/demo-target/profile'>Continue to Profile</a></body></html>"


@router.get("/profile", response_class=HTMLResponse)
def demo_profile():
    # Deliberately insecure authorization example (returns demo data without checking session)
    return """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Demo Profile (Missing Auth Check)</title></head>
<body style="font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:32px;">
  <h2>Demo User Profile</h2>
  <p>Demo Account: <code>demo_operator_01</code> | Role: <code>sandbox_tester</code></p>
  <p><em>Intentionally exposed without authentication for BugHunter defensive testing.</em></p>
  <a href="/demo-target/" style="color:#38bdf8;">Back to Demo Home</a>
</body>
</html>"""


@router.get("/search", response_class=HTMLResponse)
def demo_search(q: str = Query(default="")):
    safe_q = q.replace("<", "&lt;").replace(">", "&gt;")
    return f"<html><body><h2>Demo Search</h2><p>Query: {safe_q}</p><a href='/demo-target/'>Back</a></body></html>"


@router.get("/api/health")
def demo_api_health():
    return {"status": "ok", "target": "isolated-demo-target"}


@router.get("/api/items")
def demo_api_items(limit: str = Query(default="10")):
    response_headers = {"Access-Control-Allow-Origin": "*"}
    try:
        limit_num = int(limit)
    except ValueError:
        # Deliberately exposes 500 error on invalid input type to test BugHunter's validation detector
        return JSONResponse(
            status_code=500,
            content={"detail": "ValueError: invalid integer literal for limit parameter (demo error)"},
            headers=response_headers,
        )
    return JSONResponse(content={"items": DEMO_ITEMS[:limit_num]}, headers=response_headers)
