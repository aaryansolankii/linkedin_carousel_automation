"""Gemini-based bulk idea generation for seeding the LinkedIn campaign."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from google import genai

from config.settings import get_settings

logger = logging.getLogger(__name__)

BULK_IDEA_PROMPT = """You are a LinkedIn content strategist.

Generate {days} unique LinkedIn post ideas for a {days}-day campaign in the niche: {niche}.

Each idea must be suitable for a carousel post and include:
1. "title": A catchy title for the carousel.
2. "hook": A powerful opening line.
3. "about": A brief summary of the value/insights (1-2 sentences).

The topics should range from educational to motivational, strictly within the {niche} niche.
Avoid repetitive topics. Ensure a logical progression throughout the campaign if possible.

Return the result EXACTLY as a raw JSON array of objects. No markdown, no extra text.

Required JSON format:
[
  {{
    "title": "...",
    "hook": "...",
    "about": "..."
  }},
  ...
]
"""


def _parse_idea_json(raw_text: str) -> list[dict[str, str]]:
    """Parse Gemini output into a list of idea dictionaries."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        array_match = re.search(r"\[[\s\S]*\]", cleaned)
        if array_match:
            try:
                return json.loads(array_match.group(0))
            except json.JSONDecodeError:
                pass
        raise ValueError("Gemini returned non-JSON response for bulk ideas.")


def generate_bulk_ideas(niche: str, days: int) -> list[dict[str, str]]:
    """Generate multiple LinkedIn idea sets (title/hook/about) for a campaign."""
    settings = get_settings()
    prompt = BULK_IDEA_PROMPT.format(niche=niche, days=days)

    client = genai.Client(api_key=settings.gemini_api_key)
    logger.info("Generating %s campaign ideas for niche: %s", days, niche)

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )
    raw = (response.text or "").strip()
    
    ideas = _parse_idea_json(raw)
    
    # Ensure we have precisely 'days' count (trim or pad if necessary)
    if len(ideas) < days:
        logger.warning("Gemini returned only %d ideas, expected %d", len(ideas), days)
    
    return ideas[:days]
