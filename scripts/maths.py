import math

import numpy as np
from PIL import Image, ImageDraw

from lettering import RUQAA, fit, load, reading
from space import DIM, GOLD, GRAY, HEIGHT, MIDDLE, TURN, WIDTH, canvas, reduced, smooth

BONE = (217, 213, 200, 255)


def outlines(solid):
    page = np.pad(solid, 1)
    after = {}
    high, wide = page.shape
    for y, x in zip(*np.nonzero(page)):
        for beyond, a, b in (
            (page[y - 1, x], (x, y), (x + 1, y)), (page[y, x + 1], (x + 1, y), (x + 1, y + 1)),
            (page[y + 1, x], (x + 1, y + 1), (x, y + 1)), (page[y, x - 1], (x, y + 1), (x, y)),
        ):
            if not beyond:
                after.setdefault(a, []).append(b)
    loops = []
    while after:
        first = next(iter(after))
        loop, spot = [], first
        while spot in after:
            ways = after[spot]
            nearby = ways.pop()
            if not ways:
                del after[spot]
            loop.append(spot)
            spot = nearby
        loops.append(np.array(loop, float) - 1)
    return loops


def fourier(settings):
    fine = 3
    large = fit(settings.name, 420, 860 * fine, 66 * fine)
    word = large.resize((round(large.width / fine), round(large.height / fine)), Image.Resampling.LANCZOS)
    left, top = (WIDTH - word.width) // 2, round(MIDDLE - word.height / 2)
    page = Image.new("L", (WIDTH, HEIGHT))
    page.paste(word, (left, top))
    ink = page.point(lambda value: 255 if value > 120 else 0)
    size, chains = 720, []
    for loop in outlines(np.asarray(large) > 120):
        path = (loop[:, 0] + 1j * loop[:, 1]) / fine
        if len(path) < 40:
            continue
        path = sum(np.roll(path, shift) for shift in range(-4, 5)) / 9
        ring = np.append(path, path[0])
        far = np.concatenate([[0], np.cumsum(np.abs(np.diff(ring)))])
        spots = np.linspace(0, far[-1], size, endpoint=False)
        even = np.interp(spots, far, ring.real) + 1j * np.interp(spots, far, ring.imag) + left + 1j * top
        waves = np.fft.fft(even) / size
        turns = np.fft.fftfreq(size, 1 / size).astype(int)
        order = [item for item in np.argsort(-np.abs(waves)) if turns[item]][:160]
        clock = np.arange(size + 1) / size
        trail = waves[0] + sum(waves[item] * np.exp(1j * TURN * turns[item] * clock) for item in order)
        chains.append((waves[0], waves[order], turns[order], trail, far[-1]))
    chains.sort(key=lambda chain: chain[0].real, reverse=reading(settings.name) == "rtl")
    whole = sum(chain[4] for chain in chains)
    frames, durations = [], []

    def show(pause, done, current=None, at=0.0, arms=1.0, fill=False):
        image, draw = canvas()
        if fill:
            image.paste(GRAY, (0, 0), ink)
        for index, chain in enumerate(chains):
            if index < done or index == current:
                piece = chain[3] if index < done else chain[3][:round(at * size) + 1]
                if len(piece) > 1:
                    draw.line([(spot.real, spot.imag) for spot in piece], fill=GOLD, width=3, joint="curve")
        if current is not None:
            middle, sizes, turns, trail, _ = chains[current]
            spots = np.concatenate([[middle], middle + np.cumsum(sizes * np.exp(1j * TURN * turns * at))])
            spots = (spots - middle) * arms + middle
            for spot, reach in zip(spots, np.abs(sizes) * arms):
                if reach > 2:
                    draw.ellipse((spot.real - reach, spot.imag - reach, spot.real + reach, spot.imag + reach), outline=GRAY if reach > 8 else DIM, width=2 if reach > 8 else 1)
            draw.line([(spot.real, spot.imag) for spot in spots], fill=BONE, width=2)
            tip = spots[-1]
            draw.ellipse((tip.real - 4, tip.imag - 4, tip.real + 4, tip.imag + 4), fill=BONE)
        frames.append(image)
        durations.append(pause)

    show(1800, 0, fill=True)
    budget = 170
    for index, chain in enumerate(chains):
        steps = max(8, round(budget * chain[4] / whole))
        grow = 6 if len(chains) < 5 else 2
        for step in range(1, grow + 1):
            show(50, index, index, 0, float(smooth(step / grow)))
        for step in range(1, steps + 1):
            show(50, index, index, step / steps)
        for step in range(1, grow):
            show(50, index + 1, index, 1, 1 - float(smooth(step / grow)))
    show(700, len(chains))
    show(80, len(chains), fill=True)
    return reduced(frames), durations


def zoom(settings):
    name, ratio = settings.name, 12
    fit(name, 68, 860, 70)
    points = 68
    while True:
        box = load(RUQAA, points).getbbox(name, direction=reading(name))
        if box[2] - box[0] <= 860 and box[3] - box[1] <= 70:
            break
        points -= 1
    large = load(RUQAA, points * ratio)
    box = large.getbbox(name, direction=reading(name))
    page = Image.new("L", (WIDTH * ratio, HEIGHT * ratio))
    ImageDraw.Draw(page).text((WIDTH * ratio / 2 - (box[0] + box[2]) / 2, HEIGHT * ratio / 2 - (box[1] + box[3]) / 2), name, font=large, fill=255, direction=reading(name))
    solid = np.asarray(page) > 128
    total = np.pad(solid.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    low, high, best = 24, WIDTH * ratio // 3, None
    while high - low > 2:
        wide = (low + high) // 2
        tall = max(2, math.ceil(wide * HEIGHT / WIDTH) + 2)
        area = total[tall:, wide:] - total[:-tall, wide:] - total[tall:, :-wide] + total[:-tall, :-wide]
        full = np.argwhere(area == wide * tall)
        if len(full):
            middle = np.array(solid.shape) / 2
            row, column = full[np.argmin(np.abs(full + np.array([tall, wide]) / 2 - middle).sum(1))]
            low, best = wide, (column + wide / 2, row + tall / 2, wide)
        else:
            high = wide
    center = np.array(best[:2]) / ratio
    depth = WIDTH / (best[2] / ratio)
    fixed = (center * depth - np.array([WIDTH / 2, MIDDLE])) / (depth - 1)

    def look(scale):
        step = ratio / scale
        x, y = (fixed[0] - (fixed[0]) / scale) * ratio, (fixed[1] - fixed[1] / scale) * ratio
        if scale < 1:
            shrunk = page.resize((max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))), Image.Resampling.BOX)
            view = Image.new("L", (WIDTH, HEIGHT))
            view.paste(shrunk, (round(fixed[0] * (1 - scale)), round(fixed[1] * (1 - scale))))
            return np.asarray(view) > (110 if scale > 0.12 else 70)
        if scale < ratio / 2:
            near = page.crop((int(x), int(y), int(x + WIDTH * step) + 1, int(y + HEIGHT * step) + 1)).resize((WIDTH, HEIGHT), Image.Resampling.BOX)
            return np.asarray(near) > 120
        view = page.transform((WIDTH, HEIGHT), Image.Transform.AFFINE, (step, 0, x, 0, step, y), Image.Resampling.BICUBIC)
        return np.asarray(view) > 128

    frames, durations = [], []
    steps = 84
    for flip in (False, True):
        for index in range(steps):
            part = index / steps
            pace = part - 0.82 * math.sin(TURN * part) / TURN
            scale = depth ** pace
            outer, inner = look(scale), look(scale / depth)
            shape = outer & ~inner
            if flip:
                shape = ~shape
            image = Image.new("RGBA", (WIDTH, HEIGHT))
            image.paste(GRAY, (0, 0), Image.fromarray(np.where(shape, 255, 0).astype("uint8")))
            frames.append(image)
            durations.append(700 if index == 0 else 50)
    return reduced(frames), durations
