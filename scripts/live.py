import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from hijridate import Gregorian
from PIL import Image, ImageDraw, ImageFont, ImageSequence, features

from moon import CAIRO, moon
from neko import yarn, year

ROOT = Path(__file__).resolve().parent.parent
GIFS = ROOT / "assets" / "gifs"
FONT = ROOT / "assets" / "fonts" / "ArefRuqaa-Regular.ttf"
GRAY = (139, 138, 132, 255)
UNDATED = {"horse", "dvd", "flock", "smash", "year", "wave"}
DRAWN = {"moon": moon, "yarn": yarn, "year": year}
RAMADAN = 9
MONTHS = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def read_config():
    lines = (ROOT / "live.txt").read_text(encoding="utf-8").splitlines()
    pairs = (line.split(":", 1) for line in lines if ":" in line)
    config = {key.strip(): value.strip() for key, value in pairs}
    return os.environ.get("LIVE_GIF") or config["gif"], int(config.get("shift", "0")), config.get("lantern", "on") == "on"


def today():
    override = os.environ.get("LIVE_DATE")
    if override:
        return date.fromisoformat(override)
    return datetime.now(CAIRO).date()


def hijri(day, shift):
    moved = day + timedelta(days=shift)
    return Gregorian(moved.year, moved.month, moved.day).to_hijri()


def stamp(size, text):
    width, height = size
    scale = width / 1272
    font = ImageFont.truetype(str(FONT), round(44 * scale), layout_engine=ImageFont.Layout.RAQM)
    layer = Image.new("RGBA", size)
    draw = ImageDraw.Draw(layer)
    draw.fontmode = "1"
    position = (width - 6 * scale, height - 22 * scale)
    draw.text(position, text, font=font, fill=GRAY, anchor="rs", direction="rtl", language="ar")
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


def save(frames, durations, text, target):
    if text:
        layer = stamp(frames[0].size, text)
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
    name, shift, lantern = read_config()
    tonight = today()
    day = hijri(tonight, shift)
    if lantern and day.month == RAMADAN:
        name = "ramadan"
    if name not in DRAWN and not (GIFS / f"{name}.gif").is_file():
        sys.exit(f"No gif named {name}")
    text = f"{day.day} {MONTHS[day.month - 1]} {day.year}".translate(DIGITS)
    frames, durations = DRAWN[name](tonight) if name in DRAWN else recorded(name)
    save(frames, durations, None if name in UNDATED else text, ROOT / "out" / "live.gif")
    print(name, day)


if __name__ == "__main__":
    main()
