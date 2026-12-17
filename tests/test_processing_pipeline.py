"""
End-to-end integration test for SafeCopy M2 processing.

Tests OCR extraction, sensitive-field detection, simulated user
selection, permanent masking and recipient-specific watermarking.
"""

from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont, ImageChops, PngImagePlugin


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.ocr import extract_text
from processing.privacy_rules import detect_sensitive_fields
from processing.masking import mask_document
from processing.watermark import add_watermark


SELECTED_TYPES = {"dob", "phone", "address"}

RECIPIENT_NAME = "Asha Realty"
PURPOSE = "PG Verification"
COPY_ID = "SC-DEMO-001"

PREVIEW_PATH = PROJECT_ROOT / "processing_pipeline_preview.png"


class TestProcessingPipeline(unittest.TestCase):
    """Validate the complete M2 processing pipeline."""

    def setUp(self):
        """Create a synthetic document entirely in memory."""

        image = Image.new("RGB", (1600, 800), "white")
        draw = ImageDraw.Draw(image)

        font_path = Path(r"C:\Windows\Fonts\arial.ttf")

        if not font_path.exists():
            raise FileNotFoundError("Arial font was not found.")

        font = ImageFont.truetype(str(font_path), 48)

        lines = [
            "SAFE COPY PROCESSING PIPELINE",
            "Name: Asha Sharma",
            "DOB: 12/05/2004",
            "Phone: 9876543210",
            "Address: 12 Sample Road New Delhi",
            "Email: asha.sharma@example.com"
        ]

        for index, line in enumerate(lines):
            draw.text(
                (100, 60 + index * 110),
                line,
                fill="black",
                font=font
            )

        metadata = PngImagePlugin.PngInfo()
        metadata.add_text(
            "synthetic_source_note",
            "Synthetic test document"
        )

        buffer = BytesIO()

        image.save(
            buffer,
            format="PNG",
            pnginfo=metadata
        )

        self.original_image = image
        self.image_bytes = buffer.getvalue()

        self.ocr_data = []
        self.suggestions = []
        self.selected_fields = []
        self.masked_png = b""
        self.final_png = b""

    def test_complete_processing_pipeline(self):

        self.subTest(stage="OCR extraction")

        self.ocr_data = extract_text(self.image_bytes)

        self.assertTrue(self.ocr_data)
        self.assertTrue(
            all(
                set(item.keys()) == {"text", "box"}
                for item in self.ocr_data
            )
        )

        print(f"\nOCR extracted {len(self.ocr_data)} word regions.")

        self.subTest(stage="Sensitive field detection")

        self.suggestions = detect_sensitive_fields(
            self.ocr_data
        )

        detected_types = {
            item["field_type"]
            for item in self.suggestions
        }

        self.assertTrue(
            SELECTED_TYPES.issubset(detected_types),
            f"Missing detections: {SELECTED_TYPES - detected_types}"
        )

        print(f"Detected fields: {sorted(detected_types)}")

        self.subTest(stage="Simulated user selection")

        self.selected_fields = [
            item
            for item in self.suggestions
            if item["field_type"] in SELECTED_TYPES
        ]

        selected_types = {
            item["field_type"]
            for item in self.selected_fields
        }

        self.assertEqual(selected_types, SELECTED_TYPES)
        self.assertEqual(len(self.selected_fields), 3)

        self.assertFalse(
            any(
                item["field_type"] == "manual"
                for item in self.suggestions
            )
        )

        print(f"User selected: {sorted(selected_types)}")

        self.subTest(stage="Permanent masking")

        self.masked_png = mask_document(
            self.image_bytes,
            self.selected_fields
        )

        masked_image_file = Image.open(
             BytesIO(self.masked_png)
        )

        self.assertEqual(masked_image_file.format, "PNG")

        masked_image = masked_image_file.convert("RGB")

        self.assertEqual(masked_image.mode, "RGB")
        self.assertEqual(
            masked_image.size,
            self.original_image.size
            )
        
        for field in self.selected_fields:

            left, top, right, bottom = field["box"]

            region = masked_image.crop(
                (left, top, right, bottom)
            )

            self.assertEqual(
                region.getextrema(),
                ((0, 0), (0, 0), (0, 0)),
                f"Field {field['field_type']} was not fully masked."
            )

        print("All three selected regions are permanently masked.")

        self.subTest(stage="Unselected information preservation")

        original_image = self.original_image.convert("RGB")

        for item in self.ocr_data:

            if item["text"].lower() != "asha":
                continue

            left, top, right, bottom = item["box"]

            original_region = original_image.crop(
                (left, top, right, bottom)
            )

            masked_region = masked_image.crop(
                (left, top, right, bottom)
            )

            self.assertIsNone(
                ImageChops.difference(
                    original_region,
                    masked_region
                ).getbbox()
            )

            break

        else:
            self.fail("The unselected name was not found by OCR.")

        print("Unselected name remains unchanged.")

        self.subTest(stage="Watermark generation")

        self.final_png = add_watermark(
            self.masked_png,
            RECIPIENT_NAME,
            PURPOSE,
            COPY_ID
        )

        final_image_file = Image.open(
            BytesIO(self.final_png)
        )

        self.assertEqual(final_image_file.format, "PNG")
        self.assertEqual(final_image_file.mode, "RGB")
        self.assertEqual(
            final_image_file.width,
            masked_image.width
        )

        self.assertGreater(
            final_image_file.height,
            masked_image.height
        )

        self.assertNotIn(
            "synthetic_source_note",
            final_image_file.info
        )

        final_image = final_image_file.convert("RGB")

        protected_region = final_image.crop(
            (0, 0, masked_image.width, masked_image.height)
        )

        self.assertIsNone(
            ImageChops.difference(
                masked_image,
                protected_region
            ).getbbox()
        )

        print("Watermark generated successfully.")
        print(f"Recipient: {RECIPIENT_NAME}")
        print(f"Purpose: {PURPOSE}")
        print(f"Copy ID: {COPY_ID}")

        self.subTest(stage="Final PNG export")

        final_image.save(
            PREVIEW_PATH,
            format="PNG"
        )

        self.assertTrue(PREVIEW_PATH.exists())

        print(f"\nFinal PNG saved to: {PREVIEW_PATH}")

        print("\nAll processing pipeline stages passed!")


if __name__ == "__main__":
    unittest.main(verbosity=2)