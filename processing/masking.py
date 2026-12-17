"""
Document masking module for SafeCopy.

Applies permanent opaque masks to user-selected image regions
and exports a flattened PNG without original metadata.

Contract:
    mask_document(image_bytes, selected_fields) -> bytes
"""

from __future__ import annotations

import warnings
from io import BytesIO
from typing import Literal, TypedDict

from PIL import Image, ImageDraw, UnidentifiedImageError


FieldType = Literal[
    "aadhaar",
    "pan",
    "phone",
    "dob",
    "email",
    "address",
    "manual"
]


class SelectedField(TypedDict):
    field_id: str
    field_type: FieldType
    box: list[int]


MAX_IMAGE_BYTES = 5 * 1024 * 1024

ALLOWED_FIELD_TYPES = {
    "aadhaar",
    "pan",
    "phone",
    "dob",
    "email",
    "address",
    "manual"
}

MASK_COLOR = (0, 0, 0)


def _decode_image(image_bytes: bytes) -> Image.Image:
    """
    Decode and validate the uploaded PNG/JPEG image.

    Returns:
        An RGB image composited against a white background.

    Raises:
        TypeError: If the input is not bytes.
        ValueError: If the image is empty, oversized, unsupported,
                    corrupted or exceeds Pillow's image safety limits.
    """

    if not isinstance(image_bytes, bytes):
        raise TypeError("image_bytes must be bytes.")

    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the 5 MiB size limit.")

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


def _validate_selected_fields(
    selected_fields: list[SelectedField],
    image_size: tuple[int, int]
) -> list[SelectedField]:
    """
    Validate selected fields and their original-image coordinates.

    Rejects malformed fields, duplicate IDs and out-of-bounds boxes.

    Raises:
        TypeError: If the input structure or coordinate types are invalid.
        ValueError: If a field ID, type or bounding box is invalid.
    """

    if not isinstance(selected_fields, list):
        raise TypeError("selected_fields must be a list.")

    image_width, image_height = image_size

    validated_fields: list[SelectedField] = []
    seen_ids: set[str] = set()

    required_keys = {"field_id", "field_type", "box"}

    for index, field in enumerate(selected_fields):

        if not isinstance(field, dict):
            raise TypeError(
                f"Selected field {index} must be a dictionary."
            )

        if set(field.keys()) != required_keys:
            raise ValueError(
                f"Selected field {index} must contain exactly "
                "field_id, field_type and box."
            )

        field_id = field["field_id"]
        field_type = field["field_type"]
        box = field["box"]

        if not isinstance(field_id, str) or not field_id.strip():
            raise ValueError(
                f"Selected field {index} has an invalid field ID."
            )

        if field_id in seen_ids:
            raise ValueError(
                f"Duplicate field ID: {field_id}"
            )

        seen_ids.add(field_id)

        if field_type not in ALLOWED_FIELD_TYPES:
            raise ValueError(
                f"Unsupported field type: {field_type}"
            )

        if not isinstance(box, (list, tuple)) or len(box) != 4:
            raise ValueError(
                f"Selected field {index} has an invalid bounding box."
            )

        if any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in box
        ):
            raise TypeError(
                f"Selected field {index} has non-integer coordinates."
            )

        left, top, right, bottom = box

        if (
            left < 0
            or top < 0
            or right <= left
            or bottom <= top
            or right > image_width
            or bottom > image_height
        ):
            raise ValueError(
                f"Selected field {index} has an empty "
                "or out-of-bounds rectangle."
            )

        validated_fields.append({
            "field_id": field_id,
            "field_type": field_type,
            "box": [left, top, right, bottom]
        })

    return validated_fields


def mask_document(
    image_bytes: bytes,
    selected_fields: list[SelectedField]
) -> bytes:
    """
    Permanently mask selected regions and export a flattened PNG.

    Args:
        image_bytes: Normalized PNG/JPEG image bytes.
        selected_fields: User-approved field dictionaries containing
                         field_id, field_type and original-image box.

    Returns:
        Flattened PNG bytes containing opaque masks.

    Raises:
        TypeError: If the input data has invalid types.
        ValueError: If the image or selected bounding boxes are invalid.
    """

    image = _decode_image(image_bytes)

    validated_fields = _validate_selected_fields(
        selected_fields,
        image.size
    )

    draw = ImageDraw.Draw(image)

    for field in validated_fields:

        left, top, right, bottom = field["box"]

        draw.rectangle(
            (left, top, right - 1, bottom - 1),
            fill=MASK_COLOR
        )

    output = BytesIO()

    image.save(
        output,
        format="PNG",
        optimize=True
    )

    return output.getvalue()