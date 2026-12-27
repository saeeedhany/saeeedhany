import math
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from hijridate import Gregorian
from PIL import Image, ImageDraw, ImageFont, ImageSequence, features

ROOT = Path(__file__).resolve().parent.parent
GIFS = ROOT / "assets" / "gifs"
FONT = ROOT / "assets" / "fonts" / "ArefRuqaa-Regular.ttf"
MOON = ROOT / "assets" / "moon.jpg"
CAIRO = ZoneInfo("Africa/Cairo")
NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
MONTH = 29.530588853
GRAY = (139, 138, 132, 255)
UNDATED = {"horse", "dvd", "flock"}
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
    return config["gif"], int(config.get("shift", "0")), config.get("lantern", "on") == "on"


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


def moon_age(day):
    evening = datetime.combine(day, time(21), CAIRO)
    return ((evening - NEW_MOON).total_seconds() / 86400) % MONTH


def moon_surface(radius):
    surface = Image.open(MOON).convert("L")
    pixels = surface.load()
    width, height = surface.size
    tilt = math.radians(-24)
    points = []
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y > radius * radius:
                continue
            across = (x * math.cos(tilt) - y * math.sin(tilt)) / radius
            down = (x * math.sin(tilt) + y * math.cos(tilt)) / radius
            depth = math.sqrt(max(0, 1 - across * across - down * down))
            column = int((math.atan2(across, depth) / (2 * math.pi) + 0.5) * width) % width
            row = min(height - 1, int((0.5 + math.asin(max(-1, min(1, down))) / math.pi) * height))
            points.append((x, y, pixels[column, row] / 255, across, depth))
    return points


def moon_frame(surface, radius, age):
    phase = 2 * math.pi * age / MONTH
    sun = (math.sin(phase), -math.cos(phase))
    frame = Image.new("RGBA", (1696, 128))
    pixels = frame.load()
    for x, y, tone, across, depth in surface:
        light = min(1, max(0, across * sun[0] + depth * sun[1]) * 2.2) ** 0.6
        level = int(30 + min(1, tone * 1.25) * 205 * light + tone * 10) // 7 * 7
        pixels[x + radius + 6, y + radius + 4] = (level, level, int(level * 0.97), 255)
    return frame


def moon(day):
    radius = 59
    age = moon_age(day)
    surface = moon_surface(radius)
    steps = 45
    frames = [moon_frame(surface, radius, age + step * MONTH / steps) for step in range(steps)]
    durations = [4200] + [110 if step > 38 else 70 for step in range(1, steps)]
    return frames, durations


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
    if name != "moon" and not (GIFS / f"{name}.gif").is_file():
        sys.exit(f"No gif named {name}")
    text = f"{day.day} {MONTHS[day.month - 1]} {day.year}".translate(DIGITS)
    frames, durations = moon(tonight) if name == "moon" else recorded(name)
    save(frames, durations, None if name in UNDATED else text, ROOT / "out" / "live.gif")
    print(name, day)


if __name__ == "__main__":
    main()
