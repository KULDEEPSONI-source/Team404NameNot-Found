import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routes import (
    agent,
    api_security,
    dashboard,
    demo_target,
    findings,
    reports,
    scanner,
    settings as settings_routes,
    workflows,
)
from app.services.event_bus import event_bus

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    event_bus.bind_loop(asyncio.get_running_loop())
    yield


app = FastAPI(
    title="BugHunter API",
    description="Autonomous AI Defensive Application Security Testing Platform",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(scanner.router)
app.include_router(agent.router)
app.include_router(findings.router)
app.include_router(api_security.router)
app.include_router(workflows.router)
app.include_router(reports.router)
app.include_router(settings_routes.router)
app.include_router(demo_target.router)
