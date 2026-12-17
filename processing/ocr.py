"""
OCR extraction module for SafeCopy.

Extracts individual words and their bounding boxes from
normalized PNG/JPEG image bytes.

Contract:
    extract_text(image_bytes) -> list[dict]

Each result:
    {
        "text": str,
        "box": [left, top, right, bottom]
    }
"""

from __future__ import annotations

import os
from io import BytesIO
from typing import TypedDict

import cv2
import numpy as np
import pytesseract

from PIL import Image, UnidentifiedImageError
from pytesseract import Output

TESSERACT_CONFIG = "--oem 3 --psm 11"

TESSERACT_CMD = os.getenv("TESSERACT_CMD")

if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


class OCRWord(TypedDict):
    text: str
    box: list[int]



def _decode_image(image_bytes: bytes) -> np.ndarray:
    """
    Decode PNG/JPEG bytes into an RGB NumPy array.

    Image orientation is expected to have already been
    normalized by M1's upload validation function.
    """

    if not isinstance(image_bytes, bytes):
        raise TypeError("image_bytes must be bytes.")

    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    try:
        with Image.open(BytesIO(image_bytes)) as image:

            if image.format not in {"PNG", "JPEG"}:
                raise ValueError("Only PNG and JPEG images are supported.")

            image.load()
            rgb_image = image.convert("RGB")

            image_array = np.asarray(rgb_image)

    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid or corrupted image.") from exc

    if image_array.size == 0:
        raise ValueError("Unable to decode image.")

    return image_array


def _preprocess_image(image: np.ndarray) -> np.ndarray:
    """
    Convert the image to grayscale and improve contrast.

    CLAHE improves local contrast while retaining the
    original image dimensions.

    No resizing is performed, preserving OCR coordinates.
    """

    grayscale = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(grayscale)

    return enhanced



def extract_text(image_bytes: bytes) -> list[OCRWord]:
    """
    Extract individual words and their bounding boxes.

    Args:
        image_bytes: Normalized PNG/JPEG image bytes.

    Returns:
        A list of dictionaries containing:
            - text: Extracted word
            - box: [left, top, right, bottom]

        Returns an empty list if no valid text regions
        are detected.

    Raises:
        TypeError: Invalid input type.
        ValueError: Empty, corrupted or unsupported image.
        RuntimeError: Tesseract executable unavailable.
    """

    image = _decode_image(image_bytes)

    image_height, image_width = image.shape[:2]

    processed_image = _preprocess_image(image)

    try:
        ocr_data = pytesseract.image_to_data(
            processed_image,
            lang="eng",
            config=TESSERACT_CONFIG,
            output_type=Output.DICT
        )

    except pytesseract.pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR engine not found. "
            "Install Tesseract and ensure it is available through PATH."
        ) from exc

    extracted_words: list[OCRWord] = []

    total_results = len(ocr_data["text"])

    for index in range(total_results):

        text = str(ocr_data["text"][index]).strip()

        if not text:
            continue

        try:
            confidence = float(ocr_data["conf"][index])

            left = int(ocr_data["left"][index])
            top = int(ocr_data["top"][index])
            width = int(ocr_data["width"][index])
            height = int(ocr_data["height"][index])

        except (ValueError, TypeError, IndexError):
            continue

        if confidence < 0:
            continue

        right = left + width
        bottom = top + height

        if width <= 0 or height <= 0:
            continue

        if (
            left < 0
            or top < 0
            or right > image_width
            or bottom > image_height
        ):
            continue

        extracted_words.append(
            {
                "text": text,
                "box": [left, top, right, bottom]
            }
        )

    return extracted_words