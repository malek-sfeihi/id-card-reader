from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

# Measured on the sample card: OCR reads 4/4 fields at 23 and only 1/4 at 9.
MIN_SHARPNESS = 30


def sharpness_score(path):
    """Higher means sharper. Contrast is normalized so dark photos stay comparable."""
    image = Image.open(path).convert("L")
    height = round(image.height * 1000 / image.width)
    gray = np.array(image.resize((1000, height)))
    gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    return cv2.Laplacian(gray, cv2.CV_64F).var()


def is_blurry(path):
    return sharpness_score(path) < MIN_SHARPNESS


def main():
    from evaluate import EXPECTED, FOLDER
    from lire_carte import extraire_champs, lire_lignes

    print("| Image | Sharpness | Correct fields |")
    print("|---|---|---|")

    def report(name, path):
        fields = extraire_champs(lire_lignes(str(path)))
        correct = sum(fields[f][0] == value for f, value in EXPECTED.items())
        print(f"| {name} | {sharpness_score(path):.0f} | {correct}/{len(EXPECTED)} |")

    for name in ["clean", "tilted", "dark", "low_resolution"]:
        report(name, FOLDER / f"{name}.png")

    card = Image.open(FOLDER / "clean.png")
    for radius in [1, 1.5, 2, 2.5, 3, 4]:
        path = Path(FOLDER) / f"blur_{radius}.png"
        card.filter(ImageFilter.GaussianBlur(radius)).save(path)
        report(f"blur {radius}", path)


if __name__ == "__main__":
    main()