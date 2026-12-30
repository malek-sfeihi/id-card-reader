import arabic_reshaper
import barcode
from barcode.writer import ImageWriter
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont

from creer_carte import NUMERO

TITLE = "بطاقة وهمية - نموذج"
LINES = [
    "اللقب : مثال",
    "الاسم : أميرة",
    "تاريخ الولادة : 01 جانفي 2000",
]


def shape(text):
    """Join Arabic letters and put them in display order."""
    return get_display(arabic_reshaper.reshape(text))


def create_arabic_card(path):
    card = Image.new("RGB", (1000, 630), "#eef1f7")
    draw = ImageDraw.Draw(card)
    title_font = ImageFont.truetype("arial.ttf", 48)
    text_font = ImageFont.truetype("arial.ttf", 40)

    draw.text((960, 35), shape(TITLE), font=title_font, fill="#b00020", anchor="ra")
    draw.text((40, 140), NUMERO, font=text_font, fill="black")
    for i, line in enumerate(LINES):
        position = (960, 140 + i * 75)
        draw.text(position, shape(line), font=text_font, fill="black", anchor="ra")

    code = barcode.get("code128", NUMERO, writer=ImageWriter())
    code_image = code.render({"write_text": False, "module_height": 12})
    card.paste(code_image.convert("RGB"), (40, 420))
    card.save(path)


if __name__ == "__main__":
    create_arabic_card("arabic_card.png")
    print("Card created: arabic_card.png")