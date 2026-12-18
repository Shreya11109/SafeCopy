"""
Sensitive-field detection module for SafeCopy.

Identifies potentially confidential values in OCR output and maps
suggestions to bounding boxes in the original normalized image.

Contract:
    detect_sensitive_fields(ocr_data) -> list[SuggestedField]
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Literal, TypedDict


FieldType = Literal["aadhaar", "pan", "phone", "dob", "email", "address", "manual"]


class OCRWord(TypedDict):
    text: str
    box: list[int]


class SuggestedField(TypedDict):
    field_id: str
    field_type: FieldType
    box: list[int]


class OCRLine(TypedDict):
    top: int
    bottom: int
    tokens: list[OCRWord]


AADHAAR = re.compile(r"(?<![A-Z0-9])(?:\d[ -]?){11}\d(?!\d)", re.I)
MASKED_AADHAAR = re.compile(r"(?<![A-Z0-9])(?:X{4}[ -]?){2}\d{4}(?![A-Z0-9])", re.I)

PAN = re.compile(
    r"(?<![A-Z0-9])[A-Z]\s*[A-Z]\s*[A-Z]\s*[ABCFGHJLPT]\s*[A-Z]"
    r"\s*\d\s*\d\s*\d\s*\d\s*[A-Z](?![A-Z0-9])",
    re.I
)

PHONE_CANDIDATE = re.compile(r"(?<!\d)(?:\+|00)?\d(?:[\s().-]*\d){8,13}(?!\d)")

PHONE_LABEL = re.compile(
    r"(?<!\w)(?:phone|mobile|contact|telephone|tel|landline)(?!\w)", re.I
)

EMAIL = re.compile(
    r"(?<![\w.+-])[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+\s*@\s*"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\s*\.\s*[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+"
    r"(?![\w-])",
    re.I
)

DOB_LABEL = re.compile(
    r"(?<!\w)(?:d\.?\s*o\.?\s*b\.?|date\s+of\s+birth|birth\s+date|year\s+of\s+birth)(?!\w)",
    re.I
)

YEAR_OF_BIRTH = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")

MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
)

DOB_VALUE = re.compile(
    rf"(?<!\d)(?:\d{{1,2}}[./-]\d{{1,2}}[./-]\d{{2,4}}"
    rf"|\d{{4}}[./-]\d{{1,2}}[./-]\d{{1,2}}|\d{{8}})(?!\d)"
    rf"|(?<![A-Z])(?:\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}\s+\d{{2,4}}"
    rf"|{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?[,]?\s+\d{{2,4}})(?![A-Z])",
    re.I
)

ADDRESS_LABEL = re.compile(
    r"(?<!\w)(?:correspondence\s+address|permanent\s+address|"
    r"residential\s+address|present\s+address|current\s+address|"
    r"postal\s+address|address|residence)(?!\w)",
    re.I
)

FIELD_LABEL = re.compile(
    r"(?<!\w)(?:d\.?\s*o\.?\s*b\.?|date\s+of\s+birth|"
    r"birth\s+date|year\s+of\s+birth|phone|mobile|contact|"
    r"telephone|tel|email|e-mail|pan|aadhaar|aadhar|"
    r"name|gender|sex|nationality)\b",
    re.I
)

NEXT_FIELD_LABEL = re.compile(
    r"^\s*(?:d\.?\s*o\.?\s*b\.?|date\s+of\s+birth|birth\s+date|"
    r"year\s+of\s+birth|phone|mobile|contact|telephone|tel|email|"
    r"e-mail|pan|aadhaar|aadhar|name|gender|sex|nationality)\b",
    re.I
)


def _validate_ocr_data(ocr_data: list[OCRWord]) -> list[OCRWord]:
    """Validate the OCR records and their original-image bounding boxes."""

    if not isinstance(ocr_data, list):
        raise TypeError("ocr_data must be a list.")

    words: list[OCRWord] = []

    for index, item in enumerate(ocr_data):
        if not isinstance(item, dict):
            raise TypeError(f"OCR record {index} must be a dictionary.")

        text, box = item.get("text"), item.get("box")

        if not isinstance(text, str):
            raise TypeError(f"OCR record {index} has invalid text.")

        if not isinstance(box, (list, tuple)) or len(box) != 4:
            raise ValueError(f"OCR record {index} has an invalid bounding box.")

        if any(not isinstance(v, int) or isinstance(v, bool) for v in box):
            raise TypeError(f"OCR record {index} has non-integer coordinates.")

        left, top, right, bottom = box

        if left < 0 or top < 0 or right <= left or bottom <= top:
            raise ValueError(f"OCR record {index} has invalid coordinates.")

        if text.strip():
            words.append({
                "text": text.strip(),
                "box": [left, top, right, bottom]
            })

    return words


def _group_lines(words: list[OCRWord]) -> list[OCRLine]:
    """Group nearby OCR words by vertical position."""

    lines: list[OCRLine] = []

    for word in sorted(
        words,
        key=lambda w: ((w["box"][1] + w["box"][3]) / 2, w["box"][0])
    ):
        _, top, _, bottom = word["box"]
        center, height = (top + bottom) / 2, bottom - top
        match, best = None, float("inf")

        for line in lines:
            line_center = (line["top"] + line["bottom"]) / 2
            tolerance = max(
                5,
                min(height, line["bottom"] - line["top"]) * 0.6
            )
            distance = abs(center - line_center)

            if distance <= tolerance and distance < best:
                match, best = line, distance

        if match is None:
            lines.append({
                "top": top,
                "bottom": bottom,
                "tokens": [word]
            })
        else:
            match["top"] = min(match["top"], top)
            match["bottom"] = max(match["bottom"], bottom)
            match["tokens"].append(word)

    for line in lines:
        line["tokens"].sort(key=lambda w: w["box"][0])

    return sorted(lines, key=lambda line: line["top"])


def _line_text(
    line: OCRLine
) -> tuple[str, list[tuple[int, int, list[int]]]]:
    """Join OCR tokens and preserve the source box for each token span."""

    parts: list[str] = []
    spans: list[tuple[int, int, list[int]]] = []
    position = 0

    for token in line["tokens"]:
        if parts:
            position += 1

        start, end = position, position + len(token["text"])
        parts.append(token["text"])
        spans.append((start, end, token["box"]))
        position = end

    return " ".join(parts), spans


def _box_for_span(
    spans: list[tuple[int, int, list[int]]],
    start: int,
    end: int
) -> list[int] | None:
    """Return the union of OCR boxes overlapping a matched text span."""

    boxes = [
        box
        for left, right, box in spans
        if left < end and right > start
    ]

    if not boxes:
        return None

    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes)
    ]


def _add_matches(
    text: str,
    spans: list[tuple[int, int, list[int]]],
    pattern: re.Pattern,
    field_type: FieldType,
    candidates: list[SuggestedField]
) -> list[tuple[int, int]]:
    """Add pattern matches and return the text spans that matched."""

    found = []

    for match in pattern.finditer(text):
        box = _box_for_span(spans, match.start(), match.end())

        if box is not None:
            candidates.append({
                "field_id": "",
                "field_type": field_type,
                "box": box
            })
            found.append((match.start(), match.end()))

    return found


def _valid_date(value: str) -> bool:
    """Check supported date formats and reject impossible calendar dates."""

    normalized = value.strip().replace(",", "")
    normalized = re.sub(
        r"(\d{1,2})(st|nd|rd|th)\b",
        r"\1",
        normalized,
        flags=re.I
    )
    normalized = re.sub(r"\s+", " ", normalized)

    formats = (
        "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",
        "%d/%m/%y", "%d-%m-%y", "%d.%m.%y",
        "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d",
        "%d%m%Y",
        "%d %B %Y", "%d %b %Y", "%d %B %y", "%d %b %y",
        "%B %d %Y", "%b %d %Y", "%B %d %y", "%b %d %y"
    )

    for fmt in formats:
        try:
            datetime.strptime(normalized, fmt)
            return True
        except ValueError:
            pass

    return False


def _detect_dob(
    text: str,
    spans: list[tuple[int, int, list[int]]],
    candidates: list[SuggestedField]
) -> None:
    """Detect dates or birth years associated with a DOB label."""

    for label in DOB_LABEL.finditer(text):
        start = label.end()
        remainder = text[start:]

        if re.search(r"year\s+of\s+birth", label.group(), re.I):
            match = YEAR_OF_BIRTH.search(remainder)

            if match:
                year = int(match.group())

                if 1900 <= year <= date.today().year:
                    box = _box_for_span(
                        spans,
                        start + match.start(),
                        start + match.end()
                    )

                    if box:
                        candidates.append({
                            "field_id": "",
                            "field_type": "dob",
                            "box": box
                        })

            continue

        for match in DOB_VALUE.finditer(remainder):
            if not _valid_date(match.group()):
                continue

            box = _box_for_span(
                spans,
                start + match.start(),
                start + match.end()
            )

            if box:
                candidates.append({
                    "field_id": "",
                    "field_type": "dob",
                    "box": box
                })

            break


def _detect_phone(
    text: str,
    spans: list[tuple[int, int, list[int]]],
    aadhaar_spans: list[tuple[int, int]],
    candidates: list[SuggestedField]
) -> None:
    """Detect Indian mobile and labelled landline numbers."""

    for match in PHONE_CANDIDATE.finditer(text):
        raw = match.group()
        digits = re.sub(r"\D", "", raw)

        plus_country = raw.lstrip().startswith("+") and digits.startswith("91")
        international = digits.startswith("0091")
        trunk = digits.startswith("0") and len(digits) == 11

        if international:
            national = digits[4:]
        elif plus_country:
            national = digits[2:]
        elif len(digits) == 12 and digits.startswith("91"):
            national = digits[2:]
        elif trunk:
            national = digits[1:]
        else:
            national = digits

        if len(national) != 10:
            continue

        has_label = bool(
            PHONE_LABEL.search(text[max(0, match.start() - 45):match.start()])
        )

        mobile = national[0] in "6789"

        labelled_landline = (
            has_label
            and (trunk or plus_country or international)
            and national[0] in "12345"
        )

        if not (mobile or labelled_landline):
            continue

        if any(
            match.start() < end and match.end() > start
            for start, end in aadhaar_spans
        ):
            continue

        box = _box_for_span(spans, match.start(), match.end())

        if box:
            candidates.append({
                "field_id": "",
                "field_type": "phone",
                "box": box
            })


def _detect_address(
    lines: list[OCRLine],
    candidates: list[SuggestedField]
) -> None:
    """
    Collect inline and multiline address values.

    Excludes the address label and stops collection when
    another recognized field begins.
    """

    content = [_line_text(line) for line in lines]

    for index, (text, spans) in enumerate(content):

        label_match = ADDRESS_LABEL.search(text)

        if label_match is None:
            continue

        label_token_ends = [
            token_end
            for token_start, token_end, _ in spans
            if token_start < label_match.end()
            and token_end > label_match.start()
        ]

        start = max(
            label_token_ends,
            default=label_match.end()
        )

        while start < len(text) and text[start] in " \t:,-;":
            start += 1

        stop_match = FIELD_LABEL.search(text, start)

        end = stop_match.start() if stop_match else len(text)

        selected_boxes = []

        inline_box = _box_for_span(
            spans,
            start,
            end
        )

        if inline_box is not None:
            selected_boxes.append(inline_box)

        previous_bottom = lines[index]["bottom"]
        collected_lines = 1

        for next_index in range(
            index + 1,
            min(len(lines), index + 5)
        ):

            next_line = lines[next_index]
            next_text, next_spans = content[next_index]

            if next_line["top"] - previous_bottom > 48:
                break

            next_field = FIELD_LABEL.search(next_text)

            if next_field is not None:
                if next_field.start() == 0:
                    break

                next_end = next_field.start()

            else:
                next_end = len(next_text)

            next_box = _box_for_span(
                next_spans,
                0,
                next_end
            )

            if next_box is None:
                break

            selected_boxes.append(next_box)

            previous_bottom = next_line["bottom"]
            collected_lines += 1

            if next_field is not None:
                break

            if collected_lines >= 4:
                break

        if not selected_boxes:
            continue

        candidates.append({
            "field_id": "",
            "field_type": "address",
            "box": [
                min(box[0] for box in selected_boxes),
                min(box[1] for box in selected_boxes),
                max(box[2] for box in selected_boxes),
                max(box[3] for box in selected_boxes)
            ]
        })         

def detect_sensitive_fields(ocr_data: list[OCRWord]) -> list[SuggestedField]:
    """
    Identify potentially confidential fields in word-level OCR output.

    Args:
        ocr_data: OCR dictionaries containing text and original-image boxes.

    Returns:
        Suggested dictionaries containing field_id, field_type and box.
        Returns an empty list when no sensitive fields are detected.
    """

    words = _validate_ocr_data(ocr_data)

    if not words:
        return []

    lines = _group_lines(words)
    candidates: list[SuggestedField] = []

    for line in lines:
        text, spans = _line_text(line)
        aadhaar_spans = []

        for match in AADHAAR.finditer(text):
            prefix = text[:match.start()].rstrip()

            if prefix.endswith("+") or prefix.endswith("00"):
                continue

            box = _box_for_span(spans, match.start(), match.end())

            if box:
                candidates.append({
                    "field_id": "",
                    "field_type": "aadhaar",
                    "box": box
                })

                aadhaar_spans.append((match.start(), match.end()))

        aadhaar_spans.extend(
            _add_matches(
                text, spans, MASKED_AADHAAR, "aadhaar", candidates
            )
        )

        _add_matches(text, spans, PAN, "pan", candidates)
        _add_matches(text, spans, EMAIL, "email", candidates)

        _detect_phone(text, spans, aadhaar_spans, candidates)
        _detect_dob(text, spans, candidates)

    _detect_address(lines, candidates)

    unique: list[SuggestedField] = []
    seen: set[tuple[str, tuple[int, ...]]] = set()

    candidates.sort(
        key=lambda item: (
            item["box"][1],
            item["box"][0],
            item["field_type"]
        )
    )

    for candidate in candidates:
        key = (candidate["field_type"], tuple(candidate["box"]))

        if key in seen:
            continue

        seen.add(key)
        candidate["field_id"] = f"f{len(unique) + 1}"
        unique.append(candidate)

    return unique