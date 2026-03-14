"""FastAPI-based approval listener for approve/reject actions via email links."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_campaign_service():
    """Late import to avoid circular dependencies."""
    from campaign_manager.campaign_service import get_campaign_service
    return get_campaign_service()


@router.get("/approve", response_class=HTMLResponse)
def approve_post(post_id: str = Query(...)) -> str:
    """Approve a carousel post — marks 'approved' = 'Yes' in Excel."""
    campaign = _get_campaign_service()
    
    success = campaign.approve_post_by_id(post_id)
    
    if not success:
        logger.error("Failed to approve post %s: Not found in Excel.", post_id)
        return """
        <html><body style='font-family:sans-serif; text-align:center; padding-top:50px;'>
            <h1 style='color:red;'>❌ Approval Failed</h1>
            <p>We couldn't find this post in our campaign database.</p>
        </body></html>
        """

    return """
    <html><body style='font-family:sans-serif; text-align:center; padding-top:50px;'>
        <h1 style='color:green;'>✅ Post Approved!</h1>
        <p>This carousel has been queued and will be published at its scheduled time.</p>
        <p><small>You can close this tab now.</small></p>
    </body></html>
    """


@router.get("/reject", response_class=HTMLResponse)
def reject_post(post_id: str = Query(...)) -> str:
    """Reject a carousel post — marks 'approved' = 'Rejected' in Excel."""
    campaign = _get_campaign_service()
    
    success = campaign.reject_post_by_id(post_id)
    
    if not success:
        return """
        <html><body style='font-family:sans-serif; text-align:center; padding-top:50px;'>
            <h1 style='color:red;'>❌ Rejection Failed</h1>
            <p>Post identifier not found.</p>
        </body></html>
        """

    return """
    <html><body style='font-family:sans-serif; text-align:center; padding-top:50px;'>
        <h1 style='color:orange;'>🔄 Post Rejected</h1>
        <p>The post has been marked as rejected. No worry, you can manually trigger a regeneration or wait for the next cycle.</p>
    </body></html>
    """


@router.get("/health")
def health() -> dict:
    """Lightweight health check."""
    return {"status": "ok", "service": "linkedin_carousel_automation"}
