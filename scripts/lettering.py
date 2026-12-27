import sys
import unicodedata

from PIL import Image, ImageDraw, ImageFont

from settings import ROOT

RUQAA = ROOT / "assets" / "fonts" / "ArefRuqaa-Bold.ttf"
PROTO = ROOT / "assets" / "fonts" / "0xProto-Bold.ttf"


def load(path, size):
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


def unknown(name, path):
    font = load(path, 40)
    missing = bytes(font.getmask("\U0010ffff"))
    return [
        letter for letter in name
        if unicodedata.category(letter)[0] not in "CZ" and bytes(font.getmask(letter)) == missing
    ]


def reading(name):
    kinds = (unicodedata.bidirectional(letter) for letter in name)
    first = next((kind for kind in kinds if kind in ("L", "R", "AL")), "L")
    return "ltr" if first == "L" else "rtl"


def fit(name, size, width, height, path=RUQAA, crisp=False):
    absent = unknown(name, path)
    if absent:
        sys.exit(f"The font cannot draw: {' '.join(absent)}")
    direction = reading(name)
    for smaller in range(size, 11, -1):
        font = load(path, smaller)
        left, top, right, bottom = font.getbbox(name, direction=direction)
        if right - left > width or bottom - top > height:
            continue
        layer = Image.new("L", (int(right - left) + 40, int(bottom - top) + 40))
        draw = ImageDraw.Draw(layer)
        draw.fontmode = "1" if crisp else "L"
        draw.text((20 - left, 20 - top), name, font=font, fill=255, direction=direction)
        box = layer.getbbox()
        if not box:
            sys.exit("The name is empty")
        return layer.crop(box)
    sys.exit(f"The name is too long: {name}")
