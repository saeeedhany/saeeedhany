import math

import numpy as np
from PIL import Image, ImageDraw

from lettering import fit
from space import DIM, GRAIN, GRAY, HEIGHT, TURN, WIDTH, reduced, smooth

BONE = (217, 213, 200, 255)


def shadow(settings):
    base = 56
    word = fit(settings.name, 120, 860, 44)
    left = (WIDTH - word.width) // 2
    solid = np.asarray(word) > 120
    rows, columns = np.arange(HEIGHT)[:, None], np.arange(WIDTH)[None, :]
    edge = np.clip(np.minimum(columns, WIDTH - 1 - columns) / 260, 0, 1) * np.clip((HEIGHT + 2 - rows) / 26, 0, 1)
    random = np.random.default_rng(3)
    speck = random.random((HEIGHT, WIDTH)) < 0.07
    dune = base + 1.5 + 2.2 * np.sin(columns * 0.009 + 1) + 1.4 * np.sin(columns * 0.023)
    dune = base + np.maximum(0, dune - base) * smooth((np.abs(columns - 636) - word.width / 2 - 20) / 130)
    steps, frames, durations = 150, [], []
    for index in range(steps):
        angle = math.pi * (-0.07 + 1.14 * index / (steps - 1))
        high = math.sin(angle)
        light = float(np.clip(high * 3.2 + 0.12, 0, 1))
        color = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        sun_x, sun_y = 636 - math.cos(angle) * 560, base - 2 - high * 40
        disk = (np.hypot(columns - sun_x, rows - sun_y) < 11) & (rows < base)
        color[disk] = (232, 170, 74, 255) if high > 0.35 else (214, 112, 48, 255)
        floor = (rows >= dune) & (edge * light > GRAIN)
        lean = math.cos(angle) / max(0.09, high)
        depth = 0.78
        rise = (rows - base) / depth
        from_y = np.round(word.height - 1 - rise).astype(int)
        from_x = np.round(columns - left - rise * lean).astype(int)
        inside = (from_y >= 0) & (from_y < word.height) & (from_x >= 0) & (from_x < word.width) & (rows >= base)
        dark = np.zeros_like(inside)
        grid_y, grid_x = np.broadcast_to(from_y, inside.shape), from_x
        dark[inside] = solid[grid_y[inside], grid_x[inside]]
        sand = (168, 124, 72) if high > 0.35 else (138, 88, 52)
        color[floor & ~dark] = (*sand, 255)
        color[floor & ~dark & speck] = (194, 150, 92, 255) if high > 0.35 else (164, 106, 62, 255)
        tone = (172, 170, 162, 255) if light > 0.7 else GRAY if light > 0.3 else DIM
        area = color[base - word.height:base, left:left + word.width]
        area[solid] = tone
        frames.append(Image.fromarray(color, "RGBA"))
        durations.append(60)
    frames = reduced(frames)
    begin = 46
    durations[0] = durations[-1] = 350
    return frames[begin:] + frames[:begin], durations[begin:] + durations[:begin]


def nile(settings):
    line = 56
    word = fit(settings.name, 120, 690, 42)
    left = (WIDTH - word.width) // 2
    big = Image.new("RGBA", (4 * 110, 4 * 60))
    draw = ImageDraw.Draw(big)
    scale = lambda points: [(x * 4, y * 4) for x, y in points]
    draw.polygon(scale([(10, 48), (98, 46), (88, 57), (24, 57)]), fill=(120, 72, 44, 255))
    draw.line(scale([(10, 48), (98, 46)]), fill=(176, 116, 70, 255), width=8)
    draw.line(scale([(62, 48), (62, 14)]), fill=(120, 72, 44, 255), width=6)
    draw.polygon(scale([(22, 44), (90, 1), (68, 26), (60, 44)]), fill=BONE)
    draw.polygon(scale([(22, 44), (90, 1), (60, 30)]), fill=(196, 190, 174, 255))
    draw.line(scale([(18, 47), (92, 0)]), fill=(120, 72, 44, 255), width=6)
    boat = big.resize((110, 60), Image.Resampling.LANCZOS)
    boat.putalpha(boat.getchannel("A").point(lambda value: 255 if value > 120 else 0))
    boat = np.asarray(boat)
    solid = np.asarray(word) > 120
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    steps, frames = 210, []
    random = np.random.default_rng(6)
    glint = [(random.uniform(0, WIDTH), random.integers(line + 3, HEIGHT - 1), random.uniform(10, 46), random.integers(1, 4), random.uniform(0, TURN)) for _ in range(60)]
    for index in range(steps):
        time = index / steps
        sky = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        sun = (np.hypot(x - 1030, y - (line - 3)) < 26) & (y < line)
        sky[sun] = (214, 112, 48, 255)
        sky[sun & (y < line - 16)] = (232, 160, 70, 255)
        sky[line - word.height:line, left:left + word.width][solid] = GRAY
        front = -130 + (WIDTH + 260) * time
        x0 = round(front)
        bob = round(math.sin(TURN * time * 9) * 0.8)
        a, b = max(0, x0), min(WIDTH, x0 + 110)
        if b > a:
            piece = boat[:, a - x0:b - x0]
            area = sky[line - 55 + bob:line + 5 + bob, a:b]
            piece = piece[:area.shape[0]]
            mask = piece[..., 3] > 0
            area[mask] = piece[mask]
        behind = front + 50 - x
        wake = np.where(behind > 0, np.exp(-behind / 330), np.exp(behind / 26)) * np.clip((WIDTH + 130 - front) / 260, 0, 1)
        deep = (y - line).clip(0)
        ripple = np.sin(deep * 0.85 - TURN * 8 * time + 0.012 * x) * (0.6 + 0.045 * deep)
        chop = np.sin(deep * 0.6 + x * 0.05 - TURN * 14 * time) + np.sin(deep * 1.1 - x * 0.031 + TURN * 11 * time)
        from_x = np.round(x + ripple * 1.6 + wake * chop * (3 + deep * 0.34)).astype(int).clip(0, WIDTH - 1)
        from_y = np.round(line - 1 - deep * 1.18 + wake * np.sin(x * 0.07 - TURN * 12 * time + deep * 0.3) * 3.4).astype(int).clip(0, line - 1)
        mirror = sky[from_y, from_x].copy()
        mirror[..., :3] = (mirror[..., :3] * 0.62).astype("uint8")
        gone = np.sin(deep * 1.35 - TURN * 8 * time + 0.02 * x) + 0.02 * deep > 1.02
        mirror[gone] = 0
        water = y >= line
        color = np.where(water[..., None], mirror, sky)
        for gx, gy, size, laps, turn in glint:
            power = math.sin(TURN * laps * time * 2 + turn)
            if power > 0.35:
                reach = size * (power - 0.35)
                a, b = int(max(0, gx - reach)), int(min(WIDTH, gx + reach))
                spot = color[gy, a:b]
                spot[spot[:, 3] == 0] = (62, 66, 70, 255)
        keep = (y == line) & (color[..., 3] == 0)
        color[keep] = (62, 66, 70, 255)
        frames.append(Image.fromarray(color.astype("uint8"), "RGBA"))
    return reduced(frames), [60] * steps
