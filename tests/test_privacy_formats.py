"""
Format coverage tests for SafeCopy sensitive-field detection.

Tests formatting variations, OCR token separation,
multiline addresses and invalid input patterns.
"""

from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.privacy_rules import detect_sensitive_fields


def make_line(text: str, y: int = 100, start_x: int = 100) -> list[dict]:
    """Generate synthetic OCR records for a single visual line."""

    records = []
    x = start_x

    for token in text.split():
        width = max(14, len(token) * 12)

        records.append(
            {
                "text": token,
                "box": [x, y, x + width, y + 32]
            }
        )

        x += width + 10

    return records


def make_labeled_line(
    label: str,
    value: str,
    y: int = 100
) -> tuple[list[dict], list[int]]:
    """Generate OCR records and the expected value bounding box."""

    label_count = len(label.split())
    records = make_line(f"{label} {value}", y=y)

    value_records = records[label_count:]

    if not value_records:
        raise ValueError("The test value must not be empty.")

    expected_box = [
        min(item["box"][0] for item in value_records),
        min(item["box"][1] for item in value_records),
        max(item["box"][2] for item in value_records),
        max(item["box"][3] for item in value_records)
    ]

    return records, expected_box


def merge_boxes(records: list[dict]) -> list[int]:
    """Calculate the bounding box enclosing multiple OCR records."""

    return [
        min(item["box"][0] for item in records),
        min(item["box"][1] for item in records),
        max(item["box"][2] for item in records),
        max(item["box"][3] for item in records)
    ]


class TestAadhaarFormats(unittest.TestCase):
    """Test Aadhaar number formatting variations."""

    def test_aadhaar_formats(self):

        cases = [
            ("Contiguous", "Aadhaar:", "234567890123"),
            ("Space separated", "Aadhaar:", "2345 6789 0123"),
            ("Hyphen separated", "Aadhaar:", "2345-6789-0123"),
            ("Masked Aadhaar", "Aadhaar:", "XXXX XXXX 0123"),
            ("Masked with hyphens", "Aadhaar:", "XXXX-XXXX-0123"),
        ]

        for name, label, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "aadhaar"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)


class TestPANFormats(unittest.TestCase):
    """Test PAN number formatting variations."""

    def test_pan_formats(self):

        cases = [
            ("Uppercase", "PAN:", "ABCPX1234F"),
            ("Lowercase", "PAN:", "abcpx1234f"),
            ("Separated components", "PAN:", "ABCPX 1234 F"),
            ("Split alphabetic components", "PAN:", "ABC PX 1234 F"),
        ]

        for name, label, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "pan"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)


class TestPhoneFormats(unittest.TestCase):
    """Test Indian mobile and landline number variations."""

    def test_phone_formats(self):

        cases = [
            ("Ten digit mobile", "Phone:", "9876543210"),
            ("Country code spaced", "Mobile:", "+91 9876543210"),
            ("Country code hyphenated", "Mobile:", "+91-98765-43210"),
            ("Leading zero", "Phone:", "09876543210"),
            ("International access prefix", "Contact:", "0091 9876543210"),
            ("Parenthesized number", "Mobile:", "+91 (98765) 43210"),
            ("Landline with STD code", "Telephone:", "011-23456789"),
            ("Alternate STD code", "Telephone:", "022-23456789"),
            ("International landline", "Tel:", "+91 11 23456789"),
        ]

        for name, label, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "phone"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)


class TestDOBFormats(unittest.TestCase):
    """Test date-of-birth formatting variations."""

    def test_dob_formats(self):

        cases = [
            ("Slash separated", "DOB:", "12/05/2004"),
            ("Hyphen separated", "DOB:", "12-05-2004"),
            ("Dot separated", "DOB:", "12.05.2004"),
            ("ISO format", "DOB:", "2004-05-12"),
            ("Compact format", "DOB:", "12052004"),
            ("Month in words", "DOB:", "12 May 2004"),
            ("Uppercase month", "DOB:", "12 MAY 2004"),
            ("Month first", "DOB:", "May 12, 2004"),
            ("Ordinal date", "DOB:", "12th May 2004"),
            ("Two digit year", "DOB:", "12/05/04"),
            ("Year of birth", "Year of Birth:", "2004"),
            ("Full date label", "Date of Birth:", "12/05/2004"),
            ("Abbreviated label", "D.O.B.:", "12/05/2004"),
            ("Birth date label", "Birth Date:", "12/05/2004"),
        ]

        for name, label, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "dob"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)


class TestEmailFormats(unittest.TestCase):
    """Test email address formatting variations."""

    def test_email_formats(self):

        cases = [
            ("Standard", "asha@gmail.com"),
            ("First and last name", "asha.sharma@gmail.com"),
            ("Underscore", "asha_sharma@gmail.com"),
            ("Hyphen", "asha-sharma@gmail.com"),
            ("Plus addressing", "asha+college@gmail.com"),
            ("Subdomain", "asha@dept.example.co.in"),
            ("Uppercase", "ASHA@EXAMPLE.COM"),
            ("OCR separated punctuation", "asha @ example . com"),
        ]

        for name, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line("Email:", value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "email"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)


class TestAddressFormats(unittest.TestCase):
    """Test address labels and address layouts."""

    def test_address_labels(self):

        cases = [
            ("Standard", "Address:", "12 Sample Road"),
            ("Permanent", "Permanent Address:", "12 Sample Road"),
            ("Residential", "Residential Address:", "12 Sample Road"),
            ("Present", "Present Address:", "12 Sample Road"),
            ("Current", "Current Address:", "12 Sample Road"),
            ("Postal", "Postal Address:", "12 Sample Road"),
            ("Correspondence", "Correspondence Address:", "12 Sample Road"),
        ]

        for name, label, value in cases:

            with self.subTest(format=name):

                records, expected_box = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == "address"
                ]

                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["box"], expected_box)

    def test_multiline_address(self):

        label_line = make_line("Address:", y=100)
        address_line_one = make_line("Flat 402 Building A", y=150)
        address_line_two = make_line("Sample Road New Delhi 110085", y=200)
        dob_line = make_line("DOB: 12/05/2004", y=300)

        records = (
            label_line
            + address_line_one
            + address_line_two
            + dob_line
        )

        expected_address_box = merge_boxes(
            address_line_one + address_line_two
        )

        results = detect_sensitive_fields(records)

        address_matches = [
            item for item in results
            if item["field_type"] == "address"
        ]

        dob_matches = [
            item for item in results
            if item["field_type"] == "dob"
        ]

        self.assertEqual(len(address_matches), 1)
        self.assertEqual(len(dob_matches), 1)

        self.assertEqual(
            address_matches[0]["box"],
            expected_address_box
        )

        self.assertEqual(
            dob_matches[0]["box"],
            merge_boxes(dob_line[1:])
        )


class TestInvalidPatterns(unittest.TestCase):
    """Test malformed and invalid sensitive-field values."""

    def test_invalid_values(self):

        cases = [
            ("Invalid Aadhaar length", "Aadhaar:", "23456789012", "aadhaar"),
            ("Invalid PAN structure", "PAN:", "ABCDX1234F", "pan"),
            ("Invalid mobile prefix", "Phone:", "1234567890", "phone"),
            ("Invalid calendar date", "DOB:", "31/02/2004", "dob"),
            ("Invalid email domain", "Email:", "asha@localhost", "email"),
        ]

        for name, label, value, field_type in cases:

            with self.subTest(format=name):

                records, _ = make_labeled_line(label, value)

                results = detect_sensitive_fields(records)

                matches = [
                    item for item in results
                    if item["field_type"] == field_type
                ]

                self.assertEqual(matches, [])

    def test_address_without_value(self):

        records = make_line("Address:")

        results = detect_sensitive_fields(records)

        self.assertFalse(
            any(item["field_type"] == "address" for item in results)
        )

    def test_manual_is_never_generated(self):

        records = make_line("Aadhaar: 2345 6789 0123")

        results = detect_sensitive_fields(records)

        self.assertNotIn(
            "manual",
            {item["field_type"] for item in results}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)