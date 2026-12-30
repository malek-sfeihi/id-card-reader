from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

CARD_SIZE = (1000, 630)
MIN_AREA = 0.2  # the card must fill at least 20% of the photo
MIN_RATIO, MAX_RATIO = 1.3, 1.9  # a card is about 1.59 times wider than tall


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


def looks_like_card(corners):
    sides = [np.linalg.norm(corners[i] - corners[(i + 1) % 4]) for i in range(4)]
    ratio = (sides[0] + sides[2]) / (sides[1] + sides[3])
    return MIN_RATIO < ratio < MAX_RATIO


def find_corners(gray):
    """Return the corners of the largest card-shaped area fully inside the photo."""
    height, width = gray.shape
    smooth = cv2.GaussianBlur(gray, (5, 5), 0)
    kernel = np.ones((5, 5), np.uint8)
    masks = [
        cv2.dilate(cv2.Canny(smooth, 50, 150), kernel),
        cv2.dilate(cv2.Canny(smooth, 20, 80), kernel),
        cv2.threshold(smooth, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
    ]
    best, best_area = None, MIN_AREA * gray.size
    for mask in masks:
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            hull = cv2.convexHull(contour)
            area = cv2.contourArea(hull)
            x, y, w, h = cv2.boundingRect(hull)
            touches_border = x <= 1 or y <= 1 or x + w >= width - 1 or y + h >= height - 1
            if area <= best_area or touches_border:
                continue
            for precision in (0.02, 0.03, 0.05):
                shape = cv2.approxPolyDP(hull, precision * cv2.arcLength(hull, True), True)
                if len(shape) == 4:
                    corners = order_corners(shape.reshape(4, 2).astype(float))
                    if looks_like_card(corners):
                        best, best_area = corners, area
                    break
    return best


def find_card(image):
    """Find the card and straighten it (it may still be upside down)."""
    photo = np.array(image.convert("RGB"))
    scale = 800 / max(photo.shape[:2])
    small = cv2.resize(photo, None, fx=scale, fy=scale)
    corners = find_corners(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY))
    if corners is None:
        return None
    width, height = CARD_SIZE
    target = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    matrix = cv2.getPerspectiveTransform(np.float32(corners / scale), target)
    return Image.fromarray(cv2.warpPerspective(photo, matrix, CARD_SIZE))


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