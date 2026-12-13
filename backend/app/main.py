"""FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.data_loader import load_catalogs
from app.gov_scraper import sync_rates
from app.routers.plan import router

LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.catalogs = load_catalogs()
    scheduler = None
    app.state.gov_rates_scheduler = None
    if os.getenv("ENABLE_WEEKLY_CRON", "false").strip().casefold() == "true":
        try:
            from apscheduler.schedulers.asyncio import AsyncIOScheduler

            async def sync_and_reload() -> None:
                try:
                    result = await asyncio.to_thread(sync_rates)
                    if result["updated_sources"]:
                        app.state.catalogs = load_catalogs()
                except Exception:
                    LOGGER.exception("Weekly government rate sync failed")

            from zoneinfo import ZoneInfo

            scheduler = AsyncIOScheduler(timezone=ZoneInfo("Asia/Karachi"))
            scheduler.add_job(
                sync_and_reload,
                trigger="cron",
                day_of_week="sat",
                hour=23,
                minute=0,
                id="weekly-government-rate-sync",
                replace_existing=True,
            )
            scheduler.start()
            app.state.gov_rates_scheduler = scheduler
        except ImportError:
            LOGGER.warning("ENABLE_WEEKLY_CRON is true but APScheduler is not installed")
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)
            app.state.gov_rates_scheduler = None


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RationSmart API",
        description="Bilingual meal planning and deterministic Islamabad grocery comparison.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    origins = list(dict.fromkeys(("http://localhost:5173", *settings.allowed_origins)))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
