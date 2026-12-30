import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont

NUMERO = "01234567"  # numéro inventé


def creer_carte(chemin):
    carte = Image.new("RGB", (1000, 630), "#eef1f7")
    dessin = ImageDraw.Draw(carte)
    titre = ImageFont.truetype("arial.ttf", 44)
    texte = ImageFont.truetype("arial.ttf", 34)

    dessin.text((40, 35), "CARTE FICTIVE - SPECIMEN", font=titre, fill="#b00020")
    lignes = [
        f"Numero : {NUMERO}",
        "Nom : EXEMPLE",
        "Prenom : Amira",
        "Date de naissance : 01/01/2000",
    ]
    for i, ligne in enumerate(lignes):
        dessin.text((40, 140 + i * 60), ligne, font=texte, fill="black")

    code = barcode.get("code128", NUMERO, writer=ImageWriter())
    image_code = code.render({"write_text": False, "module_height": 12})
    carte.paste(image_code.convert("RGB"), (40, 420))
    carte.save(chemin)


if __name__ == "__main__":
    creer_carte("carte_fictive.png")
    print("Carte creee : carte_fictive.png")