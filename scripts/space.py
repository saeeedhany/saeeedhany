import math

import numpy as np
from PIL import Image, ImageDraw

from lettering import fit

WIDTH, HEIGHT = 1272, 96
MIDDLE = HEIGHT / 2
TURN = 2 * math.pi
GRAY = (139, 138, 132, 255)
DIM = (98, 97, 92, 255)
GOLD = (200, 156, 80, 255)
RING = (250, 218, 160, 255)
BLACK = (0, 0, 0, 255)
SCALE = 6.3
SHADOW = 17
BEND = 26
INNER = 2.9
BANDS = 46
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
GRAIN = np.tile(BAYER, (HEIGHT // 4, WIDTH // 4))
Y, X = np.mgrid[0:HEIGHT, 0:WIDTH] + 0.5
HEAT = np.array([0, 0.2, 0.45, 0.7, 0.88, 1])
GLOW = np.array([
    (60, 22, 12), (110, 42, 20), (196, 92, 36),
    (236, 160, 76), (250, 218, 160), (255, 250, 238),
])


def canvas():
    image = Image.new("RGBA", (WIDTH, HEIGHT))
    return image, ImageDraw.Draw(image)


def reduced(frames):
    sample = Image.new("RGB", (WIDTH, HEIGHT * 8))
    for index in range(8):
        sample.paste(frames[index * (len(frames) - 1) // 7].convert("RGB"), (0, index * HEIGHT))
    colors = sample.quantize(13, dither=Image.Dither.NONE).getpalette()[:39]
    colors += [*DIM[:3], *GRAY[:3]]
    colors += [0] * (768 - len(colors))
    palette = Image.new("P", (1, 1))
    palette.putpalette(colors)
    result = []
    for frame in frames:
        flat = frame.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE).convert("RGBA")
        flat.putalpha(frame.getchannel("A").point(lambda value: 255 if value > 110 else 0))
        result.append(flat)
    return result


def lettering(name, center, limit):
    word = fit(name, 66, limit, 72)
    layer = Image.new("L", (WIDTH, HEIGHT))
    layer.paste(word, (round(center - word.width / 2), round(MIDDLE - word.height / 2)))
    return np.asarray(layer)


class Hole:
    def __init__(self, width, outer):
        self.width, self.outer = width, outer
        across = ((np.arange(width * 2) + 0.5) / 2 - width / 2) / SCALE
        down = (MIDDLE - (np.arange(HEIGHT * 2) + 0.5) / 2) / SCALE
        x, y = np.meshgrid(across, down)
        tilt, far = math.radians(8), 34
        sine, cosine = math.sin(tilt), math.cos(tilt)
        place = np.stack([x, y * sine - far * cosine, y * cosine + far * sine]).reshape(3, -1)
        count = place.shape[1]
        speed = np.tile(np.array([[0], [cosine], [-sine]]), (1, count))
        spin = (np.cross(place.T, speed.T) ** 2).sum(1)
        self.radius, self.angle = np.zeros((3, count)), np.zeros((3, count))
        self.inside = np.zeros(count, bool)
        crossed = np.zeros(count, int)
        for _ in range(330):
            distance = np.sqrt((place * place).sum(0))
            self.inside |= distance < 1.02
            step = np.where(self.inside, 0, np.clip(0.045 * distance, 0.02, 1.2))
            speed = speed - 1.5 * spin * place / np.maximum(distance, 1) ** 5 * step
            before, place = place, place + speed * step
            hits = np.nonzero((before[2] * place[2] < 0) & ~self.inside & (crossed < 3))[0]
            part = before[2, hits] / (before[2, hits] - place[2, hits])
            hit_x, hit_y = before[:2, hits] + part * (place[:2, hits] - before[:2, hits])
            radius = np.hypot(hit_x, hit_y)
            kept = (radius > INNER) & (radius < outer)
            hits = hits[kept]
            self.radius[crossed[hits], hits] = radius[kept]
            self.angle[crossed[hits], hits] = np.arctan2(hit_y, hit_x)[kept]
            crossed[hits] += 1
        random = np.random.default_rng(8)
        self.waves = [
            (wave, random.uniform(0, TURN, BANDS), random.uniform(0.4, 1, BANDS) / wave ** 0.35)
            for wave in (1, 2, 3, 5, 7)
        ]

    def smooth(self, values):
        return values.reshape(HEIGHT, 2, self.width, 2).mean((1, 3))

    def frame(self, time, gain=1):
        light = np.zeros(self.radius.shape[1])
        clear = np.ones_like(light)
        for radii, angles in zip(self.radius, self.angle):
            seen = radii > 0
            radius, angle = radii[seen], angles[seen]
            band = np.log(radius / INNER) / math.log(self.outer / INNER) * (BANDS - 1)
            band = np.clip(band, 0, BANDS - 1).astype(int)
            laps = np.maximum(1, np.round(5 * (radius / 3) ** -1.5))
            texture = sum(
                size[band] * np.cos(wave * (angle - TURN * laps * time) + offset[band])
                for wave, offset, size in self.waves
            )
            boost = (1 + 0.62 * (radius / 3) ** -0.5 * np.cos(angle)) ** -2.2
            edges = np.clip((self.outer - radius) / (self.outer * 0.6), 0, 1) * np.clip((radius - 2.8) / 0.5, 0, 1)
            shine = 1.15 * (radius / 3) ** -1.15 * np.clip(0.8 + 0.3 * texture, 0.12, 2) * boost * edges
            light[seen] += clear[seen] * shine
            clear[seen] *= 0.25
        light = self.smooth(light) * gain
        heat = np.clip(light / (light + 0.42) * 1.25, 0, 1)
        color = np.stack([np.interp(heat, HEAT, GLOW[:, channel]) for channel in range(3)], -1)
        bright = heat > 0.17
        dark = (self.smooth(self.inside) > 0.5) & ~bright
        color[dark] = 0
        alpha = np.where(bright | dark, 255, 0)
        return Image.fromarray(np.dstack([color, alpha]).astype("uint8"), "RGBA")


def scatter():
    random = np.random.default_rng(3)
    return [
        (
            random.uniform(0, WIDTH + 80) - 40, random.uniform(-14, HEIGHT + 14),
            int(random.choice([1, 1, 1, 2, 2, 3])), GRAY if random.integers(4) else DIM,
        )
        for _ in range(150)
    ]


def stars(draw, field, center):
    for x, y, size, color in field:
        dx, dy = x - center, y - MIDDLE
        distance = math.hypot(dx, dy) + 1e-6
        root = math.sqrt(distance * distance + 4 * BEND * BEND)
        stretch = min(5, int(BEND / distance * 2.2))
        for image in ((distance + root) / 2, (distance - root) / 2):
            if abs(image) < SHADOW + 2:
                continue
            px, py = center + dx / distance * image, MIDDLE + dy / distance * image
            if stretch:
                angle = math.atan2(py - MIDDLE, px - center)
                turns = np.linspace(-stretch * 0.085, stretch * 0.085, 9) + angle
                points = [
                    (center + abs(image) * math.cos(turn), MIDDLE + abs(image) * math.sin(turn))
                    for turn in turns
                ]
                draw.line(points, fill=color, width=max(1, size - 1))
            else:
                px, py = int(px), int(py)
                draw.rectangle((px, py, px + size - 1, py + size - 1), fill=color)


def ink(image, mask):
    image.paste(GRAY, (0, 0), Image.fromarray(np.where(mask, 255, 0).astype("uint8")))


def hole(settings):
    disk, field, total = Hole(560, 26), scatter(), 100
    span, frames = WIDTH + 80, []
    for index in range(total):
        time = index / total
        image, draw = canvas()
        drifted = [((x + 40 - time * span) % span - 40, y, size, color) for x, y, size, color in field]
        stars(draw, drifted, WIDTH / 2)
        image.alpha_composite(disk.frame(time), ((WIDTH - disk.width) // 2, 0))
        frames.append(image)
    return reduced(frames), [60] * total


def lens(settings):
    letters = lettering(settings.name, WIDTH / 2, 880).astype(float)
    field = scatter()
    y, x = np.mgrid[0:HEIGHT * 2, 0:WIDTH * 2] / 2
    total, frames = 170, []
    for index in range(total):
        center = -110 + (WIDTH + 220) * index / total
        image, draw = canvas()
        stars(draw, field, center)
        dx, dy = x - center, y - MIDDLE
        square = dx * dx + dy * dy + 1e-6
        pull = 1 - BEND * BEND / square
        from_x = np.round(center + dx * pull).astype(int)
        from_y = np.round(MIDDLE + dy * pull).astype(int)
        valid = (from_x >= 0) & (from_x < WIDTH) & (from_y >= 0) & (from_y < HEIGHT) & (square > SHADOW ** 2)
        bent = np.zeros(x.shape)
        bent[valid] = letters[from_y[valid], from_x[valid]]
        ink(image, bent.reshape(HEIGHT, 2, WIDTH, 2).mean((1, 3)) > 120)
        for radius, color in ((SHADOW + 2, RING), (SHADOW, BLACK)):
            draw.ellipse((center - radius, MIDDLE - radius, center + radius, MIDDLE + radius), fill=color)
        frames.append(image)
    start = 20
    frames = reduced(frames)
    return frames[start:] + frames[:start], [60] * total


def eaten(settings):
    center, cell = 930, 2
    letters = lettering(settings.name, 386, 690) > 120
    blocks = letters.reshape(HEIGHT // cell, cell, WIDTH // cell, cell).any((1, 3))
    rows, columns = np.nonzero(blocks)
    home_x, home_y = columns * float(cell), rows * float(cell)
    count = len(rows)
    random = np.random.default_rng(6)
    order = home_x.max() - home_x
    start = order * min(0.28, 60 / max(1, order.max())) + random.uniform(0, 12, count)
    length = random.uniform(42, 54, count)
    swirl = random.uniform(3.5, 7, count)
    spread = random.uniform(-35, 35, count)
    dx, dy = home_x - center, home_y - MIDDLE
    distance, angle = np.hypot(dx, dy), np.arctan2(dy, dx)

    def path(progress):
        progress = np.clip(progress, 0, 1)
        radius = 24 + (distance - 24) * (1 - progress ** 2.4)
        turned = angle + swirl * progress ** 7
        blend = np.clip(progress / 0.6, 0, 1)
        blend = blend * blend * (3 - 2 * blend)
        height = np.sin(turned) * np.minimum(36, radius * 0.3 + 6)
        return center + radius * np.cos(turned), MIDDLE + dy * (1 - blend) + blend * height

    def resting(image, waiting):
        mask = np.zeros_like(blocks)
        mask[rows[waiting], columns[waiting]] = True
        ink(image, mask.repeat(cell, 0).repeat(cell, 1) & letters)

    disk, field = Hole(420, 19), scatter()
    hold, back, rest = 34, 26, 30
    burst = hold + int((start + length).max()) + 24
    total = burst + back + rest
    frames = []
    for index in range(total):
        image, draw = canvas()
        stars(draw, field, center)
        time = index - hold
        if index < burst:
            gain = 1 + 0.9 * max(0, min(1, (time - 20) / 60))
        else:
            gain = 1 + 4 * math.exp((burst - index) / 4)
        image.alpha_composite(disk.frame(index / total, gain), (center - disk.width // 2, 0))
        if index < burst:
            progress = (time - start) / length
            resting(image, progress <= 0)
            trail = np.array([path(progress - lag) for lag in (0.024, 0.016, 0.008, 0)])
            for item in np.nonzero((progress > 0) & (progress < 1))[0]:
                done = progress[item]
                points = [tuple(point) for point in trail[:, :, item]]
                draw.line(points, fill=GRAY if done < 0.75 else GOLD, width=3 if done < 0.6 else 2)
        else:
            done = min(1, (index - burst + 1) / back)
            if done == 1:
                resting(image, np.ones(count, bool))
            else:
                eased = 1 - (1 - done) ** 3
                xs = (center - 30 + (home_x - center + 30) * eased).astype(int)
                ys = (MIDDLE + dy * eased + math.sin(math.pi * eased) * spread).astype(int)
                for px, py in zip(xs.tolist(), ys.tolist()):
                    draw.rectangle((px, py, px + cell - 1, py + cell - 1), fill=GOLD if done < 0.45 else GRAY)
        frames.append(image)
    return reduced(frames), [600] + [50] * (total - 1)


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def glow(light, stops, colors):
    color = np.stack([np.interp(light, stops, [tone[channel] for tone in colors]) for channel in range(3)], -1)
    alpha = np.where(light * 1.6 - 0.13 > GRAIN, 255, 0)
    return Image.fromarray(np.dstack([color, alpha]).astype("uint8"), "RGBA")


def sprinkle(draw, field, amount=1):
    for index, (x, y, size, color) in enumerate(field):
        if index / len(field) < amount:
            draw.rectangle((int(x), int(y), int(x) + size - 1, int(y) + size - 1), fill=color)


def eclipse(settings):
    word = fit(settings.name, 62, 660, 66)
    radius, gap = 33, 74
    span = radius * 2 + gap + word.width
    center = (WIDTH - span) / 2 + radius
    left, top = round(center + radius + gap), round(MIDDLE - word.height / 2)
    letters = np.zeros((HEIGHT, WIDTH), "uint8")
    letters[top:top + word.height, left:left + word.width] = np.asarray(word)
    far = np.hypot(X - center, Y - MIDDLE)
    turn = np.arctan2(Y - MIDDLE, X - center)
    random = np.random.default_rng(12)
    waves = [(k, random.uniform(0, TURN), random.uniform(0.5, 1) / k ** 0.5) for k in (2, 3, 5, 8, 13, 21, 34)]
    spots = sum(np.sin(X * random.uniform(0.2, 0.6) + Y * random.uniform(-0.6, 0.6) + random.uniform(0, TURN)) for _ in range(6)) / 6
    field = [star for star in scatter() if abs(star[0] - center) > radius + 40]
    path = [("in", 62), ("total", 66), ("out", 62), ("rest", 14)]
    frames, durations = [], []
    clock = 0
    for phase, count in path:
        for index in range(count):
            part = index / count
            offset = {"in": 82 * (1 - part), "total": 0, "out": -82 * part, "rest": -200}[phase]
            if phase == "in":
                dark = float(smooth((part - 0.72) / 0.28))
            elif phase == "total":
                dark = 1
            else:
                dark = float(1 - smooth(part / 0.25)) if phase == "out" else 0
            image, draw = canvas()
            sprinkle(draw, field, dark)
            streams = sum(size * np.cos(k * turn + shift + 0.5 * math.sin(clock / 14 + k)) for k, shift, size in waves)
            reach = np.maximum(far / radius, 1)
            shine = dark * np.clip(reach ** (-2.7 + 0.9 * np.cos(turn) ** 2) * (0.85 + 0.2 * streams), 0, 1)
            shine[far < radius] = 0
            image.alpha_composite(glow(shine, [0, 0.15, 0.45, 1], [(70, 60, 48), (150, 122, 84), (224, 190, 130), (255, 248, 226)]))
            moon = np.hypot(X - center - offset, Y - MIDDLE) < radius + 0.6
            sun = (far < radius) & ~moon
            heat = np.sqrt(np.clip(1 - (far / radius) ** 2, 0, 1)) * 0.75 + 0.25 + spots * 0.12
            face = np.zeros((HEIGHT, WIDTH, 4), "uint8")
            for channel, (low, high) in enumerate(((196, 255), (92, 214), (30, 128))):
                face[..., channel] = np.clip(low + (high - low) * heat, 0, 255)
            face[..., 3] = np.where(sun, 255, 0)
            shade = moon & (far < radius)
            face[shade] = (0, 0, 0, 255)
            image.alpha_composite(Image.fromarray(face, "RGBA"))
            bead = (phase == "total" and (index < 5 or index >= count - 5))
            if bead:
                side = 1 if index >= count - 5 else -1
                power = 1 - (min(index, count - 1 - index) / 5)
                flare = power * np.exp(-np.hypot(X - center - side * radius * 0.95, Y - MIDDLE + 6) / 7)
                image.alpha_composite(glow(np.clip(flare * 1.7, 0, 1), [0, 0.3, 1], [(200, 150, 80), (255, 226, 160), (255, 255, 250)]))
            if phase == "total":
                front = center + radius + (part / 0.3) * (span + 60)
                back = center + radius + ((part - 0.78) / 0.22) * (span + 60)
                lit = (X < front) & (X > back) & (letters > 120)
                near = np.clip(1 - np.abs(X - front) / 90, 0, 1) if part < 0.45 else np.zeros_like(X)
                tint = np.zeros((HEIGHT, WIDTH, 4), "uint8")
                for channel, (cold, hot) in enumerate(((200, 255), (166, 240), (104, 206))):
                    tint[..., channel] = cold + (hot - cold) * near
                tint[..., 3] = np.where(lit, 255, 0)
                image.alpha_composite(Image.fromarray(tint, "RGBA"))
            frames.append(image)
            durations.append(60)
            clock += 1
    durations[-1] = 500
    start = 62 + 26
    frames = reduced(frames)
    return frames[start:] + frames[:start], durations[start:] + durations[:start]
