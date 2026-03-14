"""Generate structured carousel slide content and LinkedIn caption using Gemini."""

from __future__ import annotations

import json
import logging
import re

from google import genai

from config.settings import get_settings

logger = logging.getLogger(__name__)

CAROUSEL_PROMPT = """You are an expert LinkedIn carousel content creator.

Topic: {topic}
Angle: {angle}
Target Audience: {target_audience}
Key Takeaway: {key_takeaway}
Number of slides: {num_slides}

Create structured content for a LinkedIn carousel with EXACTLY {num_slides} slides.

Each slide must follow this structure:
- Slide 1: Hook / Title — a bold, attention-grabbing statement
- Slide 2: Key Insight — the core concept or statistic
- Slide 3: Explanation — break it down simply
- Slide 4: Example or Strategy — real-world application (only if {num_slides} >= 4)
- Slide 5: Call to Action — engage the audience (only if {num_slides} >= 5)

For each slide provide:
- "slide_number": integer
- "heading": short bold heading (max 8 words)
- "body": supporting text (2-4 sentences, punchy and clear)
- "visual_hint": what icon or visual element should accompany this slide

Also generate a LinkedIn caption (150-250 words) that:
- Opens with a hook
- Summarises the carousel value
- Ends with a question or CTA
- Includes 5-7 hashtags at the end

Return EXACTLY as a raw JSON object (no markdown wrapping):
{{
  "slides": [
    {{
      "slide_number": 1,
      "heading": "...",
      "body": "...",
      "visual_hint": "..."
    }}
  ],
  "caption": "..."
}}
"""


def _parse_carousel_json(raw_text: str) -> dict:
    """Parse Gemini carousel output with robustness."""
    cleaned = raw_text.strip()
    
    # Remove markdown code blocks
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE | re.MULTILINE)
    cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)

    # Attempt to find the core JSON object if there's surrounding text
    obj_match = re.search(r"(\{[\s\S]*\})", cleaned)
    if obj_match:
        cleaned = obj_match.group(1)

    try:
        # strict=False allows control characters like literal newlines or tabs 
        # that Gemini sometimes puts inside strings
        return json.loads(cleaned, strict=False)
    except json.JSONDecodeError as e:
        logger.error("Initial JSON parse failed: %s. Attempting further cleaning.", e)
        # Attempt to remove literal control chars manually if strict=False didn't catch them
        cleaned = "".join(c if ord(c) >= 32 or c in "\n\r\t" else f"\\u{ord(c):04x}" for c in cleaned)
        try:
            return json.loads(cleaned, strict=False)
        except Exception:
            raise ValueError(f"Gemini returned invalid JSON for carousel content: {str(e)}")


def generate_carousel_content(topic_data: dict[str, str]) -> dict:
    """Generate slide content and caption for a carousel post.

    Args:
        topic_data: dict with keys topic, angle, target_audience, key_takeaway

    Returns:
        dict with keys 'slides' (list of slide dicts) and 'caption' (str)
    """
    settings = get_settings()
    prompt = CAROUSEL_PROMPT.format(
        topic=topic_data["topic"],
        angle=topic_data.get("angle", ""),
        target_audience=topic_data.get("target_audience", ""),
        key_takeaway=topic_data.get("key_takeaway", ""),
        num_slides=settings.slides_per_carousel,
    )

    client = genai.Client(api_key=settings.gemini_api_key)
    logger.info("Generating carousel content for topic: %s", topic_data["topic"])

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )
    raw = (response.text or "").strip()
    if not raw:
        raise RuntimeError("Gemini returned empty carousel content.")

    data = _parse_carousel_json(raw)

    # Validate
    slides = data.get("slides", [])
    if not slides:
        raise ValueError("No slides found in Gemini carousel response.")

    caption = data.get("caption", "")
    if not caption:
        logger.warning("No caption generated — will use a default.")
        caption = f"Check out my latest carousel on {topic_data['topic']}! 🔥"

    logger.info("Generated %d slides with caption (%d chars)", len(slides), len(caption))
    return {"slides": slides, "caption": caption}
