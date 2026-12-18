"""
Watermarking module for SafeCopy.

Adds recipient-specific identification information to a protected
document and exports the final image as flattened PNG bytes.

Contract:
    add_watermark(image_bytes, recipient_name, purpose, copy_id) -> bytes
"""

from __future__ import annotations

import warnings
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError


MAX_IMAGE_BYTES = 20 * 1024 * 1024

FOOTER_BACKGROUND = (240, 244, 247)
FOOTER_TEXT_COLOR = (32, 49, 63)
FOOTER_BORDER_COLOR = (35, 120, 110)


def _validate_text(value: str, field_name: str) -> str:
    """
    Validate and normalize watermark text.

    Raises:
        TypeError: If the value is not a string.
        ValueError: If the value is empty or contains only whitespace.
    """

    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string.")

    normalized = " ".join(value.split())

    if not normalized:
        raise ValueError(f"{field_name} cannot be empty.")

    return normalized


def _decode_image(image_bytes: bytes) -> Image.Image:
    """
    Decode and validate PNG/JPEG image bytes.

    Returns:
        An RGB image with transparency composited onto white.

    Raises:
        TypeError: If image_bytes is not bytes.
        ValueError: If the image is invalid, unsupported or oversized.
    """

    if not isinstance(image_bytes, bytes):
        raise TypeError("image_bytes must be bytes.")

    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the 20 MiB size limit.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(BytesIO(image_bytes)) as image:

                if image.format not in {"PNG", "JPEG"}:
                    raise ValueError(
                        "Only PNG and JPEG images are supported."
                    )

                image.load()

                if image.width <= 0 or image.height <= 0:
                    raise ValueError("Image dimensions are invalid.")

                rgba_image = image.convert("RGBA")

                background = Image.new(
                    "RGBA",
                    rgba_image.size,
                    (255, 255, 255, 255)
                )

                flattened = Image.alpha_composite(
                    background,
                    rgba_image
                )

                return flattened.convert("RGB")

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning
    ) as exc:
        raise ValueError(
            "Invalid, corrupted or unsafe image."
        ) from exc


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """
    Load a suitable font across Windows and Linux deployments.

    Falls back to Pillow's built-in font if no external font is available.
    """

    font_paths = [
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    ]

    for font_path in font_paths:
        if font_path.is_file():
            try:
                return ImageFont.truetype(str(font_path), size=size)
            except OSError:
                continue

    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _text_width(
    text: str,
    font: ImageFont.ImageFont,
    draw: ImageDraw.ImageDraw
) -> int:
    """Calculate the rendered width of a text string."""

    left, _, right, _ = draw.textbbox(
        (0, 0),
        text,
        font=font
    )

    return right - left


def _split_long_word(
    word: str,
    font: ImageFont.ImageFont,
    draw: ImageDraw.ImageDraw,
    max_width: int
) -> list[str]:
    """Split an unusually long word to fit within the footer width."""

    chunks = []
    current = ""

    for character in word:
        candidate = current + character

        if current and _text_width(candidate, font, draw) > max_width:
            chunks.append(current)
            current = character
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def _wrap_text(
    text: str,
    font: ImageFont.ImageFont,
    draw: ImageDraw.ImageDraw,
    max_width: int
) -> list[str]:
    """
    Wrap watermark text to fit within the available footer width.

    Long individual tokens are split when necessary.
    """

    lines = []
    current = ""

    for word in text.split():

        if _text_width(word, font, draw) > max_width:

            if current:
                lines.append(current)
                current = ""

            chunks = _split_long_word(
                word,
                font,
                draw,
                max_width
            )

            lines.extend(chunks[:-1])
            current = chunks[-1]

            continue

        candidate = f"{current} {word}".strip()

        if current and _text_width(candidate, font, draw) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return lines


def _create_footer(
    image_width: int,
    recipient_name: str,
    purpose: str,
    copy_id: str
) -> Image.Image:
    """
    Create a separate watermark footer.

    Returns:
        An RGB footer image containing all three identification fields.
    """

    font_size = max(12, min(24, image_width // 55))

    font = _load_font(font_size)

    padding = max(14, font_size)
    line_spacing = max(5, font_size // 3)
    row_spacing = max(10, font_size // 2)
    line_height = font_size + line_spacing

    temporary_image = Image.new(
        "RGB",
        (image_width, 1),
        FOOTER_BACKGROUND
    )

    draw = ImageDraw.Draw(temporary_image)

    max_text_width = image_width - (2 * padding)

    fields = [
        ("Recipient", recipient_name),
        ("Purpose", purpose),
        ("Copy ID", copy_id)
    ]

    wrapped_fields = []

    for label, value in fields:

        text = f"{label}: {value}"

        lines = _wrap_text(
            text,
            font,
            draw,
            max_text_width
        )

        wrapped_fields.append(lines)

    total_lines = sum(len(lines) for lines in wrapped_fields)

    footer_height = (
        2 * padding
        + total_lines * line_height
        + (len(fields) - 1) * row_spacing
    )

    footer = Image.new(
        "RGB",
        (image_width, footer_height),
        FOOTER_BACKGROUND
    )

    draw = ImageDraw.Draw(footer)

    draw.rectangle(
        (0, 0, image_width - 1, 3),
        fill=FOOTER_BORDER_COLOR
    )

    current_y = padding

    for lines in wrapped_fields:

        for line in lines:

            draw.text(
                (padding, current_y),
                line,
                fill=FOOTER_TEXT_COLOR,
                font=font
            )

            current_y += line_height

        current_y += row_spacing

    return footer


def add_watermark(
    image_bytes: bytes,
    recipient_name: str,
    purpose: str,
    copy_id: str
) -> bytes:
    """
    Add recipient-specific identification to a protected document.

    A separate footer is appended without covering original document
    pixels. The final image is exported as a flattened PNG.

    Args:
        image_bytes: Protected PNG/JPEG image bytes.
        recipient_name: Intended recipient of the document copy.
        purpose: Agreed document-sharing purpose.
        copy_id: Unique copy identifier generated by M3.

    Returns:
        Final PNG bytes containing recipient, purpose and copy ID.

    Raises:
        TypeError: If an argument has an invalid type.
        ValueError: If an argument or image is invalid.
    """

    recipient_name = _validate_text(
        recipient_name,
        "recipient_name"
    )

    purpose = _validate_text(
        purpose,
        "purpose"
    )

    copy_id = _validate_text(
        copy_id,
        "copy_id"
    )

    image = _decode_image(image_bytes)

    footer = _create_footer(
        image.width,
        recipient_name,
        purpose,
        copy_id
    )

    final_image = Image.new(
        "RGB",
        (
            image.width,
            image.height + footer.height
        ),
        FOOTER_BACKGROUND
    )

    final_image.paste(image, (0, 0))
    final_image.paste(footer, (0, image.height))

    output = BytesIO()

    final_image.save(
        output,
        format="PNG",
        optimize=True
    )

    return output.getvalue()