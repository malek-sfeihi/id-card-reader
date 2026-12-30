from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from creer_carte import NUMERO, creer_carte
from lire_carte import SEUIL, extraire_champs, lire_lignes
from lire_code_barres import lire_numero

FOLDER = Path("test_images")
EXPECTED = {
    "numero": NUMERO,
    "nom": "EXEMPLE",
    "prenom": "Amira",
    "date_naissance": "01/01/2000",
}


def low_resolution(card):
    small = card.resize((card.width // 3, card.height // 3))
    return small.resize(card.size)


CONDITIONS = {
    "clean": lambda card: card,
    "tilted": lambda card: card.rotate(6, expand=True, fillcolor="white"),
    "blurry": lambda card: card.filter(ImageFilter.GaussianBlur(3)),
    "dark": lambda card: ImageEnhance.Brightness(card).enhance(0.35),
    "low resolution": low_resolution,
}


def main():
    FOLDER.mkdir(exist_ok=True)
    original = FOLDER / "original.png"
    creer_carte(original)
    card = Image.open(original).convert("RGB")

    print("| Condition | Correct fields | Unflagged errors | Barcode |")
    print("|---|---|---|---|")
    for name, degrade in CONDITIONS.items():
        path = str(FOLDER / f"{name.replace(' ', '_')}.png")
        degrade(card).save(path)
        fields = extraire_champs(lire_lignes(path))

        correct = 0
        unflagged = 0
        for field, expected in EXPECTED.items():
            value, confidence = fields[field]
            if value == expected:
                correct += 1
            elif value and confidence >= SEUIL:
                unflagged += 1
        barcode = "yes" if lire_numero(path) == NUMERO else "no"
        print(f"| {name} | {correct}/{len(EXPECTED)} | {unflagged} | {barcode} |")


if __name__ == "__main__":
    main()