import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lettering import fit
from space import DIM, GRAIN, GRAY, HEIGHT, TURN, WIDTH, reduced, smooth


def spread(word, left, top, gap, random):
    rows, columns = np.nonzero(np.asarray(word) > 120)
    order = random.permutation(len(rows))
    taken, chosen = {}, []
    for item in order:
        x, y = columns[item], rows[item]
        key = (int(x // gap), int(y // gap))
        close = False
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for px, py in taken.get((key[0] + a, key[1] + b), ()):
                    close = close or (px - x) ** 2 + (py - y) ** 2 < gap * gap
        if not close:
            taken.setdefault(key, []).append((x, y))
            chosen.append((left + x, top + y))
    return np.array(chosen, float)


def fireflies(settings):
    word = fit(settings.name, 72, 840, 66)
    random = np.random.default_rng(14)
    left, top = (WIDTH - word.width) / 2, 40 - word.height / 2
    home = spread(word, left, top, 6.2, random)
    extra = 26
    count = len(home) + extra
    total = 250
    base = np.stack([random.uniform(0, WIDTH, count), random.uniform(10, 82, count)], 1)
    base[:len(home), 0] = home[:, 0] + random.normal(0, 210, len(home))
    laps = random.integers(1, 5, (count, 4))
    shift = random.uniform(0, TURN, (count, 4))
    size = random.uniform(10, 46, (count, 4)) * np.array([1.5, 0.45, 1, 0.35])
    arrive = random.uniform(24, 74, count)
    leave = random.uniform(186, 212, count)
    beats = 10
    own = random.uniform(0, 1, count)
    rate = random.integers(7, 14, count)
    grass = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(grass)
    for _ in range(170):
        x, high, bend = random.uniform(-10, WIDTH + 10), random.uniform(6, 25) * (0.6 + 0.4 * math.sin(random.uniform(0, 3))), random.normal(0, 7)
        blade = [(x + bend * part * part, HEIGHT - high * part) for part in np.linspace(0, 1, 6)]
        draw.line(blade, fill=(36, 52, 40, 255) if random.random() < 0.6 else (52, 72, 50, 255), width=2 if high > 14 else 1)
    span = 13
    gy, gx = np.mgrid[-span:span + 1, -span:span + 1]
    far = np.hypot(gx, gy)
    stamp = np.exp(-(far / 2.1) ** 2) * 0.75 + np.exp(-far / 4.2) * 0.42
    frames = []
    for index in range(total):
        time = index / total
        roam = base.copy()
        roam[:, 0] += size[:, 0] * np.sin(TURN * laps[:, 0] * time + shift[:, 0]) + size[:, 2] * np.sin(TURN * laps[:, 2] * time + shift[:, 2])
        roam[:, 1] += size[:, 1] * np.sin(TURN * laps[:, 1] * time + shift[:, 1]) + size[:, 3] * np.sin(TURN * laps[:, 3] * time + shift[:, 3])
        held = smooth((index - arrive) / 34) * (1 - smooth((index - leave) / 34))
        held[len(home):] = 0
        place = roam.copy()
        place[:len(home)] = roam[:len(home)] + (home + random.normal(0, 0.45, home.shape) - roam[:len(home)]) * held[:len(home), None]
        place[:, 1] = np.clip(place[:, 1], 5, HEIGHT - 8)
        agree = float(smooth((index - 78) / 52) * (1 - smooth((index - 196) / 24)))
        chorus = (index / total * beats) % 1
        solo = (own + rate * time) % 1
        gap = (chorus - solo + 0.5) % 1 - 0.5
        phase = (solo + gap * agree) % 1
        blink = np.exp(-((phase - 0.3) / 0.13) ** 2)
        floor = 0.10 + 0.13 * held
        power = floor + (1 - floor) * blink
        light = np.zeros((HEIGHT + span * 2, WIDTH + span * 2))
        for (x, y), strength in zip(place, power):
            column, row = int(round(x)), int(round(y))
            if -span < column < WIDTH + span - 1 and 0 <= row < HEIGHT:
                area = light[row:row + span * 2 + 1, max(0, column):column + span * 2 + 1]
                area += stamp[:area.shape[0], stamp.shape[1] - area.shape[1]:] * strength if column < 0 else stamp[:area.shape[0], :area.shape[1]] * strength
        light = np.clip(light[span:-span, span:-span], 0, 1.4) / 1.4
        color = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        for level, tone in ((0.0, (58, 70, 26)), (0.16, (112, 128, 36)), (0.3, (176, 196, 58)), (0.48, (226, 240, 120)), (0.66, (252, 255, 214))):
            zone = light + (GRAIN - 0.5) * 0.09 > level
            color[zone, :3] = tone
        color[..., 3] = np.where(light * 2.6 - 0.34 > GRAIN, 255, 0)
        image = Image.new("RGBA", (WIDTH, HEIGHT))
        image.alpha_composite(grass)
        image.alpha_composite(Image.fromarray(color, "RGBA"))
        frames.append(image)
    start = 158
    frames = reduced(frames)
    return frames[start:] + frames[:start], [60] * total


def tea(settings):
    word = fit(settings.name, 66, 760, 64)
    random = np.random.default_rng(8)
    left, top = 300, round(44 - word.height / 2)
    home = spread(word, left, top, 2.0, random)
    count = len(home)
    source = np.array([92.0, 30.0])
    total, waves = 230, [(random.uniform(0.008, 0.03), random.uniform(0.03, 0.09), random.integers(1, 5), random.uniform(0, TURN)) for _ in range(5)]
    glass = Image.new("RGBA", (WIDTH * 2, HEIGHT * 2))
    draw = ImageDraw.Draw(glass)
    side = [(148, 66), (152, 100), (158, 122), (152, 150), (158, 170), (210, 170), (216, 150), (210, 122), (216, 100), (220, 66)]
    draw.ellipse((112, 164, 256, 186), fill=(118, 116, 110, 255))
    draw.ellipse((122, 164, 246, 180), fill=(168, 165, 156, 255))
    draw.polygon(side, fill=(150, 48, 20, 255))
    draw.polygon([(150, 84), (154, 100), (160, 122), (155, 150), (160, 166), (176, 166), (172, 150), (178, 122), (172, 100), (168, 84)], fill=(196, 78, 30, 255))
    draw.polygon([(148, 60), (150, 82), (218, 82), (220, 60)], fill=(92, 92, 90, 255))
    draw.ellipse((149, 76, 219, 90), fill=(120, 34, 16, 255))
    draw.ellipse((160, 79, 196, 86), fill=(176, 66, 28, 255))
    draw.line(side + [side[0]], fill=(200, 198, 190, 255), width=3)
    draw.ellipse((148, 54, 220, 68), outline=(217, 213, 200, 255), width=3)
    draw.line((206, 92, 202, 116, 207, 140), fill=(240, 180, 130, 255), width=3)
    draw.line((214, 176, 292, 150), fill=(190, 188, 180, 255), width=5)
    draw.ellipse((192, 168, 222, 180), fill=(200, 198, 190, 255))
    for x, y, tilt in ((196, 74, -30), (210, 66, 20), (184, 72, 60)):
        leaf = Image.new("RGBA", (40, 40))
        pen = ImageDraw.Draw(leaf)
        pen.ellipse((6, 13, 34, 27), fill=(74, 122, 62, 255))
        pen.line((6, 20, 34, 20), fill=(120, 164, 92, 255), width=2)
        glass.alpha_composite(leaf.rotate(tilt), (x - 20, y - 20))
    glass = glass.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    glass.putalpha(glass.getchannel("A").point(lambda value: 255 if value > 110 else 0))
    begin = random.uniform(8, 62, count) + (home[:, 0] - left) / max(1, word.width) * 20
    travel = random.uniform(38, 58, count)
    lane = random.normal(0, 1, count)
    leave = random.uniform(164, 186, count) + (home[:, 0] - left) / max(1, word.width) * 10
    idle = 330
    puff_phase, puff_lane = random.uniform(0, 1, idle), random.normal(0, 1, idle)
    puff_rate = random.integers(3, 6, idle)
    frames = []
    for index in range(total):
        time = index / total
        part = np.clip((index - begin) / travel, 0, 1)
        eased = smooth(part)
        arc = np.sin(np.pi * part)
        px = source[0] + (home[:, 0] - source[0]) * eased + arc * lane * 10
        py = source[1] + (home[:, 1] - source[1]) * eased - arc * (12 + lane * 7) + np.sin(part * 9 + home[:, 0] * 0.01 + index * 0.05) * arc * 9
        away = np.clip((index - leave) / 44, 0, 1)
        calm = 1.1 * np.sin(home[:, 0] * 0.045 + index * 0.16) * np.clip((index - begin - travel) / 10, 0, 1)
        drift = sum(np.sin(home[:, 0] * a + home[:, 1] * b + TURN * laps * time + turn) for a, b, laps, turn in waves)
        px = px + away ** 1.4 * (60 + 26 * drift)
        py = py + calm - away ** 1.3 * (46 + 20 * np.cos(drift * 1.7)) + away * 10 * np.sin(home[:, 0] * 0.05 + index * 0.12)
        weight = np.clip(part * 7, 0, 1) * (1 - away) ** 1.2
        life = (puff_phase + puff_rate * time) % 1
        sx = source[0] + puff_lane * (3 + 10 * life) + np.sin(life * 8 + index * 0.05) * (2 + 14 * life) + life * 26
        sy = source[1] - life * 38
        sway = np.sin(np.pi * np.clip(life * 1.05, 0, 1)) * 0.55
        light = np.zeros((HEIGHT, WIDTH))
        for xs, ys, heavy in ((px, py, weight), (sx, sy, sway)):
            column, row = np.round(xs).astype(int), np.round(ys).astype(int)
            ok = (column >= 0) & (column < WIDTH) & (row >= 0) & (row < HEIGHT)
            np.add.at(light, (row[ok], column[ok]), heavy[ok])
        cloud = Image.fromarray((np.clip(light, 0, 3) * 85).astype("uint8")).filter(ImageFilter.GaussianBlur(1.7))
        wide = Image.fromarray((np.clip(light, 0, 3) * 85).astype("uint8")).filter(ImageFilter.GaussianBlur(5))
        haze = np.asarray(cloud).astype(float) / 24 + np.asarray(wide).astype(float) / 70
        color = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        color[..., :3] = DIM[:3]
        color[haze > 0.42, :3] = GRAY[:3]
        color[haze > 0.85, :3] = (172, 170, 162)
        color[..., 3] = np.where(haze * 1.35 - 0.12 > GRAIN, 255, 0)
        image = Image.fromarray(color, "RGBA")
        image.alpha_composite(glass)
        frames.append(image)
    start = 146
    frames = reduced(frames)
    durations = [60] * total
    durations[start] = 500
    return frames[start:] + frames[:start], durations[start:] + durations[:start]
