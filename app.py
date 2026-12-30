import hashlib
import io
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
from PIL import Image, ImageOps

from check_quality import is_blurry
from lire_carte import SEUIL, extraire_champs, lire_lignes
from lire_code_barres import lire_numero
from read_arabic import extract_fields, read_lines

LABELS = {
    "number": "Numéro de CIN",
    "last_name": "Nom",
    "first_name": "Prénom",
    "birth_date": "Date de naissance (AAAA-MM-JJ)",
}
FRENCH_FIELDS = {
    "number": "numero",
    "last_name": "nom",
    "first_name": "prenom",
    "birth_date": "date_naissance",
}


def load_image(data):
    """Open the photo and apply the phone's rotation."""
    return ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")


def read_french(path):
    raw = extraire_champs(lire_lignes(path))
    fields = {name: raw[key] for name, key in FRENCH_FIELDS.items()}
    date, confidence = fields["birth_date"]
    if date:
        day, month, year = date.split("/")
        fields["birth_date"] = (f"{year}-{month}-{day}", confidence)
    return fields


@st.cache_data(show_spinner="Lecture de la carte...", max_entries=1)
def analyze(data, language):
    """Return None if the photo is blurry, otherwise the fields and the barcode."""
    image = load_image(data)
    with TemporaryDirectory() as folder:
        original = str(Path(folder) / "original.png")
        card = str(Path(folder) / "card.png")
        image.save(original)
        image.resize((1000, round(image.height * 1000 / image.width))).save(card)

        if is_blurry(card):
            return None
        fields = extract_fields(read_lines(card)) if language == "Arabe" else read_french(card)
        return fields, lire_numero(original)


st.set_page_config(page_title="Lecteur de CIN", page_icon="🪪", layout="wide")
st.title("🪪 Lecteur de CIN")
st.caption("Démo avec des cartes fictives. Aucune donnée n'est enregistrée.")

language = st.radio("Langue de la carte", ["Arabe", "Français"], horizontal=True)
upload = st.file_uploader("Photo de la carte", type=["png", "jpg", "jpeg"])
if not upload:
    st.stop()

data = upload.getvalue()
left, right = st.columns(2)
left.image(load_image(data))

result = analyze(data, language)
if result is None:
    right.error("Photo trop floue. Merci de la reprendre.")
    st.stop()

fields, barcode = result
number = fields["number"][0]
to_check = [name for name, (value, score) in fields.items() if not value or score < SEUIL]
photo_id = hashlib.sha256(data).hexdigest()[:12] + language

with right:
    if barcode is None:
        st.warning("Code-barres non lu : vérifiez le numéro.")
    elif barcode == number:
        st.success("Le numéro correspond au code-barres.")
    else:
        st.error(f"Le code-barres indique {barcode} : vérifiez le numéro.")

    if barcode != number and "number" not in to_check:
        to_check.append("number")

    with st.form("card"):
        values = {}
        for name, label in LABELS.items():
            value, score = fields[name]
            flag = "🟠 À vérifier : " if name in to_check else "🟢 "
            values[name] = st.text_input(
                flag + label,
                value=value or "",
                help=f"Confiance : {score:.0%}",
                key=f"{name}-{photo_id}",
            ).strip()
        checked = not to_check or st.checkbox("J'ai vérifié les champs en orange")
        submitted = st.form_submit_button("Valider la fiche", type="primary")

    if submitted:
        if not all(values.values()):
            st.error("Tous les champs doivent être remplis.")
        elif not re.fullmatch(r"\d{8}", values["number"]):
            st.error("Le numéro doit contenir 8 chiffres.")
        elif not checked:
            st.error("Confirmez que vous avez vérifié les champs en orange.")
        else:
            st.success("Fiche validée par l'agent.")
            st.json(values)