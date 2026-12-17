
"""
Visual validation of OCR bounding boxes.

Creates a synthetic document, extracts its text using
the M2 OCR module, and draws the detected bounding boxes
for manual inspection.
"""

from io import BytesIO
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


# Add project root to Python's module search path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.ocr import extract_text


def main() -> None:
    """Generate a synthetic document and visualize OCR results."""

    # 1. Create synthetic document
    image = Image.new("RGB", (1600, 700), "white")
    draw = ImageDraw.Draw(image)

    font_path = Path(r"C:\Windows\Fonts\arial.ttf")
    label_font_path = Path(r"C:\Windows\Fonts\arial.ttf")

    if not font_path.exists():
        raise FileNotFoundError("Arial font was not found.")

    font = ImageFont.truetype(str(font_path), 48)
    label_font = ImageFont.truetype(str(label_font_path), 22)

    lines = [
        "SAFE COPY OCR TEST",
        "Name: Asha Sharma",
        "DOB: 12/05/2004",
        "Phone: 9000000000",
        "Address: 12 Sample Road",
    ]

    for index, line in enumerate(lines):
        draw.text(
            (100, 80 + index * 110),
            line,
            fill="black",
            font=font
        )

    # 2. Convert image into PNG bytes
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    image_bytes = buffer.getvalue()

    # 3. Run OCR
    results = extract_text(image_bytes)

    if not results:
        raise AssertionError("OCR failed to detect text.")

    # 4. Validate bounding boxes
    image_width, image_height = image.size

    for item in results:
        assert set(item.keys()) == {"text", "box"}

        left, top, right, bottom = item["box"]

        assert item["text"].strip()
        assert 0 <= left < right <= image_width
        assert 0 <= top < bottom <= image_height

    # 5. Draw detected bounding boxes
    annotated_image = image.copy()
    draw = ImageDraw.Draw(annotated_image)

    for index, item in enumerate(results, start=1):
        left, top, right, bottom = item["box"]

        draw.rectangle(
            (left, top, right - 1, bottom - 1),
            outline="red",
            width=3
        )

        draw.text(
            (left, max(0, top - 25)),
            str(index),
            fill="blue",
            font=label_font
        )

    # 6. Save visualization in project root
    output_path = PROJECT_ROOT / "ocr_visualization.png"
    annotated_image.save(output_path)

    # 7. Display results
    print("\nOCR DETECTION RESULTS\n")

    for index, item in enumerate(results, start=1):
        print(f"{index:02d}. {item['text']:<20} {item['box']}")

    print(f"\nTotal detected words: {len(results)}")
    print("All bounding-box validations passed!")
    print(f"\nVisualization saved to: {output_path}")


if __name__ == "__main__":
    main()
