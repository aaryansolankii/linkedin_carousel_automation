"""Upload PDF documents to LinkedIn as shareable document assets."""

from __future__ import annotations

import logging
import os

import requests

from config.settings import get_settings

logger = logging.getLogger(__name__)

REGISTER_URL = "https://api.linkedin.com/rest/documents?action=initializeUpload"


def _get_headers() -> dict[str, str]:
    """Build LinkedIn REST API headers."""
    settings = get_settings()
    return {
        "Authorization": f"Bearer {settings.linkedin_access_token}",
        "Content-Type": "application/json",
        "LinkedIn-Version": "202602",
        "X-Restli-Protocol-Version": "2.0.0",
    }


def upload_document(pdf_path: str) -> str | None:
    """Upload a PDF to LinkedIn and return the document URN.

    Process:
        1. Initialize upload → get upload URL + document URN
        2. PUT the PDF binary to the upload URL
        3. Return the document URN for use in post creation

    Returns:
        Document URN string or None on failure
    """
    settings = get_settings()
    org_urn = settings.linkedin_org_urn

    if not pdf_path or not os.path.isfile(pdf_path):
        logger.error("PDF file not found: %s", pdf_path)
        return None

    headers = _get_headers()

    # Step 1: Initialize upload
    init_payload = {
        "initializeUploadRequest": {
            "owner": org_urn,
        }
    }

    logger.info("Initializing document upload for %s", pdf_path)
    try:
        init_res = requests.post(REGISTER_URL, headers=headers, json=init_payload, timeout=30)
    except requests.RequestException:
        logger.exception("Network error during document upload initialization.")
        return None

    if init_res.status_code not in (200, 201):
        logger.error(
            "Failed to initialize document upload. Status: %s, Body: %s",
            init_res.status_code, init_res.text,
        )
        return None

    init_data = init_res.json()
    upload_url = init_data["value"]["uploadUrl"]
    document_urn = init_data["value"]["document"]

    logger.info("Upload URL received. Document URN: %s", document_urn)

    # Step 2: Upload the PDF binary
    try:
        with open(pdf_path, "rb") as f:
            put_headers = {
                "Authorization": headers["Authorization"],
                "Content-Type": "application/pdf",
            }
            put_res = requests.put(upload_url, headers=put_headers, data=f, timeout=120)
    except Exception:
        logger.exception("Failed to upload PDF binary.")
        return None

    if put_res.status_code not in (200, 201):
        logger.error(
            "Failed to upload PDF data. Status: %s, Body: %s",
            put_res.status_code, put_res.text,
        )
        return None

    logger.info("Document uploaded successfully: %s", document_urn)
    return document_urn
