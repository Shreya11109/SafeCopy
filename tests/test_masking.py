"""
Unit tests for SafeCopy document masking.

Validates permanent pixel replacement, image flattening,
coordinate boundaries and input validation.
"""

from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, PngImagePlugin


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.masking import mask_document


class TestDocumentMasking(unittest.TestCase):
    """Test document masking and PNG export."""

    def setUp(self):
        self.image = Image.new(
            "RGB",
            (100, 80),
            "white"
        )

        self.buffer = BytesIO()
        self.image.save(self.buffer, format="PNG")

        self.image_bytes = self.buffer.getvalue()

        self.selected_fields = [
            {
                "field_id": "f1",
                "field_type": "phone",
                "box": [10, 20, 30, 40]
            }
        ]

    def decode_output(self, output):
        """Decode the returned PNG bytes."""

        return Image.open(BytesIO(output)).convert("RGB")

    def test_selected_region_is_masked(self):

        output = mask_document(
            self.image_bytes,
            self.selected_fields
        )

        result = self.decode_output(output)

        self.assertEqual(result.getpixel((10, 20)), (0, 0, 0))
        self.assertEqual(result.getpixel((20, 30)), (0, 0, 0))
        self.assertEqual(result.getpixel((29, 39)), (0, 0, 0))

    def test_unselected_region_remains_unchanged(self):

        output = mask_document(
            self.image_bytes,
            self.selected_fields
        )

        result = self.decode_output(output)

        self.assertEqual(result.getpixel((5, 5)), (255, 255, 255))
        self.assertEqual(result.getpixel((35, 35)), (255, 255, 255))
        self.assertEqual(result.getpixel((50, 50)), (255, 255, 255))

    def test_right_and_bottom_are_exclusive(self):

        output = mask_document(
            self.image_bytes,
            self.selected_fields
        )

        result = self.decode_output(output)

        self.assertEqual(result.getpixel((29, 39)), (0, 0, 0))
        self.assertEqual(result.getpixel((30, 40)), (255, 255, 255))

    def test_manual_rectangle_is_supported(self):

        fields = [
            {
                "field_id": "manual-1",
                "field_type": "manual",
                "box": [40, 10, 60, 30]
            }
        ]

        output = mask_document(self.image_bytes, fields)
        result = self.decode_output(output)

        self.assertEqual(result.getpixel((50, 20)), (0, 0, 0))
        self.assertEqual(result.getpixel((35, 20)), (255, 255, 255))

    def test_multiple_regions_are_masked(self):

        fields = [
            {
                "field_id": "f1",
                "field_type": "phone",
                "box": [10, 10, 30, 30]
            },
            {
                "field_id": "f2",
                "field_type": "email",
                "box": [50, 40, 70, 60]
            }
        ]

        output = mask_document(self.image_bytes, fields)
        result = self.decode_output(output)

        self.assertEqual(result.getpixel((15, 15)), (0, 0, 0))
        self.assertEqual(result.getpixel((55, 45)), (0, 0, 0))
        self.assertEqual(result.getpixel((40, 40)), (255, 255, 255))

    def test_empty_selection_returns_flattened_png(self):

        output = mask_document(self.image_bytes, [])

        result = Image.open(BytesIO(output))

        self.assertEqual(result.format, "PNG")
        self.assertEqual(result.size, (100, 80))
        self.assertEqual(result.convert("RGB").getpixel((20, 20)), (255, 255, 255))

    def test_output_metadata_is_removed(self):

        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("sensitive_test", "synthetic metadata")

        source = BytesIO()
        self.image.save(source, format="PNG", pnginfo=metadata)

        output = mask_document(source.getvalue(), [])

        result = Image.open(BytesIO(output))

        self.assertNotIn("sensitive_test", result.info)

    def test_output_is_png(self):

        output = mask_document(
            self.image_bytes,
            self.selected_fields
        )

        result = Image.open(BytesIO(output))

        self.assertEqual(result.format, "PNG")
        self.assertEqual(result.mode, "RGB")

    def test_invalid_image_is_rejected(self):

        with self.assertRaises(ValueError):
            mask_document(b"not an image", [])

    def test_out_of_bounds_rectangle_is_rejected(self):

        fields = [
            {
                "field_id": "f1",
                "field_type": "phone",
                "box": [10, 20, 120, 40]
            }
        ]

        with self.assertRaises(ValueError):
            mask_document(self.image_bytes, fields)

    def test_duplicate_field_ids_are_rejected(self):

        fields = [
            {
                "field_id": "f1",
                "field_type": "phone",
                "box": [10, 10, 30, 30]
            },
            {
                "field_id": "f1",
                "field_type": "email",
                "box": [40, 40, 60, 60]
            }
        ]

        with self.assertRaises(ValueError):
            mask_document(self.image_bytes, fields)

    def test_invalid_field_type_is_rejected(self):

        fields = [
            {
                "field_id": "f1",
                "field_type": "passport",
                "box": [10, 10, 30, 30]
            }
        ]

        with self.assertRaises(ValueError):
            mask_document(self.image_bytes, fields)


if __name__ == "__main__":
    unittest.main(verbosity=2)