"""
Unit tests for SafeCopy watermark generation.

Validates footer rendering, image integrity, metadata removal,
input validation and recipient-specific identification.
"""

from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageChops, PngImagePlugin


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.watermark import add_watermark


class TestWatermark(unittest.TestCase):
    """Test watermark generation and output integrity."""

    def setUp(self):
        self.image = Image.new(
            "RGB",
            (400, 250),
            "white"
        )

        draw = ImageDraw.Draw(self.image)

        draw.rectangle(
            (50, 50, 150, 100),
            fill="blue"
        )

        buffer = BytesIO()
        self.image.save(buffer, format="PNG")

        self.image_bytes = buffer.getvalue()

        self.recipient = "Asha Realty"
        self.purpose = "PG Verification"
        self.copy_id = "SC-8F29A1B4"

    def create_watermark(self, **overrides):
        """Generate a watermark using default synthetic values."""

        values = {
            "recipient_name": self.recipient,
            "purpose": self.purpose,
            "copy_id": self.copy_id
        }

        values.update(overrides)

        return add_watermark(
            self.image_bytes,
            **values
        )

    def decode_output(self, output):
        """Decode final PNG bytes."""

        return Image.open(BytesIO(output)).convert("RGB")

    def test_output_is_png(self):

        output = self.create_watermark()

        result = Image.open(BytesIO(output))

        self.assertEqual(result.format, "PNG")
        self.assertEqual(result.mode, "RGB")

    def test_footer_increases_image_height(self):

        output = self.create_watermark()

        result = self.decode_output(output)

        self.assertEqual(result.width, self.image.width)
        self.assertGreater(result.height, self.image.height)

    def test_original_document_pixels_remain_unchanged(self):

        output = self.create_watermark()

        result = self.decode_output(output)

        original_region = self.image.crop(
            (0, 0, self.image.width, self.image.height)
        )

        final_region = result.crop(
            (0, 0, self.image.width, self.image.height)
        )

        self.assertIsNone(
            ImageChops.difference(
                original_region,
                final_region
            ).getbbox()
        )

    def test_footer_contains_rendered_content(self):

        output = self.create_watermark()

        result = self.decode_output(output)

        footer = result.crop(
            (0, self.image.height, result.width, result.height)
        )

        background = Image.new(
            "RGB",
            footer.size,
            (240, 244, 247)
        )

        self.assertIsNotNone(
            ImageChops.difference(
                footer,
                background
            ).getbbox()
        )

    def test_source_metadata_is_removed(self):

        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("synthetic_secret", "test metadata")

        buffer = BytesIO()

        self.image.save(
            buffer,
            format="PNG",
            pnginfo=metadata
        )

        output = add_watermark(
            buffer.getvalue(),
            self.recipient,
            self.purpose,
            self.copy_id
        )

        result = Image.open(BytesIO(output))

        self.assertNotIn(
            "synthetic_secret",
            result.info
        )

    def test_different_recipients_produce_different_outputs(self):

        first = self.create_watermark(
            recipient_name="Asha Realty"
        )

        second = self.create_watermark(
            recipient_name="Sharma PG"
        )

        self.assertNotEqual(first, second)

    def test_copy_id_is_part_of_watermark_input(self):

        first = self.create_watermark(
            copy_id="SC-11111111"
        )

        second = self.create_watermark(
            copy_id="SC-22222222"
        )

        self.assertNotEqual(first, second)

    def test_purpose_is_part_of_watermark_input(self):

        first = self.create_watermark(
            purpose="PG Verification"
        )

        second = self.create_watermark(
            purpose="Internship Verification"
        )

        self.assertNotEqual(first, second)

    def test_long_text_is_supported(self):

        output = self.create_watermark(
            recipient_name="A" * 300,
            purpose="B" * 200
        )

        result = self.decode_output(output)

        self.assertEqual(result.width, self.image.width)
        self.assertGreater(result.height, self.image.height)

    def test_empty_recipient_is_rejected(self):

        with self.assertRaises(ValueError):
            self.create_watermark(recipient_name="   ")

    def test_empty_purpose_is_rejected(self):

        with self.assertRaises(ValueError):
            self.create_watermark(purpose="")

    def test_empty_copy_id_is_rejected(self):

        with self.assertRaises(ValueError):
            self.create_watermark(copy_id="")

    def test_non_string_values_are_rejected(self):

        with self.assertRaises(TypeError):
            self.create_watermark(recipient_name=123)

    def test_invalid_image_is_rejected(self):

        with self.assertRaises(ValueError):
            add_watermark(
                b"invalid image",
                self.recipient,
                self.purpose,
                self.copy_id
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)