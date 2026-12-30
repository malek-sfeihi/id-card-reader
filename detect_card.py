from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

CARD_SIZE = (1000, 630)
MIN_AREA = 0.15  # the card must fill at least 15% of the photo


def order_corners(points):
    """Sort corners clockwise, starting with a long side, whatever the angle."""
    center = points.mean(axis=0)
    angles = np.arctan2(points[:, 1] - center[1], points[:, 0] - center[0])
    points = points[np.argsort(angles)]
    first_side = np.linalg.norm(points[0] - points[1])
    second_side = np.linalg.norm(points[1] - points[2])
    if first_side < second_side:
        points = np.roll(points, -1, axis=0)
    return np.float32(points)


def find_card(image):
    """Find the card and straighten it (it may still be upside down)."""
    photo = np.array(image.convert("RGB"))
    scale = 800 / max(photo.shape[:2])
    small = cv2.resize(photo, None, fx=scale, fy=scale)

    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    edges = cv2.dilate(cv2.Canny(gray, 50, 150), np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(contour) < MIN_AREA * gray.size:
            break
        hull = cv2.convexHull(contour)
        shape = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
        if len(shape) == 4:
            corners = order_corners(shape.reshape(4, 2) / scale)
            width, height = CARD_SIZE
            target = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
            matrix = cv2.getPerspectiveTransform(corners, target)
            return Image.fromarray(cv2.warpPerspective(photo, matrix, CARD_SIZE))
    return None


def read_upright(card, read):
    """Read the card both ways up and keep the best result."""
    best = None
    with TemporaryDirectory() as folder:
        for angle in (0, 180):
            turned = card.rotate(angle)
            path = str(Path(folder) / f"card_{angle}.png")
            turned.save(path)
            fields = read(path)
            found = sum(value is not None for value, _ in fields.values())
            score = (found, sum(confidence for _, confidence in fields.values()))
            if best is None or score > best[0]:
                best = (score, turned, fields)
            if found == len(fields):
                break
    return best[1], best[2]


def main():
    from read_arabic import extract_fields, read_lines

    expected = {
        "number": "01234567",
        "last_name": "مثال",
        "first_name": "أميرة",
        "birth_date": "2000-01-01",
    }
    folder = Path("test_images")
    folder.mkdir(exist_ok=True)
    card = Image.open("arabic_card.png").convert("RGBA").resize((700, 441))

    print("| Angle | Card found | Correct fields |")
    print("|---|---|---|")
    for angle in (0, 20, 45, 90, 135, 180, 270):
        turned = card.rotate(angle, expand=True)
        scene = Image.new("RGB", (1200, 900), "#5b4636")
        position = ((1200 - turned.width) // 2, (900 - turned.height) // 2)
        scene.paste(turned, position, turned)
        scene.save(folder / f"desk_{angle}.png")

        found = find_card(scene)
        if found is None:
            print(f"| {angle} | no | - |")
            continue
        upright, fields = read_upright(found, lambda path: extract_fields(read_lines(path)))
        upright.save(folder / f"upright_{angle}.png")
        correct = sum(fields[name][0] == value for name, value in expected.items())
        print(f"| {angle} | yes | {correct}/4 |")


if __name__ == "__main__":
    main()