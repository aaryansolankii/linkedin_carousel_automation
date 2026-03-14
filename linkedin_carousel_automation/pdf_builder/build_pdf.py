"""Combine slide images into a single PDF document using Pillow (no external dependencies)."""

from __future__ import annotations

import logging
from pathlib import Path
from PIL import Image

logger = logging.getLogger(__name__)


def build_pdf(image_paths: list[str], output_path: str | None = None) -> str:
    """Combine slide PNG images into a single carousel PDF.

    Args:
        image_paths: ordered list of absolute paths to slide PNG images
        output_path: optional explicit output path; defaults to sibling of slides dir

    Returns:
        absolute path to the generated PDF
    """
    if not image_paths:
        raise ValueError("No slide images provided for PDF generation.")

    # Determine output location
    first_image = Path(image_paths[0])
    if output_path:
        pdf_path = Path(output_path)
    else:
        # Place PDF next to the slides/ directory
        slides_dir = first_image.parent
        pdf_path = slides_dir.parent / "carousel_post.pdf"

    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    # Use Pillow to combine images into a PDF
    images_to_pdf = []
    
    for img_path in image_paths:
        p = Path(img_path)
        if not p.exists():
            logger.warning("Slide image not found, skipping: %s", p)
            continue

        try:
            # Open image and ensure it's RGB
            img = Image.open(p)
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            # We must load the image into memory before closing the file context
            img.load() 
            images_to_pdf.append(img)
        except Exception:
            logger.exception("Failed to process image: %s", p)
            continue

    if not images_to_pdf:
        raise RuntimeError("No valid slide images available for PDF generation.")

    # Save as PDF
    logger.info("Combining %d slides into PDF using Pillow: %s", len(images_to_pdf), pdf_path)
    
    # The first image is the base, subsequent images are appended
    images_to_pdf[0].save(
        str(pdf_path),
        save_all=True,
        append_images=images_to_pdf[1:]
    )

    # Clean up (closing images)
    for img in images_to_pdf:
        img.close()

    logger.info("PDF generated successfully: %s (%d bytes)", pdf_path, pdf_path.stat().st_size)
    return str(pdf_path)
