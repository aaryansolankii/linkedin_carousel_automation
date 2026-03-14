"""Excel manager for persistent storage of the campaign plan and post statuses."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

# Path to the campaign database
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = PROJECT_ROOT / "output" / "campaign_plan.xlsx"


def _ensure_db_exists() -> None:
    """Create the Excel file with correct headers if it doesn't exist."""
    if not DB_PATH.exists():
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Using exact headers as per user screenshot
        columns = [
            "title",
            "hook",
            "about",
            "generation_date",
            "post_content",
            "image_path",
            "approved",
            "when_to_post",
            "posted"
        ]
        df = pd.DataFrame(columns=columns)
        df.to_excel(DB_PATH, index=False)
        logger.info("Created new campaign database at %s", DB_PATH)


def get_all_rows() -> pd.DataFrame:
    """Read the entire Excel database."""
    _ensure_db_exists()
    return pd.read_excel(DB_PATH)


def append_plan_rows(rows: list[dict]) -> None:
    """Add multiple planned rows (from seeding)."""
    _ensure_db_exists()
    df = get_all_rows()
    new_df = pd.DataFrame(rows)
    updated_df = pd.concat([df, new_df], ignore_index=True)
    updated_df.to_excel(DB_PATH, index=False)
    logger.info("Appended %d rows to campaign plan.", len(rows))


def update_row_by_title(title: str, data: dict) -> None:
    """Update specific column values for a post by its unique title."""
    df = get_all_rows()
    mask = df["title"] == title
    if not df[mask].empty:
        for col, val in data.items():
            if col in df.columns:
                df.loc[mask, col] = val
        df.to_excel(DB_PATH, index=False)
        logger.debug("Updated post '%s' with %s", title, data.keys())


def get_row_for_next_pending() -> dict | None:
    """Find the first row that hasn't been generated yet (no generation_date)."""
    df = get_all_rows()
    if df.empty:
        return None
    
    # Next pending is a row where image_path is empty and approved is not 'Yes'
    pending = df[df["image_path"].isna() | (df["image_path"] == "")]
    if pending.empty:
        return None
    return pending.iloc[0].to_dict()


def get_row_by_image_path(image_path: str) -> dict | None:
    """Find a row by its generated identifier (using image_path as unique key)."""
    df = get_all_rows()
    # Since image_path contains the folder/post_id, we can use it to find the row
    mask = df["image_path"].astype(str).str.contains(str(image_path))
    if df[mask].empty:
        return None
    return df[mask].iloc[0].to_dict()
