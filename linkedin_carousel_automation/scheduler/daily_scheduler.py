"""APScheduler setup for automated daily LinkedIn content generation and publishing."""

from __future__ import annotations

import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from campaign_manager.campaign_service import get_campaign_service
from config.settings import get_settings

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def daily_generation_job() -> None:
    """Check the Excel plan for the next pending post, generate content/AI images, and email owner."""
    service = get_campaign_service()
    plan = service.get_todays_plan()
    
    if not plan:
        logger.info("📅 No pending posts found in campaign plan. (Did you run /api/campaign/seed?)")
        return

    title = plan["title"]
    logger.info("🌟 Starting Generation for: %s", title)

    try:
        # 1. Generate Carousel Slides Content (Structured)
        from content_engine.post_generator import generate_carousel_content
        # Prepare the topic data dictionary expected by the generator
        topic_data = {
            "topic": title,
            "angle": plan.get("hook", ""),
            "target_audience": "LinkedIn Professionals",
            "key_takeaway": plan.get("about", "")
        }
        content = generate_carousel_content(topic_data) 

        # 2. Build Slide Images (AI Image Generation)
        from carousel_generator.slide_builder import build_slide_images
        # Use a sanitized version of the title for the post_id
        timestamp = datetime.now().strftime('%H%M%S')
        post_id = f"post_{timestamp}" 
        
        image_paths = build_slide_images(content["slides"], post_id=post_id)

        # 3. Build PDF (The images are used to create the carousel PDF)
        from pdf_builder.build_pdf import build_pdf
        pdf_path = build_pdf(image_paths, f"{post_id}.pdf")

        # 4. Save to Database (Mark as generated in Excel)
        service.mark_generated(
            title=title,
            image_path=pdf_path, # We store the PDF path in the image_path column
            post_content=content["caption"]
        )

        # 5. Send Approval Email
        from email_approval.send_preview_email import send_approval_email
        send_approval_email(
            post_id=post_id,
            topic=title,
            caption=content["caption"],
            image_paths=image_paths  # Preview all images
        )

        logger.info("✅ Generation complete for '%s'. Waiting for approval.", title)

    except Exception:
        logger.exception("❌ Failed generation for '%s'", title)


def daily_publishing_job(force: bool = False) -> None:
    """Find all posts in Excel that are approved and ready (based on when_to_post) and publish."""
    service = get_campaign_service()
    ready_posts = service.get_approved_posts_to_publish(force_now=force)

    if not ready_posts:
        if force:
            logger.info("📭 No approved posts found even in manual force mode.")
        else:
            logger.info("📭 No approved posts ready for publishing at this time.")
        return

    logger.info("🚀 Found %d posts ready to publish.", len(ready_posts))

    for post in ready_posts:
        try:
            from linkedin_api.publish_post import publish_carousel
            
            logger.info("Publishing: %s", post['title'])
            
            success = publish_carousel(
                pdf_path=post["image_path"], # Stored as image_path in Excel
                caption=post["post_content"]
            )
            
            if success:
                service.mark_published(post["title"])
                logger.info("✅ Successfully published '%s'", post['title'])
            else:
                logger.error("❌ Failed to publish '%s'. Check LinkedIn API logs above.", post['title'])

        except Exception:
            logger.exception("❌ Error publishing '%s'", post['title'])


def start_scheduler() -> None:
    """Bootstrap the background scheduler."""
    settings = get_settings()

    # Generation Job (runs daily at generation_time)
    gen_h, gen_m = settings.generation_time.split(":")
    scheduler.add_job(
        daily_generation_job,
        trigger=CronTrigger(hour=int(gen_h), minute=int(gen_m)),
        id="content_generation",
        replace_existing=True,
    )

    # Publishing Sweep (check every 30 mins for approved posts whose time has come)
    scheduler.add_job(
        daily_publishing_job,
        trigger="interval",
        minutes=30,
        id="linkedin_publishing_sweep",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("⏰ Scheduler started: Gen @ %s, Pub Sweep every 30 mins", settings.generation_time)


def stop_scheduler() -> None:
    """Cleanly shut down the scheduler."""
    if scheduler.running:
        scheduler.shutdown()
