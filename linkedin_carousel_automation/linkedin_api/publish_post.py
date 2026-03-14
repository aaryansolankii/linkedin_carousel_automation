"""Publish carousel posts to a LinkedIn organization page."""

from __future__ import annotations

import logging

import requests

from config.settings import get_settings
from linkedin_api.upload_document import upload_document

logger = logging.getLogger(__name__)

POSTS_URL = "https://api.linkedin.com/rest/posts"


def publish_carousel(
    pdf_path: str,
    caption: str,
    title: str = "Carousel Post",
) -> bool:
    """Upload a carousel PDF and publish it to the LinkedIn organization page.

    Process:
        1. Upload PDF → retrieve document URN
        2. Create post referencing the document asset

    Args:
        pdf_path: path to the carousel PDF file
        caption: LinkedIn post caption text
        title: document title shown in LinkedIn

    Returns:
        True if published successfully, False otherwise
    """
    settings = get_settings()
    org_urn = settings.linkedin_org_urn

    # Step 1: Upload PDF as document
    logger.info("Uploading carousel PDF: %s", pdf_path)
    document_urn = upload_document(pdf_path)
    if not document_urn:
        logger.error("Document upload failed. Cannot publish carousel.")
        return False

    # Step 2: Create post with document
    headers = {
        "Authorization": f"Bearer {settings.linkedin_access_token}",
        "Content-Type": "application/json",
        "LinkedIn-Version": "202602",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    payload = {
        "author": org_urn,
        "commentary": caption,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "content": {
            "media": {
                "id": document_urn,
                "title": title,
            }
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }

    logger.info("Publishing carousel post to LinkedIn org: %s", org_urn)

    try:
        response = requests.post(POSTS_URL, headers=headers, json=payload, timeout=30)
    except requests.RequestException:
        logger.exception("Network error during carousel post creation.")
        return False

    if response.status_code in (200, 201):
        post_id = response.headers.get("x-restli-id", "unknown")
        logger.info("✅ Carousel published successfully! Post ID: %s", post_id)
        return True
    else:
        logger.error("LinkedIn post failed. Status: %s, Body: %s", response.status_code, response.text)
        return False
