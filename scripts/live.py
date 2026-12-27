import sys
from datetime import timedelta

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
MONTHS = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def written(day, settings):
    if settings.corner:
        absent = unknown(settings.corner, FONT)
        if absent:
            sys.exit(f"The font cannot draw: {' '.join(absent)}")
        if len(settings.corner) > 18:
            sys.exit("The corner text is too long. Use 18 letters or fewer.")
        direction = reading(settings.corner)
        return settings.corner, direction, 36 if direction == "ltr" else 44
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


def save(frames, durations, label, target):
    if label:
        layer = stamp(frames[0].size, *label)
        frames = [Image.alpha_composite(layer, frame) for frame in frames]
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
    label = None if name in UNDATED or (settings.date == "off" and not settings.corner) else written(day, settings)
    save(frames, durations, label, ROOT / "out" / "live.gif")
    print(name, settings.day, day)


if __name__ == "__main__":
    main()
