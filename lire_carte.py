import re
import sys
from functools import lru_cache

import easyocr

from check_quality import is_blurry
from lire_code_barres import lire_numero

IMAGE = "carte_fictive.png"
SEUIL = 0.6  # en dessous, l'agent doit vérifier

CHAMPS = {
    "numero": r"Num\w*\W*(\d{8})",
    "nom": r"\bNom\W+(\w+)",
    "prenom": r"Pr\wnom\W+(\w+)",
    "date_naissance": r"(\d{2}/\d{2}/\d{4})",
}


@lru_cache
def obtenir_lecteur():
    """Charge le modèle une seule fois."""
    return easyocr.Reader(["fr"], gpu=False)


def lire_lignes(chemin):
    """Lit la carte et regroupe les mots qui sont sur la même ligne."""
    lecteur = obtenir_lecteur()
    mots = []
    for boite, texte, confiance in lecteur.readtext(chemin):
        x = min(point[0] for point in boite)
        y = sum(point[1] for point in boite) / 4
        mots.append((y, x, texte, confiance))

    lignes = []
    for mot in sorted(mots):
        if lignes and abs(mot[0] - lignes[-1][-1][0]) < 25:
            lignes[-1].append(mot)
        else:
            lignes.append([mot])

    resultat = []
    for ligne in lignes:
        ligne.sort(key=lambda mot: mot[1])
        texte = " ".join(mot[2] for mot in ligne)
        resultat.append((texte, min(mot[3] for mot in ligne)))
    return resultat


def extraire_champs(lignes):
    """Cherche chaque champ dans le texte lu, avec son score de confiance."""
    fiche = {}
    for champ, motif in CHAMPS.items():
        fiche[champ] = (None, 0.0)
        for texte, confiance in lignes:
            trouve = re.search(motif, texte)
            if trouve:
                fiche[champ] = (trouve.group(1), confiance)
                break
    return fiche


def main():
    chemin = sys.argv[1] if len(sys.argv) > 1 else IMAGE
    if is_blurry(chemin):
        print("Photo trop floue : merci de la reprendre.")
        return

    fiche = extraire_champs(lire_lignes(chemin))
    for champ, (valeur, confiance) in fiche.items():
        etat = "OK" if valeur and confiance >= SEUIL else "A VERIFIER"
        print(f"{champ} : {valeur} ({confiance:.0%}) {etat}")
    print("Code-barres identique :", lire_numero(chemin) == fiche["numero"][0])


if __name__ == "__main__":
    main()