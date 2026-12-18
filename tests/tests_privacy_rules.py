"""Test sensitive-field detection using synthetic document data."""


from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from processing.ocr import extract_text
from processing.privacy_rules import detect_sensitive_fields

def main() -> None:
    """Run OCR and verify suggested sensitive fields."""

from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

image = Image.new("RGB", (1600, 700), "white")
draw = ImageDraw.Draw(image)

font_path = Path(r"C:\Windows\Fonts\arial.ttf")
font = ImageFont.truetype(str(font_path), 48)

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

buffer = BytesIO()
image.save(buffer, format="PNG")

ocr_data = extract_text(buffer.getvalue())

suggestions = detect_sensitive_fields(ocr_data)

print("\nSENSITIVE FIELD SUGGESTIONS\n")

for field in suggestions:
    print(field)

detected_types = {
field["field_type"] for field in suggestions
}

expected_types = {"dob", "phone", "address"}

assert detected_types == expected_types
assert len(suggestions) == 3

print("\nAll privacy-rule tests passed!")

if __name__ == "__main__":
    main()