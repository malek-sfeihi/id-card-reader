import re
from datetime import date

import numpy as np
import zxingcpp
from PIL import Image

from creer_carte import NUMERO
from detect_card import find_card, read_upright
from lire_carte import SEUIL
from read_arabic import clean_name, get_reader

# Real cards write months without hamza, so keys have none either.
MONTHS = {
    "جانفي": 1, "فيفري": 2, "مارس": 3, "افريل": 4, "ماي": 5, "جوان": 6,
    "جويلية": 7, "اوت": 8, "سبتمبر": 9, "اكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12,
}
GOVERNORATES = [
    "تونس", "أريانة", "بن عروس", "منوبة", "نابل", "زغوان", "بنزرت", "باجة",
    "جندوبة", "الكاف", "سليانة", "سوسة", "المنستير", "المهدية", "صفاقس",
    "القيروان", "القصرين", "سيدي بوزيد", "قابس", "مدنين", "تطاوين", "قفصة",
    "توزر", "قبلي",
]
# field: (left, top, right, bottom) on the straightened 1000 x 630 card
FRONT_ZONES = {
    "number": (380, 170, 750, 250),
    "last_name": (300, 272, 755, 334),
    "first_name": (300, 337, 755, 399),
    "birth_date": (300, 467, 755, 529),
    "birth_place": (300, 532, 755, 594),
}
BACK_ZONES = {
    "profession": (300, 157, 755, 219),
    "address": (300, 222, 755, 349),
    "issue_date": (300, 352, 755, 414),
}


def to_iso_date(text):
    text = re.sub("[أإآ]", "ا", text)
    year = re.search(r"\d{4}", text)
    day = re.search(r"(?<!\d)\d{1,2}(?!\d)", text)
    month = next((number for name, number in MONTHS.items() if name in text), None)
    if not (year and day and month):
        return None
    try:
        return date(int(year.group()), month, int(day.group())).isoformat()
    except ValueError:
        return None


def fix_places(text):
    """Restore known place names when OCR adds spaces or drops a hamza."""
    for place in GOVERNORATES:
        letters = [re.sub("[اأإآ]", "[اأإآ]", c) for c in place.replace(" ", "")]
        pattern = r"(?<!\w)" + r"\s*".join(letters) + r"(?!\w)"
        text = re.sub(pattern, place, text)
    return text


def needs_check(name, value, confidence):
    """Tell whether the agent must confirm this field."""
    if not value or confidence < SEUIL:
        return True
    # OCR often drops the hamza, so a name starting with a bare alif is doubtful.
    is_name = name in ("last_name", "first_name")
    return is_name and re.search(r"(?:^|\s)ا(?!ل)", value) is not None


def read_barcode(photo, card):
    """Try the original photo first, then the straightened card."""
    large = card.resize((card.width * 2, card.height * 2))
    for image in (photo, card, large):
        for result in zxingcpp.read_barcodes(np.array(image.convert("L"))):
            if re.fullmatch(r"\d{8}", result.text):
                return result.text
    return None


def read_zone(card, name, box):
    crop = card.crop(box)
    crop = crop.resize((crop.width * 2, crop.height * 2))
    options = {"allowlist": "0123456789"} if name == "number" else {}
    words = get_reader().readtext(np.array(crop), **options)
    if not words:
        return None, 0.0

    confidence = float(min(word[2] for word in words))
    if name == "number":
        words.sort(key=lambda word: word[0][0][0])
        text = "".join(word[1] for word in words)
        return (text if re.fullmatch(r"\d{8}", text) else None), confidence

    # Top line first, then right to left.
    words.sort(key=lambda word: (round(word[0][0][1] / 100), -word[0][1][0]))
    text = clean_name(" ".join(word[1] for word in words))
    if name.endswith("date"):
        return to_iso_date(text), confidence
    if name in ("birth_place", "address"):
        text = fix_places(text)
    return text, confidence


def read_side(photo, zones):
    """Straighten one side of the card and read its zones."""
    card = find_card(photo) or photo.convert("RGB").resize((1000, 630))

    def read(path):
        image = Image.open(path).convert("RGB")
        return {name: read_zone(image, name, box) for name, box in zones.items()}

    return read_upright(card, read)


def main():
    expected = {
        "number": NUMERO,
        "last_name": "مثال",
        "first_name": "أميرة",
        "birth_date": "2000-04-01",
        "birth_place": "تونس",
        "profession": "مهندسة",
        "address": "1 نهج المثال تونس",
        "issue_date": "2020-05-10",
    }
    print("| Side | Angle | Correct fields | Unflagged errors | Barcode |")
    print("|---|---|---|---|---|")
    details = []
    for side, zones in (("front", FRONT_ZONES), ("back", BACK_ZONES)):
        specimen = Image.open(f"specimen_{side}.png").convert("RGBA").resize((700, 441))
        for angle in (0, 30, 90, 180):
            turned = specimen.rotate(angle, expand=True)
            scene = Image.new("RGB", (1200, 900), "#5b4636")
            position = ((1200 - turned.width) // 2, (900 - turned.height) // 2)
            scene.paste(turned, position, turned)

            card, fields = read_side(scene, zones)
            wrong = {n: v for n, v in fields.items() if v[0] != expected[n]}
            unflagged = sum(not needs_check(n, *v) for n, v in wrong.items())
            code = "-"
            if side == "back":
                code = "yes" if read_barcode(scene, card) == NUMERO else "no"
            correct = f"{len(fields) - len(wrong)}/{len(fields)}"
            print(f"| {side} | {angle} | {correct} | {unflagged} | {code} |")
            for name, (value, confidence) in wrong.items():
                details.append(f"{side} {angle}: {name} = {value} ({confidence:.0%})")
    print("\n".join(["", "Wrong fields:", *details]))


if __name__ == "__main__":
    main()