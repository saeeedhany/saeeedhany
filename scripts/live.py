import math
import sys
from datetime import timedelta
from random import Random

from hijridate import Gregorian
from PIL import Image, ImageDraw, ImageFont, ImageSequence, features

import settings as configuration
from air import fireflies, tea
from chaos import arnold, critters, weave
from letters import dvd, sand, smash
from lettering import reading, unknown
from light import nile, shadow
from maths import fourier, zoom
from moon import moon
from neko import yarn, year
from settings import ROOT
from space import eaten, eclipse, hole, lens
from water import koi

GIFS = ROOT / "assets" / "gifs"
FONT = ROOT / "assets" / "fonts" / "ArefRuqaa-Regular.ttf"
GRAY = (139, 138, 132, 255)
SCENES = {
    "arnold": arnold, "critters": critters, "dvd": dvd, "eaten": eaten, "eclipse": eclipse,
    "fireflies": fireflies, "fourier": fourier, "hole": hole, "koi": koi, "lens": lens,
    "moon": moon, "nile": nile, "sand": sand, "shadow": shadow, "smash": smash,
    "tea": tea, "weave": weave, "yarn": yarn, "year": year, "zoom": zoom,
}
UNDATED = {
    "arnold", "critters", "dvd", "fireflies", "flock", "horse", "koi", "nile", "shadow", "smash", "wave", "weave",
    "year", "zoom",
}
RAMADAN = 9
FADE = 500
MONTHS = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def corners(text):
    labels = []
    for part in filter(None, (piece.strip() for piece in text.split("|"))):
        absent = unknown(part, FONT)
        if absent:
            sys.exit(f"The font cannot draw: {' '.join(absent)}")
        if len(part) > 18:
            sys.exit(f"The corner text is too long. Use 18 letters or fewer: {part}")
        direction = reading(part)
        labels.append((part, direction, 36 if direction == "ltr" else 44))
    return labels


def written(day, settings):
    if settings.date == "gregorian":
        return f"{settings.day:%-d %b %Y}", "ltr", 36
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}".translate(DIGITS), "rtl", 44


def stamp(size, text, direction, points):
    width, height = size
    scale = width / 1272
    font = ImageFont.truetype(str(FONT), round(points * scale), layout_engine=ImageFont.Layout.RAQM)
    layer = Image.new("RGBA", size)
    draw = ImageDraw.Draw(layer)
    draw.fontmode = "1"
    position = (width - 6 * scale, height - 22 * scale)
    draw.text(position, text, font=font, fill=GRAY, anchor="rs", direction=direction)
    return layer


def indexed(frame):
    alpha = frame.getchannel("A")
    colors = frame.convert("RGB").quantize(255, dither=Image.Dither.NONE)
    palette = [0, 0, 0] + colors.getpalette()[: 255 * 3]
    result = colors.point(lambda value: min(value + 1, 255))
    result.putpalette(palette + [0] * (768 - len(palette)))
    result.paste(0, mask=alpha.point(lambda value: 255 if value < 128 else 0))
    return result


def recorded(name):
    with Image.open(GIFS / f"{name}.gif") as source:
        pairs = [
            (frame.convert("RGBA"), frame.info.get("duration", 80))
            for frame in ImageSequence.Iterator(source)
        ]
    return [frame for frame, _ in pairs], [duration for _, duration in pairs]


def stamped(frames, durations, labels):
    layers = [stamp(frames[0].size, *label) for label in labels]
    grain = Image.frombytes("L", frames[0].size, Random(1).randbytes(frames[0].width * frames[0].height))
    span = sum(durations) / len(layers)
    result, clock = [], 0
    for frame, duration in zip(frames, durations):
        turn = min(int(clock / span), len(layers) - 1)
        layer = layers[turn]
        part = 1 - ((turn + 1) * span - clock) / FADE
        if part > 0 and len(layers) > 1:
            mask = grain.point(lambda value: 255 if value < part * 255 else 0)
            layer = Image.composite(layers[(turn + 1) % len(layers)], layer, mask)
        result.append(Image.alpha_composite(layer, frame))
        clock += duration
    return result


def save(frames, durations, labels, target):
    if len(labels) > 1:
        times = math.ceil(len(labels) * 2500 / sum(durations))
        frames, durations = frames * times, durations * times
    if labels:
        frames = stamped(frames, durations, labels)
    frames = [indexed(frame) for frame in frames]
    target.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        target, save_all=True, append_images=frames[1:], duration=durations,
        loop=0, transparency=0, disposal=2, optimize=False,
    )


def main():
    if not features.check("raqm"):
        sys.exit("Arabic text shaping is not available")
    settings = configuration.read()
    moved = settings.day + timedelta(days=settings.shift)
    day = Gregorian(moved.year, moved.month, moved.day).to_hijri()
    name = "ramadan" if settings.lantern and day.month == RAMADAN else settings.gif
    known = sorted(SCENES.keys() | {path.stem for path in GIFS.glob("*.gif")})
    if name not in known:
        sys.exit(f"No gif named {name}. Choose one of: {', '.join(known)}")
    frames, durations = SCENES[name](settings) if name in SCENES else recorded(name)
    labels = []
    if name not in UNDATED:
        labels = corners(settings.corner)
        if not labels and settings.date != "off":
            labels = [written(day, settings)]
    save(frames, durations, labels, ROOT / "out" / "live.gif")
    print(name, settings.day, day)


if __name__ == "__main__":
    main()
