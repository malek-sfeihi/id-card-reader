import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont

from create_arabic_card import shape
from creer_carte import NUMERO

SIZE = (1000, 630)
# (label, value, vertical position)
FRONT = [
    ("اللقب", "مثال", 280),
    ("الاسم", "أميرة", 345),
    (None, "بنت سامي بن أحمد", 410),
    ("تاريخ الولادة", "01 افريل 2000", 475),
    ("مكانها", "تونس", 540),
]
BACK = [
    ("اسم ولقب الأم", "ليلى نموذج", 100),
    ("المهنة", "مهندسة", 165),
    ("العنوان", "1 نهج المثال", 230),
    (None, "تونس", 295),
    ("تونس في", "10 ماي 2020", 360),
]


def draw_side(rows):
    card = Image.new("RGB", SIZE, "#eef1f7")
    draw = ImageDraw.Draw(card)
    title = ImageFont.truetype("arial.ttf", 40)
    label_font = ImageFont.truetype("arial.ttf", 28)
    value_font = ImageFont.truetype("arial.ttf", 40)

    draw.text((40, 25), "SPECIMEN", font=title, fill="#b00020")
    draw.text((960, 25), shape("بطاقة وهمية"), font=title, fill="#b00020", anchor="ra")
    for label, value, y in rows:
        if label:
            draw.text((960, y + 8), shape(label), font=label_font, fill="#5a4fe0", anchor="ra")
        draw.text((740, y), shape(value), font=value_font, fill="black", anchor="ra")
    return card, draw


def create_front(path):
    card, draw = draw_side(FRONT)
    draw.rectangle((40, 200, 290, 560), fill="#c9cede")
    draw.text((165, 380), "PHOTO", font=ImageFont.truetype("arial.ttf", 32), fill="white", anchor="mm")
    draw.text((560, 180), NUMERO, font=ImageFont.truetype("arial.ttf", 52), fill="black", anchor="ma")
    card.save(path)


def create_back(path):
    card, _ = draw_side(BACK)
    code = barcode.get("code128", NUMERO, writer=ImageWriter())
    image = code.render({"write_text": False, "module_height": 12}).convert("RGB")
    card.paste(image, ((SIZE[0] - image.width) // 2, 450))
    card.save(path)


if __name__ == "__main__":
    create_front("specimen_front.png")
    create_back("specimen_back.png")
    print("Created: specimen_front.png, specimen_back.png")