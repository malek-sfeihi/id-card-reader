import re
from functools import lru_cache

import easyocr

from lire_carte import SEUIL
from lire_code_barres import lire_numero

IMAGE = "arabic_card.png"
LETTERS = r"[\u0621-\u064A]"
MONTHS = {
    "جانفي": 1, "فيفري": 2, "مارس": 3, "أفريل": 4, "ماي": 5, "جوان": 6,
    "جويلية": 7, "أوت": 8, "سبتمبر": 9, "أكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12,
}
PATTERNS = {
    "number": r"(?<!\d)(\d{8})(?!\d)",
    "last_name": rf"اللقب\W*({LETTERS}[\u0621-\u064A ]*)",
    "first_name": rf"الاسم\W*({LETTERS}[\u0621-\u064A ]*)",
    "birth_date": rf"(\d{{1,2}}\s*{LETTERS}+\s*\d{{4}})",
}


@lru_cache
def get_reader():
    """Load the model only once."""
    return easyocr.Reader(["ar", "en"], gpu=False)


def read_lines(path):
    """Read the card and group words by line, from right to left."""
    words = []
    for box, text, confidence in get_reader().readtext(path):
        x = max(point[0] for point in box)
        y = sum(point[1] for point in box) / 4
        words.append((y, x, text, confidence))

    rows = []
    for word in sorted(words):
        if rows and abs(word[0] - rows[-1][-1][0]) < 25:
            rows[-1].append(word)
        else:
            rows.append([word])

    lines = []
    for row in rows:
        row.sort(key=lambda word: word[1], reverse=True)
        text = " ".join(word[2] for word in row)
        lines.append((text, min(word[3] for word in row)))
    return lines


def clean_name(text):
    """Taa marbuta only ends a word, so a space before it is always an OCR error."""
    return re.sub(r"\s+ة", "ة", text).strip()


def to_iso_date(text):
    """Convert '01 جانفي 2000' to '2000-01-01'. Return None if the date is not valid."""
    day, month, year = re.match(rf"(\d+)\s*({LETTERS}+)\s*(\d+)", text).groups()
    if month not in MONTHS or not 1 <= int(day) <= 31:
        return None
    return f"{year}-{MONTHS[month]:02}-{int(day):02}"


def extract_fields(lines):
    fields = {}
    for name, pattern in PATTERNS.items():
        fields[name] = (None, 0.0)
        for text, confidence in lines:
            match = re.search(pattern, text)
            if match:
                value = match.group(1)
                if name in ("last_name", "first_name"):
                    value = clean_name(value)
                elif name == "birth_date":
                    value = to_iso_date(value)
                fields[name] = (value, confidence)
                break
    return fields


if __name__ == "__main__":
    fields = extract_fields(read_lines(IMAGE))
    for name, (value, confidence) in fields.items():
        status = "OK" if value and confidence >= SEUIL else "TO CHECK"
        print(f"{name}: {value} ({confidence:.0%}) {status}")
    print("Barcode matches:", lire_numero(IMAGE) == fields["number"][0])