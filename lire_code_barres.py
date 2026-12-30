import numpy as np
import zxingcpp
from PIL import Image


def lire_numero(chemin):
    image = np.array(Image.open(chemin).convert("L"))
    for resultat in zxingcpp.read_barcodes(image):
        if resultat.text.isdigit() and len(resultat.text) == 8:
            return resultat.text
    return None


if __name__ == "__main__":
    print("Numero lu :", lire_numero("carte_fictive.png"))