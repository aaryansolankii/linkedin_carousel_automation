"""Send carousel preview approval emails with inline slide images."""

from __future__ import annotations

import logging
import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from config.settings import get_settings

logger = logging.getLogger(__name__)


def _build_slides_html(image_paths: list[str]) -> str:
    """Generate HTML img tags for inline slide previews."""
    slides_html = ""
    for i, path in enumerate(image_paths, start=1):
        slides_html += f"""
        <div style="margin-bottom: 12px;">
            <p style="font-size: 13px; font-weight: 600; color: #6B7280; margin-bottom: 4px;">
                Slide {i}
            </p>
            <img src="cid:slide_{i}" 
                 style="max-width: 400px; border-radius: 12px; border: 1px solid #E5E7EB; display: block;" 
                 alt="Slide {i}">
        </div>
        """
    return slides_html


def _build_approval_email_html(
    post_id: str,
    topic: str,
    caption: str,
    image_paths: list[str],
) -> str:
    """Create the HTML approval email body."""
    settings = get_settings()
    base_url = settings.server_base_url

    approve_link = f"{base_url}/approve?post_id={post_id}"
    reject_link = f"{base_url}/reject?post_id={post_id}"

    formatted_caption = caption.replace("\n", "<br>")
    slides_preview = _build_slides_html(image_paths)

    return f"""
    <html>
    <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                 color: #1F2937; line-height: 1.6; max-width: 650px; margin: 0 auto; padding: 20px;">
        
        <div style="background: linear-gradient(135deg, #4F46E5, #7C3AED); 
                     padding: 24px 30px; border-radius: 16px 16px 0 0; color: white;">
            <h2 style="margin: 0 0 8px 0; font-size: 22px;">📊 Carousel Post Approval</h2>
            <p style="margin: 0; opacity: 0.9; font-size: 14px;">
                {settings.niche} AI Content Review
            </p>
        </div>

        <div style="background: #FFFFFF; padding: 30px; border: 1px solid #E5E7EB; border-top: none;">
            
            <p style="font-size: 14px; color: #6B7280; margin-bottom: 4px; font-weight: 600;">
                TOPIC
            </p>
            <p style="font-size: 18px; font-weight: 700; color: #1F2937; margin-bottom: 24px;">
                {topic}
            </p>

            <p style="font-size: 14px; color: #6B7280; margin-bottom: 8px; font-weight: 600;">
                CAROUSEL PREVIEW ({len(image_paths)} slides)
            </p>
            <div style="background: #F9FAFB; padding: 16px; border-radius: 12px; margin-bottom: 24px;">
                {slides_preview}
            </div>

            <p style="font-size: 14px; color: #6B7280; margin-bottom: 8px; font-weight: 600;">
                LINKEDIN CAPTION
            </p>
            <div style="background: #F9FAFB; padding: 20px; border-radius: 12px; 
                        margin-bottom: 24px; font-size: 15px; color: #374151;">
                {formatted_caption}
            </div>

            <div style="text-align: center; margin: 32px 0 16px 0;">
                <a href="{approve_link}" 
                   style="background: linear-gradient(135deg, #10B981, #059669); 
                          color: white; padding: 14px 36px; text-decoration: none; 
                          border-radius: 10px; font-weight: 700; font-size: 16px; 
                          display: inline-block; margin-right: 16px;">
                    ✅ Approve
                </a>
                <a href="{reject_link}" 
                   style="background: linear-gradient(135deg, #EF4444, #DC2626); 
                          color: white; padding: 14px 36px; text-decoration: none; 
                          border-radius: 10px; font-weight: 700; font-size: 16px; 
                          display: inline-block;">
                    ❌ Reject
                </a>
            </div>
        </div>

        <div style="background: #F3F4F6; padding: 16px 30px; border-radius: 0 0 16px 16px; 
                     text-align: center; font-size: 12px; color: #9CA3AF;">
            ID Reference: {post_id} • LinkedIn Carousel Automation
        </div>
    </body>
    </html>
    """


def send_approval_email(
    post_id: str,
    topic: str,
    caption: str,
    image_paths: list[str],
) -> None:
    """Send a review/approval email for a generated carousel post."""
    settings = get_settings()

    html_body = _build_approval_email_html(
        post_id, topic, caption, image_paths,
    )

    # Build email with inline images
    message = MIMEMultipart("related")
    message["Subject"] = f"📊 Carousel Approval: {topic[:60]}"
    message["From"] = settings.email_user
    message["To"] = settings.owner_email

    # HTML body
    msg_alt = MIMEMultipart("alternative")
    message.attach(msg_alt)
    msg_alt.attach(MIMEText("Please enable HTML to view this email.", "plain", "utf-8"))
    msg_alt.attach(MIMEText(html_body, "html", "utf-8"))

    # Attach slide images inline
    for i, img_path in enumerate(image_paths, start=1):
        try:
            p = Path(img_path)
            if p.exists():
                with open(p, "rb") as f:
                    mime_img = MIMEImage(f.read())
                mime_img.add_header("Content-ID", f"<slide_{i}>")
                mime_img.add_header("Content-Disposition", "inline", filename=p.name)
                message.attach(mime_img)
        except Exception:
            logger.exception("Failed to attach slide %d image.", i)

    # Send
    logger.info("Sending approval email for post %s to %s", post_id, settings.owner_email)
    try:
        if settings.email_port == 465:
            with smtplib.SMTP_SSL(settings.email_host, settings.email_port, timeout=30) as server:
                server.login(settings.email_user, settings.email_password)
                server.sendmail(settings.email_user, [settings.owner_email], message.as_string())
        else:
            with smtplib.SMTP(settings.email_host, settings.email_port, timeout=30) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.email_user, settings.email_password)
                server.sendmail(settings.email_user, [settings.owner_email], message.as_string())
    except Exception:
        logger.exception("Failed to send approval email for post %s.", post_id)
        raise

    logger.info("Approval email sent for post %s.", post_id)
