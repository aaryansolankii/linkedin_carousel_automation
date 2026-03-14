"""Campaign service for managing the LinkedIn carousel lifecycle via Excel."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path

from campaign_manager.excel_manager import (
    get_all_rows,
    update_row_by_title,
    get_row_for_next_pending,
    append_plan_rows,
    get_row_by_image_path
)
from content_engine.topic_generator import generate_bulk_ideas
from config.settings import get_settings

logger = logging.getLogger(__name__)


class CampaignService:
    """Manages the lifecycle of a LinkedIn carousel campaign."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def seed_campaign(self, niche: str | None = None, days: int | None = None) -> list[dict]:
        """Generate a multi-day campaign plan and save to Excel."""
        niche = niche or self.settings.niche
        days = days or self.settings.campaign_days
        
        logger.info("🚀 Seeding %d-day campaign for niche: %s", days, niche)
        ideas = generate_bulk_ideas(niche, days)
        
        plan_rows = []
        # Calculate start date as tomorrow at the configured posting time
        start_date = datetime.now() + timedelta(days=1)
        posting_time = self.settings.posting_time
        
        for i, idea in enumerate(ideas):
            # Format: YYYY-MM-DD HH:MM
            schedule_date = (start_date + timedelta(days=i)).strftime("%Y-%m-%d")
            when_to_post = f"{schedule_date} {posting_time}"
            
            plan_rows.append({
                "title": idea.get("title"),
                "hook": idea.get("hook"),
                "about": idea.get("about"),
                "generation_date": None,
                "post_content": None,
                "image_path": None,
                "approved": "No",
                "when_to_post": when_to_post,
                "posted": "No"
            })
        
        append_plan_rows(plan_rows)
        return plan_rows

    def get_todays_plan(self) -> dict | None:
        """Find the next row that needs generation."""
        return get_row_for_next_pending()

    def mark_generated(self, title: str, image_path: str, post_content: str) -> None:
        """Update row after successful AI content/image generation."""
        update_row_by_title(title, {
            "generation_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "image_path": image_path,
            "post_content": post_content,
            "approved": "No"  # Default to No until email approval
        })

    def approve_post_by_id(self, post_id: str) -> bool:
        """Mark a post as approved via the webhook. post_id is basically the image_path suffix."""
        df = get_all_rows()
        # Find row where image_path contains the post_id
        mask = df["image_path"].astype(str).str.contains(post_id)
        if df[mask].empty:
            return False
            
        title = df[mask].iloc[0]["title"]
        update_row_by_title(title, {"approved": "Yes"})
        logger.info("Post '%s' APPROVED.", title)
        return True

    def reject_post_by_id(self, post_id: str) -> bool:
        """Mark a post as rejected."""
        df = get_all_rows()
        mask = df["image_path"].astype(str).str.contains(post_id)
        if df[mask].empty:
            return False
            
        title = df[mask].iloc[0]["title"]
        update_row_by_title(title, {"approved": "Rejected"})
        logger.warning("Post '%s' REJECTED.", title)
        return True

    def get_approved_posts_to_publish(self, force_now: bool = False) -> list[dict]:
        """Fetch all posts that are approved, marked 'No' for posted, and schedule time reached."""
        df = get_all_rows()
        if df.empty:
            return []
            
        now = datetime.now()
        
        # Filter for approved, not posted
        mask = (df["approved"] == "Yes") & (df["posted"] == "No")
        approved_df = df[mask].copy()
        
        if approved_df.empty:
            return []
            
        # Check time
        results = []
        for _, row in approved_df.iterrows():
            if force_now:
                # Manual trigger: include any approved post
                results.append(row.to_dict())
                continue

            try:
                # Parsing "YYYY-MM-DD HH:MM"
                post_time = datetime.strptime(str(row["when_to_post"]), "%Y-%m-%d %H:%M")
                if now >= post_time:
                    results.append(row.to_dict())
                else:
                    logger.info("Skipping post '%s' until scheduled time: %s", row['title'], row['when_to_post'])
            except (ValueError, TypeError):
                # Fallback if time format is slightly off, but it's approved
                results.append(row.to_dict())
                
        return results

    def mark_published(self, title: str) -> None:
        """Mark the post as successfully published to LinkedIn."""
        update_row_by_title(title, {
            "posted": "Yes"
        })

    def get_campaign_summary(self) -> dict:
        """Return statistics for the dashboard."""
        df = get_all_rows()
        if df.empty:
            return {"total": 0, "status": "Not Seeded"}
            
        return {
            "total_posts": len(df),
            "generated": len(df[df["generation_date"].notna()]),
            "approved": len(df[df["approved"] == "Yes"]),
            "pending_approval": len(df[df["approved"] == "No"] & df[df["generation_date"].notna()]),
            "published": len(df[df["posted"] == "Yes"]),
        }


# Singleton pattern
_instance: CampaignService | None = None


def get_campaign_service() -> CampaignService:
    global _instance
    if _instance is None:
        _instance = CampaignService()
    return _instance
