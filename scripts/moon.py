import math
from datetime import datetime, time, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

MOON = Path(__file__).resolve().parent.parent / "assets" / "moon.jpg"
CAIRO = ZoneInfo("Africa/Cairo")
NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
MONTH = 29.530588853


@lru_cache(maxsize=1)
def moon_map():
    return Image.open(MOON).convert("L")


def moon_age(day):
    evening = datetime.combine(day, time(21), CAIRO)
    return ((evening - NEW_MOON).total_seconds() / 86400) % MONTH


def moon_surface(radius, turn=0):
    surface = moon_map()
    pixels = surface.load()
    width, height = surface.size
    tilt = math.radians(-24)
    spin = tilt - turn
    points = []
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y > radius * radius:
                continue
            across = (x * math.cos(tilt) - y * math.sin(tilt)) / radius
            depth = math.sqrt(max(0, 1 - (x * x + y * y) / (radius * radius)))
            side = (x * math.cos(spin) - y * math.sin(spin)) / radius
            down = (x * math.sin(spin) + y * math.cos(spin)) / radius
            column = int((math.atan2(side, depth) / (2 * math.pi) + 0.5) * width) % width
            row = min(height - 1, int((0.5 + math.asin(max(-1, min(1, down))) / math.pi) * height))
            points.append((x, y, pixels[column, row] / 255, across, depth))
    return points


def moon_disc(surface, radius, age):
    phase = 2 * math.pi * age / MONTH
    sun = (math.sin(phase), -math.cos(phase))
    frame = Image.new("RGBA", (radius * 2 + 1, radius * 2 + 1))
    pixels = frame.load()
    for x, y, tone, across, depth in surface:
        light = min(1, max(0, across * sun[0] + depth * sun[1]) * 2.2) ** 0.6
        level = int(30 + min(1, tone * 1.25) * 205 * light + tone * 10) // 7 * 7
        pixels[x + radius, y + radius] = (level, level, int(level * 0.97), 255)
    return frame


def moon_frame(surface, radius, age):
    frame = Image.new("RGBA", (1696, 128))
    frame.paste(moon_disc(surface, radius, age), (6, 4))
    return frame


def moon(day):
    radius = 59
    age = moon_age(day)
    surface = moon_surface(radius)
    steps = 45
    frames = [moon_frame(surface, radius, age + step * MONTH / steps) for step in range(steps)]
    durations = [4200] + [110 if step > 38 else 70 for step in range(1, steps)]
    return frames, durations
