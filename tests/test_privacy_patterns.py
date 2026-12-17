"""Test individual sensitive-field detection patterns."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.privacy_rules import detect_sensitive_fields


def main() -> None:
    """Verify Aadhaar, PAN, email and false-positive handling."""

    ocr_data = [
        {"text": "Aadhaar:", "box": [50, 100, 180, 130]},
        {"text": "1234", "box": [200, 100, 260, 130]},
        {"text": "5678", "box": [270, 100, 330, 130]},
        {"text": "9012", "box": [340, 100, 400, 130]},

        {"text": "PAN:", "box": [50, 200, 150, 230]},
        {"text": "ABCPX1234F", "box": [170, 200, 420, 230]},

        {"text": "Email:", "box": [50, 300, 150, 330]},
        {"text": "asha@example.com", "box": [170, 300, 490, 330]},
    ]

    suggestions = detect_sensitive_fields(ocr_data)

    for suggestion in suggestions:
        print(suggestion)

    detected_types = {
        item["field_type"] for item in suggestions
    }

    expected_types = {"aadhaar", "pan", "email"}

    assert detected_types == expected_types
    assert len(suggestions) == 3

    print("\nAadhaar, PAN and email tests passed!")

    ordinary_text = [
        {"text": "Reference:", "box": [50, 400, 180, 430]},
        {"text": "12345", "box": [190, 400, 280, 430]},
    ]

    assert detect_sensitive_fields(ordinary_text) == []

    print("False-positive test passed!")
    print("\nAll privacy pattern tests passed!")


if __name__ == "__main__":
    main()