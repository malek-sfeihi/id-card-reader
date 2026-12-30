import hashlib
import io
import re
from datetime import date

import streamlit as st
from PIL import Image, ImageOps

from check_quality import is_blurry
from detect_card import CARD_SIZE, find_card
from read_zones import BACK_ZONES, FRONT_ZONES, needs_check, read_barcode, read_side

ZONES = {"Recto": FRONT_ZONES, "Verso": BACK_ZONES}
KEY_FIELDS = {"Recto": ("number", "birth_date"), "Verso": ("issue_date",)}
LABELS = {
    "number": "Numéro de CIN",
    "last_name": "Nom",
    "first_name": "Prénom",
    "birth_date": "Date de naissance (AAAA-MM-JJ)",
    "birth_place": "Lieu de naissance",
    "profession": "Profession",
    "address": "Adresse",
    "issue_date": "Date de délivrance (AAAA-MM-JJ)",
}


def looks_blurry(card):
    buffer = io.BytesIO()
    card.save(buffer, format="PNG")
    buffer.seek(0)
    return is_blurry(buffer)


@st.cache_data(show_spinner="Lecture de la carte...", max_entries=2)
def analyze(data, side):
    """Read one side. Ask for a new photo only when it cannot be read."""
    photo = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    card_ratio = CARD_SIZE[0] / CARD_SIZE[1]
    already_cropped = abs(photo.width / photo.height - card_ratio) < 0.05
    if find_card(photo) is None and not already_cropped:
        return {"card": photo, "error": "Carte non trouvée : montrez ses quatre coins, sur un fond uni."}

    card, fields = read_side(photo, ZONES[side])
    barcode = read_barcode(photo, card) if side == "Verso" else None
    if barcode is None and all(fields[name][0] is None for name in KEY_FIELDS[side]):
        reason = "Photo trop floue" if looks_blurry(card) else "Carte illisible (reflet ou distance)"
        return {"card": card, "error": f"{reason} : merci de la reprendre."}
    return {"card": card, "error": None, "fields": fields, "barcode": barcode}


def ask_photo(side, source):
    if source == "Caméra":
        return st.camera_input(f"{side} de la carte")
    return st.file_uploader(f"{side} de la carte", type=["png", "jpg", "jpeg"])


def is_date(text):
    try:
        date.fromisoformat(text)
        return True
    except ValueError:
        return False


def find_errors(values):
    """List the values that cannot be right."""
    errors = []
    if not all(values.values()):
        errors.append("Tous les champs doivent être remplis.")
    if not re.fullmatch(r"\d{8}", values["number"]):
        errors.append("Le numéro doit contenir 8 chiffres.")
    for name in ("birth_date", "issue_date"):
        if not is_date(values[name]):
            errors.append(f"{LABELS[name]} : date non valide.")
    for name in ("last_name", "first_name", "birth_place", "profession"):
        if re.search(r"[^\w\s'-]|\d", values[name]):
            errors.append(f"{LABELS[name]} : lettres uniquement.")
    if re.search(r"[^\w\s,./'()-]", values["address"]):
        errors.append("Adresse : caractère inattendu.")
    return errors


st.set_page_config(page_title="Lecteur de CIN", page_icon="🪪", layout="wide")
st.title("🪪 Lecteur de CIN")
st.caption("Démo avec des cartes fictives. Aucune donnée n'est enregistrée.")

source = st.radio("Source", ["Importer une photo", "Caméra"], horizontal=True)
photos = {}
results = {}
for side, column in zip(ZONES, st.columns(2)):
    with column:
        photo = ask_photo(side, source)
        if not photo:
            st.info(f"Ajoutez le {side.lower()} de la carte.")
            continue
        photos[side] = photo.getvalue()
        results[side] = analyze(photos[side], side)
        st.image(results[side]["card"])
        if results[side]["error"]:
            st.error(results[side]["error"])

if len(results) < 2 or any(result["error"] for result in results.values()):
    st.stop()

fields = {**results["Recto"]["fields"], **results["Verso"]["fields"]}
to_check = {name for name, field in fields.items() if needs_check(name, *field)}
number = fields["number"][0]
barcode = results["Verso"]["barcode"]

st.subheader("Fiche client")
if barcode is None:
    st.warning("Code-barres non lu : vérifiez le numéro.")
elif barcode == number:
    st.success("Le recto et le verso portent le même numéro.")
else:
    st.error(f"Numéros différents : recto {number}, code-barres {barcode}.")
if barcode != number:
    to_check.add("number")

photo_id = hashlib.sha256(photos["Recto"] + photos["Verso"]).hexdigest()[:12]
with st.form("card"):
    values = {}
    columns = st.columns(2)
    for i, (name, label) in enumerate(LABELS.items()):
        value, confidence = fields[name]
        flag = "🟠 À vérifier : " if name in to_check else "🟢 "
        values[name] = columns[i % 2].text_input(
            flag + label,
            value=value or "",
            help=f"Confiance : {confidence:.0%}",
            key=f"{name}-{photo_id}",
        ).strip()
    checked = not to_check or st.checkbox("J'ai vérifié les champs en orange")
    submitted = st.form_submit_button("Valider la fiche", type="primary")

if submitted:
    errors = find_errors(values)
    if not checked:
        errors.append("Confirmez que vous avez vérifié les champs en orange.")
    for error in errors:
        st.error(error)
    if not errors:
        st.success("Fiche validée par l'agent.")
        st.json(values)