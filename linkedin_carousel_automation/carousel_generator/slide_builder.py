"""Deterministic PPT-style carousel slide renderer."""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from config.settings import get_settings

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent / "output"

BG_COLOR = (250, 252, 255, 255)
SURFACE_COLOR = (255, 255, 255, 255)
TEXT_PRIMARY = (10, 15, 23, 255)
TEXT_SECONDARY = (80, 91, 107, 255)
TEXT_MUTED = (120, 130, 148, 255)
ACCENT_BLUE = (10, 132, 214, 255)
ACCENT_BLUE_DARK = (52, 101, 154, 255)
ACCENT_BLUE_LIGHT = (232, 244, 255, 255)
BORDER_COLOR = (225, 232, 240, 255)
SHADOW_COLOR = (11, 29, 53, 42)

ROLE_LABELS = {
    1: "Reality Check",
    2: "Key Insight",
    3: "What Matters",
    4: "How To Apply",
    5: "Next Move",
}

FONT_CANDIDATES = {
    "bold": [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
    ],
    "regular": [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ],
}


def build_slide_images(
    slides: list[dict],
    post_id: str | None = None,
) -> list[str]:
    """Render a PPT-style carousel with exact slide text for reliable approval."""
    settings = get_settings()

    if not post_id:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        uid = uuid.uuid4().hex[:6]
        post_id = f"carousel_{ts}_{uid}"

    post_dir = OUTPUT_DIR / post_id / "slides"
    post_dir.mkdir(parents=True, exist_ok=True)

    return _render_ppt_style_slides(slides, post_dir, settings)


def _render_ppt_style_slides(slides: list[dict], post_dir: Path, settings: Any) -> list[str]:
    """Render each slide locally using a clean presentation-inspired layout."""
    width, height = settings.slide_width, settings.slide_height
    image_paths: list[str] = []

    for index, slide in enumerate(slides, start=1):
        canvas = Image.new("RGBA", (width, height), BG_COLOR)
        draw = ImageDraw.Draw(canvas)

        _draw_background(canvas)

        if index == 1:
            _draw_cover_slide(canvas, draw, slide, index, len(slides), settings)
        elif index == len(slides):
            _draw_cta_slide(canvas, draw, slide, index, len(slides), settings)
        else:
            _draw_content_slide(canvas, draw, slide, index, len(slides), settings)

        _draw_footer(draw, width, height, index, len(slides), settings)

        output_path = post_dir / f"slide_{index}.png"
        canvas.convert("RGB").save(output_path, format="PNG")
        image_paths.append(str(output_path))

    logger.info("Rendered %d PPT-style slides to %s", len(image_paths), post_dir)
    return image_paths


def _draw_background(canvas: Image.Image) -> None:
    """Paint a subtle presentation-style background and frame."""
    draw = ImageDraw.Draw(canvas)
    width, height = canvas.size
    footer_y = height - max(72, int(height * 0.07))

    draw.rounded_rectangle(
        [14, 14, width - 14, height - 14],
        radius=28,
        fill=SURFACE_COLOR,
        outline=(242, 246, 250, 255),
        width=2,
    )
    draw.line(
        [(46, footer_y), (width - 46, footer_y)],
        fill=(242, 246, 251, 255),
        width=2,
    )


def _draw_cover_slide(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    slide: dict[str, Any],
    index: int,
    total: int,
    settings: Any,
) -> None:
    """Render the cover slide with a centered title and understated accents."""
    width, height = canvas.size
    niche_text = _format_overline(settings.niche or "LinkedIn Carousel")
    heading = _normalize_text(slide.get("heading", "Untitled"))
    body = _normalize_text(slide.get("body", ""))
    overline_y = int(height * 0.26)
    accent_y = int(height * 0.31)
    heading_y = int(height * 0.36)
    heading_max_width = int(width * 0.70)
    body_max_width = int(width * 0.58)

    overline_font = _font(max(28, int(height * 0.03)), bold=True)
    heading_font, heading_lines, heading_spacing = _fit_text_block(
        draw=draw,
        text=heading,
        max_width=heading_max_width,
        max_height=int(height * 0.26),
        max_size=max(96, int(height * 0.10)),
        min_size=max(60, int(height * 0.055)),
        bold=True,
        line_spacing=0.16,
        max_lines=4,
    )
    body_font, body_lines, body_spacing = _fit_text_block(
        draw=draw,
        text=body,
        max_width=body_max_width,
        max_height=int(height * 0.16),
        max_size=max(34, int(height * 0.038)),
        min_size=max(24, int(height * 0.024)),
        bold=False,
        line_spacing=0.28,
        max_lines=4,
    )

    draw.text(
        (width / 2, overline_y),
        niche_text,
        font=overline_font,
        fill=ACCENT_BLUE,
        anchor="mm",
    )

    heading_block_height = _measure_block_height(draw, heading_lines, heading_font, heading_spacing)
    _draw_centered_lines(
        draw=draw,
        lines=heading_lines,
        font=heading_font,
        y=heading_y,
        fill=TEXT_PRIMARY,
        spacing=heading_spacing,
        width=width,
    )

    subtitle_y = heading_y + heading_block_height + int(height * 0.04)
    _draw_centered_lines(
        draw=draw,
        lines=body_lines,
        font=body_font,
        y=subtitle_y,
        fill=TEXT_SECONDARY,
        spacing=body_spacing,
        width=width,
    )

    draw.rounded_rectangle(
        [width / 2 - max(92, int(width * 0.04)), accent_y, width / 2 + max(92, int(width * 0.04)), accent_y + 6],
        radius=4,
        fill=ACCENT_BLUE,
    )

    _draw_abstract_loops(
        canvas=canvas,
        box=(
            int(width * 0.69),
            int(height * 0.68),
            int(width * 0.93),
            int(height * 0.88),
        ),
        stroke=(121, 184, 229, 80),
        background=None,
    )
    _draw_badge(
        draw=draw,
        box=(
            int(width * 0.08),
            int(height * 0.67),
            int(width * 0.22),
            int(height * 0.71),
        ),
        text="Approved copy layout",
        fill=ACCENT_BLUE_LIGHT,
        text_fill=ACCENT_BLUE_DARK,
    )
    _draw_corner_outline(
        draw,
        (int(width * 0.08), int(height * 0.74)),
        int(width * 0.11),
        int(height * 0.10),
    )


def _draw_content_slide(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    slide: dict[str, Any],
    index: int,
    total: int,
    settings: Any,
) -> None:
    """Render a standard two-column slide with text and a framed visual panel."""
    width, height = canvas.size
    heading = _normalize_text(slide.get("heading", "Untitled"))
    body = _normalize_text(slide.get("body", ""))
    visual_hint = _normalize_text(slide.get("visual_hint", ""))
    label = ROLE_LABELS.get(index, f"Slide {index:02d}")
    left_margin = int(width * 0.06)
    title_x = int(width * 0.085)
    title_y = int(height * 0.07)
    title_width = int(width * 0.50)
    text_box = (
        left_margin,
        int(height * 0.30),
        int(width * 0.46),
        int(height * 0.80),
    )
    panel_box = (
        int(width * 0.53),
        int(height * 0.20),
        int(width * 0.93),
        int(height * 0.84),
    )

    draw.rectangle(
        [
            left_margin,
            title_y + 6,
            left_margin + max(12, int(width * 0.005)),
            title_y + max(110, int(height * 0.10)),
        ],
        fill=ACCENT_BLUE,
    )

    title_font, title_lines, title_spacing = _fit_text_block(
        draw=draw,
        text=heading,
        max_width=title_width,
        max_height=int(height * 0.16),
        max_size=max(76, int(height * 0.072)),
        min_size=max(48, int(height * 0.048)),
        bold=True,
        line_spacing=0.14,
        max_lines=3,
    )
    _draw_left_lines(
        draw=draw,
        lines=title_lines,
        font=title_font,
        x=title_x,
        y=title_y,
        fill=TEXT_PRIMARY,
        spacing=title_spacing,
    )

    bullets = _extract_bullets(body)
    eyebrow_font = _font(max(22, int(height * 0.022)), bold=True)
    draw.text((text_box[0], text_box[1] - max(40, int(height * 0.04))), label.upper(), font=eyebrow_font, fill=ACCENT_BLUE)

    if len(bullets) > 1:
        _draw_bullets(
            draw=draw,
            bullets=bullets,
            box=text_box,
            total=index,
        )
    else:
        paragraph_font, paragraph_lines, paragraph_spacing = _fit_text_block(
            draw=draw,
            text=body,
            max_width=text_box[2] - text_box[0],
            max_height=text_box[3] - text_box[1],
            max_size=max(40, int(height * 0.037)),
            min_size=max(24, int(height * 0.024)),
            bold=False,
            line_spacing=0.32,
            max_lines=10,
        )
        _draw_left_lines(
            draw=draw,
            lines=paragraph_lines,
            font=paragraph_font,
            x=text_box[0],
            y=text_box[1],
            fill=TEXT_SECONDARY,
            spacing=paragraph_spacing,
        )

    variant = _panel_variant(index, total)
    _draw_visual_panel(
        canvas=canvas,
        box=panel_box,
        variant=variant,
        visual_hint=visual_hint,
        label=label,
    )


def _draw_cta_slide(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    slide: dict[str, Any],
    index: int,
    total: int,
    settings: Any,
) -> None:
    """Render a summary / CTA slide with a wide highlight panel."""
    width, height = canvas.size
    heading = _normalize_text(slide.get("heading", "Next Step"))
    body = _normalize_text(slide.get("body", ""))
    visual_hint = _normalize_text(slide.get("visual_hint", ""))
    bullets = _extract_bullets(body, limit=3)

    left_margin = int(width * 0.06)
    title_x = int(width * 0.085)
    title_y = int(height * 0.07)
    draw.rectangle(
        [
            left_margin,
            title_y + 6,
            left_margin + max(12, int(width * 0.005)),
            title_y + max(110, int(height * 0.10)),
        ],
        fill=ACCENT_BLUE,
    )
    title_font, title_lines, title_spacing = _fit_text_block(
        draw=draw,
        text=heading,
        max_width=int(width * 0.48),
        max_height=int(height * 0.18),
        max_size=max(78, int(height * 0.074)),
        min_size=max(50, int(height * 0.048)),
        bold=True,
        line_spacing=0.14,
        max_lines=3,
    )
    _draw_left_lines(
        draw=draw,
        lines=title_lines,
        font=title_font,
        x=title_x,
        y=title_y,
        fill=TEXT_PRIMARY,
        spacing=title_spacing,
    )

    card_box = (
        int(width * 0.06),
        int(height * 0.22),
        int(width * 0.94),
        int(height * 0.82),
    )
    _draw_shadowed_card(canvas, card_box, radius=34, fill=ACCENT_BLUE_DARK, outline=None)

    card_draw = ImageDraw.Draw(canvas)
    badge_box = (
        card_box[0] + max(34, int(width * 0.015)),
        card_box[1] + max(34, int(height * 0.022)),
        card_box[0] + max(250, int(width * 0.16)),
        card_box[1] + max(84, int(height * 0.058)),
    )
    _draw_badge(
        draw=card_draw,
        box=badge_box,
        text="Closing Slide",
        fill=(255, 255, 255, 255),
        text_fill=ACCENT_BLUE_DARK,
    )

    left_box = (
        card_box[0] + max(50, int(width * 0.02)),
        card_box[1] + max(120, int(height * 0.10)),
        card_box[0] + int(width * 0.42),
        card_box[3] - max(56, int(height * 0.04)),
    )
    right_box = (
        card_box[0] + int(width * 0.54),
        card_box[1] + max(86, int(height * 0.06)),
        card_box[2] - max(42, int(width * 0.02)),
        card_box[3] - max(52, int(height * 0.04)),
    )

    callout_font, callout_lines, callout_spacing = _fit_text_block(
        draw=card_draw,
        text=body if len(bullets) == 1 else " ".join(bullets),
        max_width=left_box[2] - left_box[0],
        max_height=int(height * 0.18),
        max_size=max(36, int(height * 0.034)),
        min_size=max(24, int(height * 0.024)),
        bold=False,
        line_spacing=0.28,
        max_lines=5,
    )
    _draw_left_lines(
        draw=card_draw,
        lines=callout_lines,
        font=callout_font,
        x=left_box[0],
        y=left_box[1],
        fill=(245, 248, 252, 255),
        spacing=callout_spacing,
    )

    bullet_y = left_box[1] + _measure_block_height(card_draw, callout_lines, callout_font, callout_spacing) + max(32, int(height * 0.03))
    for bullet in bullets:
        if bullet_y > left_box[3] - 40:
            break
        bullet_font, bullet_lines, bullet_spacing = _fit_text_block(
            draw=card_draw,
            text=bullet,
            max_width=left_box[2] - left_box[0] - 48,
            max_height=120,
            max_size=max(28, int(height * 0.026)),
            min_size=max(22, int(height * 0.021)),
            bold=False,
            line_spacing=0.24,
            max_lines=3,
        )
        card_draw.ellipse([left_box[0], bullet_y + 8, left_box[0] + 18, bullet_y + 26], fill=(121, 184, 229, 255))
        _draw_left_lines(
            draw=card_draw,
            lines=bullet_lines,
            font=bullet_font,
            x=left_box[0] + 34,
            y=bullet_y,
            fill=(255, 255, 255, 255),
            spacing=bullet_spacing,
        )
        bullet_y += _measure_block_height(card_draw, bullet_lines, bullet_font, bullet_spacing) + max(22, int(height * 0.02))

    _draw_cycle_panel(canvas, right_box, visual_hint or "Call to action")


def _draw_visual_panel(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    variant: str,
    visual_hint: str,
    label: str,
) -> None:
    """Draw the right-side visual treatment for a content slide."""
    if variant == "chaos":
        _draw_chaos_panel(canvas, box, visual_hint)
        return

    _draw_shadowed_card(canvas, box, radius=28, fill=SURFACE_COLOR, outline=BORDER_COLOR)
    inner = (box[0] + 24, box[1] + 24, box[2] - 24, box[3] - 24)

    badge_text = visual_hint[:42] if visual_hint else label
    badge_box = (inner[0], inner[1], inner[0] + 250, inner[1] + 46)
    card_draw = ImageDraw.Draw(canvas)
    _draw_badge(
        draw=card_draw,
        box=badge_box,
        text=badge_text,
        fill=ACCENT_BLUE_LIGHT,
        text_fill=ACCENT_BLUE_DARK,
    )

    art_box = (inner[0] + 10, inner[1] + 74, inner[2] - 10, inner[3] - 14)
    if variant == "process":
        _draw_process_panel(canvas, art_box)
    elif variant == "frame":
        _draw_frame_panel(canvas, art_box)
    else:
        _draw_chart_panel(canvas, art_box)


def _draw_process_panel(canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    """Draw a simplified process-card visual."""
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = box
    width = x2 - x1
    segments = 4
    gap = 10
    segment_width = (width - gap * (segments - 1)) // segments
    colors = [
        (187, 212, 125, 255),
        (255, 210, 83, 255),
        (98, 198, 244, 255),
        (230, 94, 72, 255),
    ]
    top = y1 + 36
    title_font = _font(22, bold=True)
    value_font = _font(20, bold=True)
    body_font = _font(16, bold=False)

    for idx in range(segments):
        left = x1 + idx * (segment_width + gap)
        right = left + segment_width
        draw.rounded_rectangle([left, top, right, top + 64], radius=16, fill=(14, 61, 91, 255))
        draw.polygon(
            [
                (left, top + 82),
                (right - 18, top + 82),
                (right, top + 108),
                (right - 18, top + 134),
                (left, top + 134),
                (left + 18, top + 108),
            ],
            fill=colors[idx],
        )
        draw.rounded_rectangle([left + 10, top + 150, right - 10, y2 - 20], radius=16, fill=(14, 61, 91, 255))
        draw.text(((left + right) / 2, top + 34), f"{idx + 1:02d}", font=title_font, fill=(255, 255, 255, 255), anchor="mm")
        draw.text(((left + right) / 2, top + 108), "Step", font=value_font, fill=(31, 57, 79, 255), anchor="mm")

        sample_lines = _wrap_text(
            draw=draw,
            text="Keep the sequence clear and easy to follow.",
            font=body_font,
            max_width=segment_width - 28,
            max_lines=5,
        )
        _draw_centered_lines(
            draw=draw,
            lines=sample_lines,
            font=body_font,
            y=top + 176,
            fill=(237, 244, 248, 255),
            spacing=6,
            width=left + segment_width,
            x_override=(left + right) / 2,
        )


def _draw_chaos_panel(canvas: Image.Image, box: tuple[int, int, int, int], visual_hint: str) -> None:
    """Draw a blue panel with a looped path illustration."""
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(box, radius=34, fill=ACCENT_BLUE_DARK)
    line_box = (box[0] + 36, box[1] + 38, box[2] - 36, box[3] - 38)
    _draw_abstract_loops(canvas, line_box, stroke=(255, 255, 255, 224), background=None)

    if visual_hint:
        hint_font = _font(20, bold=True)
        wrapped = _wrap_text(draw, visual_hint, hint_font, line_box[2] - line_box[0], max_lines=2)
        _draw_centered_lines(
            draw=draw,
            lines=wrapped,
            font=hint_font,
            y=box[3] - 86,
            fill=(228, 239, 249, 220),
            spacing=4,
            width=canvas.size[0],
            x_override=(box[0] + box[2]) / 2,
        )


def _draw_chart_panel(canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    """Draw a clean chart-like visual card."""
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = box
    chart_box = (x1 + 26, y1 + 28, x2 - 26, y2 - 38)

    draw.rounded_rectangle(chart_box, radius=22, fill=(246, 250, 254, 255), outline=BORDER_COLOR, width=2)
    inner = (chart_box[0] + 34, chart_box[1] + 46, chart_box[2] - 34, chart_box[3] - 34)

    draw.rectangle([inner[0], inner[1], inner[2], inner[3]], fill=(255, 255, 255, 255))
    axis_color = (162, 177, 192, 255)
    draw.line([(inner[0], inner[3]), (inner[2], inner[3])], fill=axis_color, width=3)
    draw.line([(inner[0], inner[1]), (inner[0], inner[3])], fill=axis_color, width=3)

    bars = [0.28, 0.38, 0.54, 0.76, 0.88]
    bar_width = 38
    gap = 28
    for idx, ratio in enumerate(bars):
        left = inner[0] + 32 + idx * (bar_width + gap)
        top = int(inner[3] - (inner[3] - inner[1] - 30) * ratio)
        fill = ACCENT_BLUE if idx == len(bars) - 1 else (170, 207, 236, 255)
        draw.rounded_rectangle([left, top, left + bar_width, inner[3]], radius=14, fill=fill)

    points = []
    for idx, ratio in enumerate([0.2, 0.26, 0.44, 0.62, 0.84]):
        px = inner[0] + 50 + idx * (bar_width + gap)
        py = int(inner[3] - (inner[3] - inner[1] - 20) * ratio)
        points.append((px, py))
    draw.line(points, fill=ACCENT_BLUE_DARK, width=6, joint="curve")
    for px, py in points:
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=ACCENT_BLUE_DARK)


def _draw_frame_panel(canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    """Draw a framed concept panel inspired by presentation placeholder art."""
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = box

    width = x2 - x1
    height = y2 - y1
    outer_margin_x = max(22, width // 10)
    outer_margin_y = max(12, height // 28)
    border_padding_x = max(18, width // 12)
    border_padding_y = max(24, height // 12)
    art_padding_x = max(22, width // 7)
    art_padding_y = max(36, height // 5)

    frame_box = (x1 + outer_margin_x, y1 + outer_margin_y, x2 - outer_margin_x, y2 - outer_margin_y)
    draw.rounded_rectangle(frame_box, radius=22, fill=(248, 246, 240, 255))
    outer = (
        frame_box[0] + border_padding_x,
        frame_box[1] + border_padding_y,
        frame_box[2] - border_padding_x,
        frame_box[3] - border_padding_y,
    )
    draw.rounded_rectangle(outer, radius=16, fill=(255, 255, 255, 255), outline=(226, 223, 217, 255), width=8)
    inner = (
        outer[0] + art_padding_x,
        outer[1] + art_padding_y,
        outer[2] - art_padding_x,
        outer[3] - art_padding_y,
    )
    draw.rounded_rectangle(inner, radius=10, fill=(235, 231, 221, 255))

    image_margin_x = max(18, (inner[2] - inner[0]) // 5)
    image_top = inner[1] + max(36, (inner[3] - inner[1]) // 3)
    image_bottom = image_top + max(82, (inner[3] - inner[1]) // 4)
    image_box = (
        inner[0] + image_margin_x,
        image_top,
        inner[2] - image_margin_x,
        min(inner[3] - 28, image_bottom),
    )
    draw.rounded_rectangle(image_box, radius=8, fill=(205, 216, 224, 255))
    for offset in range(0, image_box[2] - image_box[0], 24):
        draw.line(
            [(image_box[0] + offset, image_box[1]), (image_box[0], image_box[1] + offset)],
            fill=(137, 153, 164, 110),
            width=3,
        )


def _draw_cycle_panel(canvas: Image.Image, box: tuple[int, int, int, int], caption: str) -> None:
    """Draw a looping CTA graphic with a caption."""
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(box, radius=28, fill=(255, 255, 255, 26), outline=(255, 255, 255, 65), width=2)

    x1, y1, x2, y2 = box
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2 - 20
    radius = min(x2 - x1, y2 - y1) // 4

    for start, fill in [(35, (121, 184, 229, 255)), (160, (255, 255, 255, 220)), (285, (163, 208, 238, 255))]:
        draw.arc(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            start=start,
            end=start + 88,
            fill=fill,
            width=12,
        )

    arrow_points = [
        (cx + radius - 4, cy - 16),
        (cx + radius + 30, cy - 4),
        (cx + radius - 6, cy + 12),
    ]
    draw.polygon(arrow_points, fill=(255, 255, 255, 255))

    arrow_points = [
        (cx - radius + 8, cy + 20),
        (cx - radius - 28, cy + 6),
        (cx - radius + 10, cy - 6),
    ]
    draw.polygon(arrow_points, fill=(121, 184, 229, 255))

    caption_font, lines, spacing = _fit_text_block(
        draw=draw,
        text=caption,
        max_width=x2 - x1 - 60,
        max_height=110,
        max_size=24,
        min_size=18,
        bold=True,
        line_spacing=0.22,
        max_lines=3,
    )
    _draw_centered_lines(
        draw=draw,
        lines=lines,
        font=caption_font,
        y=y2 - 110,
        fill=ACCENT_BLUE_DARK,
        spacing=spacing,
        width=canvas.size[0],
        x_override=(x1 + x2) / 2,
    )


def _draw_abstract_loops(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    stroke: tuple[int, int, int, int],
    background: tuple[int, int, int, int] | None,
) -> None:
    """Draw a looped line pattern used as a visual placeholder."""
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    if background:
        draw.rounded_rectangle(box, radius=28, fill=background)

    x1, y1, x2, y2 = box
    width = x2 - x1
    height = y2 - y1

    mid_y = y1 + height * 0.54
    left = x1 - 42
    draw.line([(left, mid_y), (x1 + width * 0.18, mid_y)], fill=stroke, width=8)

    loop_boxes = [
        (x1 + width * 0.18, y1 + height * 0.30, x1 + width * 0.36, y1 + height * 0.70),
        (x1 + width * 0.30, y1 + height * 0.18, x1 + width * 0.50, y1 + height * 0.62),
        (x1 + width * 0.40, y1 + height * 0.06, x1 + width * 0.64, y1 + height * 0.84),
        (x1 + width * 0.58, y1 + height * 0.22, x1 + width * 0.78, y1 + height * 0.72),
    ]
    for loop_box in loop_boxes:
        draw.rounded_rectangle(loop_box, radius=26, outline=stroke, width=6)

    right = x2 + 26
    draw.line([(x2 - 10, mid_y), (right, mid_y)], fill=stroke, width=8)
    draw.line([(right - 26, mid_y - 18), (right, mid_y), (right - 26, mid_y + 18)], fill=stroke, width=8)

    canvas.alpha_composite(overlay)


def _draw_corner_outline(draw: ImageDraw.ImageDraw, origin: tuple[int, int], width: int, height: int) -> None:
    """Draw a thin presentation-style frame outline."""
    x, y = origin
    outline = (210, 226, 240, 255)
    draw.line([(x, y), (x + width, y)], fill=outline, width=4)
    draw.line([(x, y), (x, y + height)], fill=outline, width=4)
    draw.line([(x + width, y + height), (x + width, y + 56)], fill=outline, width=4)
    draw.line([(x + width, y + height), (x + 56, y + height)], fill=outline, width=4)


def _draw_badge(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    fill: tuple[int, int, int, int],
    text_fill: tuple[int, int, int, int],
) -> None:
    """Draw a simple rounded badge."""
    draw.rounded_rectangle(box, radius=18, fill=fill)
    font = _font(max(18, (box[3] - box[1]) // 2), bold=True)
    draw.text(
        ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2),
        text,
        font=font,
        fill=text_fill,
        anchor="mm",
    )


def _draw_footer(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    index: int,
    total: int,
    settings: Any,
) -> None:
    """Draw slide metadata footer."""
    font = _font(max(18, int(height * 0.014)), bold=False)
    label = _normalize_text(settings.niche or "LinkedIn Carousel")
    footer_y = height - max(44, int(height * 0.042))
    side_padding = max(60, int(width * 0.03))
    draw.text((side_padding, footer_y), label, font=font, fill=TEXT_MUTED)
    draw.text((width - side_padding, footer_y), f"{index:02d}/{total:02d}", font=font, fill=TEXT_MUTED, anchor="ra")


def _draw_bullets(
    draw: ImageDraw.ImageDraw,
    bullets: list[str],
    box: tuple[int, int, int, int],
    total: int,
) -> None:
    """Draw a neat bullet list that adapts to the available space."""
    max_width = box[2] - box[0] - 40
    box_height = box[3] - box[1]
    font_size = min(38, max(28, box_height // 10))
    font = _font(font_size, bold=False)
    y = box[1]
    spacing = int(font_size * 0.26)

    for bullet in bullets:
        lines = _wrap_text(draw, bullet, font, max_width, max_lines=4)
        if not lines:
            continue

        line_height = _line_height(draw, font)
        block_height = len(lines) * line_height + max(len(lines) - 1, 0) * spacing
        if y + block_height > box[3]:
            break

        draw.ellipse([box[0], y + 12, box[0] + 16, y + 28], fill=ACCENT_BLUE)
        _draw_left_lines(
            draw=draw,
            lines=lines,
            font=font,
            x=box[0] + 32,
            y=y,
            fill=TEXT_SECONDARY,
            spacing=spacing,
        )
        y += block_height + 34


def _draw_shadowed_card(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None,
) -> None:
    """Draw a soft elevated card."""
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(overlay)
    shadow_box = (box[0] + 12, box[1] + 18, box[2] + 12, box[3] + 18)
    shadow_draw.rounded_rectangle(shadow_box, radius=radius, fill=SHADOW_COLOR)
    overlay = overlay.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(overlay)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2 if outline else 0)


def _panel_variant(index: int, total: int) -> str:
    """Choose a right-side panel style based on slide position."""
    if index == 2:
        return "process"
    if index == 3:
        return "chaos"
    if index >= total - 1:
        return "frame"
    return "chart"


def _extract_bullets(text: str, limit: int = 4) -> list[str]:
    """Turn generated body text into presentation-style bullet points."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []

    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    bullets = [part.strip().strip("-* ").rstrip(".") for part in parts if part.strip()]

    if len(bullets) == 1 and len(cleaned) > 120:
        segments = [segment.strip() for segment in cleaned.split(", ") if segment.strip()]
        if len(segments) > 1:
            bullets = segments

    if len(bullets) > limit:
        bullets = bullets[: limit - 1] + [" ".join(bullets[limit - 1:])]

    return bullets


def _normalize_text(text: str) -> str:
    """Normalize whitespace for stable rendering."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _format_overline(text: str) -> str:
    """Convert an overline label into a spaced uppercase treatment."""
    cleaned = _normalize_text(text).upper()
    return " ".join(cleaned.split())


def _font(size: int, bold: bool) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a system font with fallback to Pillow defaults."""
    family = "bold" if bold else "regular"
    for candidate in FONT_CANDIDATES[family]:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _fit_text_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    max_size: int,
    min_size: int,
    bold: bool,
    line_spacing: float,
    max_lines: int,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int]:
    """Find the biggest font size that fits within a text box."""
    normalized = _normalize_text(text)
    best_font = _font(min_size, bold=bold)
    best_lines = [normalized] if normalized else []
    best_spacing = int(min_size * line_spacing)

    for size in range(max_size, min_size - 1, -2):
        font = _font(size, bold=bold)
        spacing = int(size * line_spacing)
        lines = _wrap_text(draw, normalized, font, max_width, max_lines=max_lines)
        block_height = _measure_block_height(draw, lines, font, spacing)
        if lines and block_height <= max_height:
            return font, lines, spacing
        if lines:
            best_font, best_lines, best_spacing = font, lines, spacing

    return best_font, best_lines, best_spacing


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
    max_lines: int,
) -> list[str]:
    """Wrap text based on pixel width."""
    normalized = _normalize_text(text)
    if not normalized:
        return []

    words = normalized.split(" ")
    lines: list[str] = []
    current = words[0]

    for word in words[1:]:
        tentative = f"{current} {word}".strip()
        if _text_width(draw, tentative, font) <= max_width:
            current = tentative
            continue

        lines.append(current)
        current = word

        if len(lines) == max_lines:
            return _trim_last_line(draw, lines, font, max_width)

    lines.append(current)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        return _trim_last_line(draw, lines, font, max_width)

    return lines


def _trim_last_line(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    """Trim the last wrapped line and append an ellipsis if needed."""
    if not lines:
        return lines

    trimmed = lines[:-1]
    last = lines[-1].rstrip()
    while last and _text_width(draw, f"{last}...", font) > max_width:
        last = last[:-1].rstrip()
    trimmed.append(f"{last}..." if last else "...")
    return trimmed


def _text_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> int:
    """Measure text width using Pillow."""
    if not text:
        return 0
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def _line_height(
    draw: ImageDraw.ImageDraw,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> int:
    """Measure a representative line height."""
    bbox = draw.textbbox((0, 0), "Ag", font=font)
    return bbox[3] - bbox[1]


def _measure_block_height(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    spacing: int,
) -> int:
    """Measure total text block height."""
    if not lines:
        return 0
    return len(lines) * _line_height(draw, font) + max(len(lines) - 1, 0) * spacing


def _draw_left_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    x: int,
    y: int,
    fill: tuple[int, int, int, int],
    spacing: int,
) -> None:
    """Draw left-aligned text lines."""
    line_height = _line_height(draw, font)
    cursor_y = y
    for line in lines:
        draw.text((x, cursor_y), line, font=font, fill=fill)
        cursor_y += line_height + spacing


def _draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    y: int,
    fill: tuple[int, int, int, int],
    spacing: int,
    width: int,
    x_override: float | None = None,
) -> None:
    """Draw centered text lines."""
    line_height = _line_height(draw, font)
    cursor_y = y
    center_x = x_override if x_override is not None else width / 2
    for line in lines:
        draw.text((center_x, cursor_y), line, font=font, fill=fill, anchor="ma")
        cursor_y += line_height + spacing
