import random

import numpy as np
from PIL import Image, ImageDraw

from lettering import PROTO, RUQAA, fit, unknown
from neko import place
from settings import ROOT

GRAY = (139, 138, 132, 255)
DIM = (98, 97, 92, 255)
FLASH = (226, 222, 208, 255)
GOLD = (196, 150, 72, 255)
COLORS = [GRAY, GOLD, (112, 140, 214, 255), (196, 92, 76, 255), (92, 160, 120, 255), (186, 112, 152, 255)]
POSES = 15


def dvd(settings):
    width, height = 1272, 96
    path = RUQAA if unknown(settings.name, PROTO) else PROTO
    word = fit(settings.name, 40 if path == PROTO else 46, 640, 33, path, crisp=True)
    across, tall = word.width + 6, 48

    def logo(color):
        image = Image.new("RGBA", (across, tall))
        draw = ImageDraw.Draw(image)
        image.paste(color, (3, 33 - word.height), word)
        middle = across // 2
        draw.ellipse((6, 35, across - 7, 47), fill=color)
        draw.ellipse((middle - 9, 39, middle + 8, 43), fill=(0, 0, 0, 0))
        return image

    def bounce(index, period):
        return 1 - abs(index % (2 * period) / period - 1)

    logos = {color: logo(color) for color in [*COLORS, FLASH]}
    frames, durations, turn = [], [], 0
    for index in range(420):
        if index % 70 == 0 or index % 30 == 0:
            turn = (turn + 1) % len(COLORS)
        color, corner = COLORS[turn], index % 210
        if corner < 10 and corner % 2 == 0:
            color = FLASH if corner % 4 else GOLD
        frame = Image.new("RGBA", (width, height))
        x, y = (width - across) * bounce(index, 70), (height - tall) * bounce(index, 30)
        frame.alpha_composite(logos[color], (round(x), round(y)))
        frames.append(frame)
        durations.append(450 if corner == 0 else 60)
    return frames, durations


def sand(settings):
    chance = random.Random(4)
    word = fit(settings.name, 84, 440, 46, crisp=True)
    width, height = word.width + 4, 50
    rows, columns = np.nonzero(np.asarray(word))
    still = {(int(x) + 2, int(y) + 2) for x, y in zip(columns, rows)}
    falling = set()
    rate = min(0.32, 60 / width)
    release = {
        (x, y): x * rate + (height - y) * 0.25 + chance.random() * 9
        for x, y in sorted(still)
    }

    def picture(grains):
        cells = np.zeros((height, width, 4), "uint8")
        for x, y in grains:
            cells[y, x] = GRAY
        small = Image.fromarray(cells, "RGBA").resize((width * 3, height * 3), Image.Resampling.NEAREST)
        frame = Image.new("RGBA", (1696, height * 3))
        frame.paste(small, (0, 0))
        return frame

    moments = [picture(still)]
    before = None
    for time in range(400):
        loose = {grain for grain in still if release[grain] <= time}
        still -= loose
        falling |= loose
        for _ in range(2):
            for x, y in sorted(falling, key=lambda grain: (-grain[1], grain[0])):
                for spot in ((x, y + 1), (x + chance.choice((-1, 1)), y + 1)):
                    if 0 <= spot[0] < width and spot[1] < height and spot not in falling and spot not in still:
                        falling.remove((x, y))
                        falling.add(spot)
                        break
        now = still | falling
        if not still and now == before:
            break
        before = now
        moments.append(picture(now))
    back = moments[:0:-2]
    frames = moments + [moments[-1]] + back
    durations = [1800] + [60] * (len(moments) - 1) + [1100] + [40] * len(back)
    return frames, durations


def horses():
    with Image.open(ROOT / "assets" / "horse.png") as sheet:
        shapes = sheet.convert("L")
    width = shapes.width // POSES
    result = []
    for index in range(POSES):
        horse = Image.new("RGBA", (width, shapes.height))
        horse.paste(DIM, (0, 0), shapes.crop((index * width, 0, (index + 1) * width, shapes.height)))
        result.append(horse)
    return result


def smash(settings):
    width, height = 1272, 96
    across, tall = width // 2, height // 2
    chance = np.random.default_rng(3)
    word = fit(settings.name, 68, 480, 42, crisp=True)
    rows, columns = np.nonzero(np.asarray(word))
    home = np.stack([columns + (across - word.width) // 2, rows + tall - word.height - 2], 1).astype(float)
    count = len(home)
    grains, speed = home.copy(), np.zeros((count, 2))
    flying, landed = np.zeros(count, bool), np.zeros(count, bool)
    piles = np.zeros(across, int)
    runners = horses()
    reach = runners[0].width
    frames, durations = [], []

    def show(pause, x=None, step=0):
        cells = np.zeros((tall, across, 4), "uint8")
        spots = np.round(grains).astype(int)
        seen = (spots[:, 0] >= 0) & (spots[:, 0] < across) & (spots[:, 1] >= 0) & (spots[:, 1] < tall)
        cells[spots[seen, 1], spots[seen, 0]] = GRAY
        frame = Image.fromarray(cells, "RGBA").resize((width, height), Image.Resampling.NEAREST)
        if x is not None:
            place(frame, runners[step % POSES], x, 6)
        frames.append(frame)
        durations.append(pause)

    show(2000)
    x, step = -reach, 0
    while step < 110 or (step < 300 and flying.any()):
        nose = (x + reach * 0.93) / 2
        struck = ~flying & ~landed & (grains[:, 0] < nose)
        total = int(struck.sum())
        speed[struck] = np.stack([chance.normal(3.4, 1.5, total), -chance.gamma(2, 1.15, total)], 1)
        flying |= struck
        speed[flying, 1] += 0.24
        speed[flying, 0] *= 0.985
        grains[flying] += speed[flying]
        for index in np.nonzero(flying)[0]:
            column = int(grains[index, 0])
            if not 0 <= column < across:
                flying[index], landed[index] = False, True
                continue
            if grains[index, 1] < tall - 1 - piles[column]:
                continue
            for side in (1, -1, 2, -2):
                if 0 <= column + side < across and piles[column + side] < piles[column] - 1:
                    column += side
                    break
            grains[index] = (column, tall - 1 - piles[column])
            piles[column] += 1
            flying[index], landed[index] = False, True
        show(50, x if x < width else None, step)
        x += 17
        step += 1
    show(900)
    fallen = grains.copy()
    delay = (home[:, 0] - home[:, 0].min()) / max(1, np.ptp(home[:, 0])) * 22 + chance.random(count) * 10
    for step in range(1, 58):
        part = np.clip((step - delay) / 24, 0, 1)
        eased = (part * part * (3 - 2 * part))[:, None]
        grains[:] = fallen + (home - fallen) * eased
        grains[:, 1] -= np.sin(np.pi * part) * 7 * (chance.random(count) * 0.3 + 0.8)
        show(50)
    return frames, durations
