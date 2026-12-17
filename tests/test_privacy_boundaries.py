"""
Boundary and overlap tests for SafeCopy privacy detection.

Validates that sensitive-field suggestions have accurate bounding
boxes and do not unnecessarily overlap neighbouring fields.
"""

from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.privacy_rules import detect_sensitive_fields


def make_line(text: str, y: int = 100, start_x: int = 100) -> list[dict]:
    """Generate synthetic OCR records for one visual line."""

    records = []
    x = start_x

    for token in text.split():
        width = max(14, len(token) * 12)

        records.append({
            "text": token,
            "box": [x, y, x + width, y + 32]
        })

        x += width + 10

    return records


def merge_boxes(records: list[dict]) -> list[int]:
    """Calculate the bounding rectangle enclosing multiple OCR records."""

    if not records:
        raise ValueError("Cannot merge an empty list of records.")

    return [
        min(item["box"][0] for item in records),
        min(item["box"][1] for item in records),
        max(item["box"][2] for item in records),
        max(item["box"][3] for item in records)
    ]


def find_fields(results: list[dict], field_type: str) -> list[dict]:
    """Return suggestions belonging to a particular field category."""

    return [
        item for item in results
        if item["field_type"] == field_type
    ]


def boxes_overlap(box_a: list[int], box_b: list[int]) -> bool:
    """Determine whether two exclusive-coordinate boxes overlap."""

    return not (
        box_a[2] <= box_b[0]
        or box_b[2] <= box_a[0]
        or box_a[3] <= box_b[1]
        or box_b[3] <= box_a[1]
    )


class TestInlineAddressBoundaries(unittest.TestCase):
    """Test address boundaries when other fields share the same line."""

    def test_address_stops_before_phone_and_email(self):

        records = make_line(
            "Address: 12 Sample Road Phone: 9876543210 "
            "Email: asha@example.com"
        )

        expected_address = merge_boxes(records[1:4])
        expected_phone = records[5]["box"]
        expected_email = records[7]["box"]

        results = detect_sensitive_fields(records)

        address = find_fields(results, "address")
        phone = find_fields(results, "phone")
        email = find_fields(results, "email")

        self.assertEqual(len(address), 1)
        self.assertEqual(len(phone), 1)
        self.assertEqual(len(email), 1)

        self.assertEqual(address[0]["box"], expected_address)
        self.assertEqual(phone[0]["box"], expected_phone)
        self.assertEqual(email[0]["box"], expected_email)

        self.assertFalse(boxes_overlap(address[0]["box"], phone[0]["box"]))
        self.assertFalse(boxes_overlap(address[0]["box"], email[0]["box"]))

    def test_address_stops_before_dob(self):

        records = make_line(
            "Address: 12 Sample Road DOB: 12/05/2004"
        )

        expected_address = merge_boxes(records[1:4])
        expected_dob = records[-1]["box"]

        results = detect_sensitive_fields(records)

        address = find_fields(results, "address")
        dob = find_fields(results, "dob")

        self.assertEqual(len(address), 1)
        self.assertEqual(len(dob), 1)

        self.assertEqual(address[0]["box"], expected_address)
        self.assertEqual(dob[0]["box"], expected_dob)

        self.assertFalse(
            boxes_overlap(address[0]["box"], dob[0]["box"])
        )


class TestMultilineAddressBoundaries(unittest.TestCase):
    """Test multiline address collection and stopping conditions."""

    def test_multiline_address_stops_before_phone(self):

        label_line = make_line("Address:", y=100)
        address_line_one = make_line("Flat 402 Building A", y=150)
        address_line_two = make_line("Sample Road New Delhi 110085", y=200)
        phone_line = make_line("Phone: 9876543210", y=250)

        records = (
            label_line
            + address_line_one
            + address_line_two
            + phone_line
        )

        expected_address = merge_boxes(
            address_line_one + address_line_two
        )

        expected_phone = phone_line[1]["box"]

        results = detect_sensitive_fields(records)

        address = find_fields(results, "address")
        phone = find_fields(results, "phone")

        self.assertEqual(len(address), 1)
        self.assertEqual(len(phone), 1)

        self.assertEqual(address[0]["box"], expected_address)
        self.assertEqual(phone[0]["box"], expected_phone)

        self.assertFalse(
            boxes_overlap(address[0]["box"], phone[0]["box"])
        )

    def test_multiline_address_stops_before_email(self):

        label_line = make_line("Permanent Address:", y=100)
        address_line_one = make_line("12 Sample Road", y=150)
        address_line_two = make_line("New Delhi 110085", y=200)
        email_line = make_line("Email: asha@example.com", y=250)

        records = (
            label_line
            + address_line_one
            + address_line_two
            + email_line
        )

        expected_address = merge_boxes(
            address_line_one + address_line_two
        )

        expected_email = email_line[1]["box"]

        results = detect_sensitive_fields(records)

        address = find_fields(results, "address")
        email = find_fields(results, "email")

        self.assertEqual(len(address), 1)
        self.assertEqual(len(email), 1)

        self.assertEqual(address[0]["box"], expected_address)
        self.assertEqual(email[0]["box"], expected_email)

        self.assertFalse(
            boxes_overlap(address[0]["box"], email[0]["box"])
        )


class TestDetectionOverlap(unittest.TestCase):
    """Test independent sensitive-field detections and duplicate handling."""

    def test_aadhaar_is_not_detected_as_phone(self):

        records = make_line("Aadhaar: 2345 6789 0123")

        results = detect_sensitive_fields(records)

        self.assertEqual(len(find_fields(results, "aadhaar")), 1)
        self.assertEqual(find_fields(results, "phone"), [])

    def test_independent_phone_and_email_boxes(self):

        phone_line = make_line("Phone: 9876543210", y=100)
        email_line = make_line("Email: asha@example.com", y=200)

        results = detect_sensitive_fields(phone_line + email_line)

        phone = find_fields(results, "phone")
        email = find_fields(results, "email")

        self.assertEqual(len(phone), 1)
        self.assertEqual(len(email), 1)

        self.assertFalse(
            boxes_overlap(phone[0]["box"], email[0]["box"])
        )

    def test_field_ids_are_unique(self):

        records = (
            make_line("Aadhaar: 2345 6789 0123", y=100)
            + make_line("Phone: 9876543210", y=200)
            + make_line("Email: asha@example.com", y=300)
        )

        results = detect_sensitive_fields(records)

        field_ids = [
            item["field_id"] for item in results
        ]

        self.assertEqual(len(field_ids), len(set(field_ids)))

    def test_field_ids_follow_contract(self):

        records = make_line(
            "Aadhaar: 2345 6789 0123"
        )

        results = detect_sensitive_fields(records)

        for item in results:
            self.assertEqual(
                set(item.keys()),
                {"field_id", "field_type", "box"}
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)