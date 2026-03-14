"""Main entry point — FastAPI server for LinkedIn Carousel Automation."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel

from config.settings import get_settings, setup_logging
from campaign_manager.campaign_service import get_campaign_service

logger = logging.getLogger(__name__)


class SeedRequest(BaseModel):
    niche: str | None = None
    days: int | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    """Manage application lifecycle."""
    setup_logging()
    
    # Start scheduler
    from scheduler.daily_scheduler import start_scheduler
    start_scheduler()

    yield

    # Cleanup
    from scheduler.daily_scheduler import stop_scheduler
    stop_scheduler()


app = FastAPI(
    title="LinkedIn Carousel AI - Bulk Planner",
    description="Refactored Excel-Based Workflow: Seed -> Approve -> Publish",
    lifespan=lifespan,
)

# Approval routes
from email_approval.approval_listener import router as approval_router
app.include_router(approval_router)


@app.post("/api/campaign/seed")
def seed_campaign(req: SeedRequest = Body(...)) -> dict:
    """Bulk generate ideas for N days and save to Excel."""
    try:
        service = get_campaign_service()
        plan = service.seed_campaign(niche=req.niche, days=req.days)
        return {
            "status": "success",
            "message": f"Successfully seeded {len(plan)} days for campaign.",
            "plan_summary": [
                {
                    "title": p["title"],
                    "when_to_post": p["when_to_post"]
                } for p in plan[:5]
            ]
        }
    except Exception as exc:
        logger.exception("Failed to seed campaign.")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/campaign/status")
def campaign_status() -> dict:
    """Return status from Excel database."""
    return get_campaign_service().get_campaign_summary()


@app.get("/api/campaign/posts")
def list_posts() -> dict:
    """View all rows in the Excel database."""
    from campaign_manager.excel_manager import get_all_rows
    df = get_all_rows()
    # Replace NaN with None for JSON serialization
    return {
        "total": len(df),
        "posts": df.where(df.notnull(), None).to_dict("records") if not df.empty else []
    }


@app.post("/api/trigger/generate")
def force_generate() -> dict:
    """Manually pick the next pending row from Excel and generate."""
    from scheduler.daily_scheduler import daily_generation_job
    daily_generation_job()
    return {"status": "success", "message": "Manual generation triggered."}


@app.post("/api/trigger/publish")
def force_publish() -> dict:
    """Manually publish any approved posts immediately."""
    from scheduler.daily_scheduler import daily_publishing_job
    daily_publishing_job(force=True)
    return {"status": "success", "message": "Manual publish triggered successfully."}


if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "main_pipeline:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=True,
    )
