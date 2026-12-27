import numpy as np
from PIL import Image

from lettering import fit, reading
from space import DIM, GRAY, HEIGHT, MIDDLE, WIDTH, reduced, smooth


def arnold(settings):
    wide, tall, cell = 624, 48, 2
    word = fit(settings.name, 170, 1040, 80)
    page = Image.new("L", (wide * cell, tall * cell))
    page.paste(word, ((wide * cell - word.width) // 2, round(MIDDLE - word.height / 2)))
    solid = np.asarray(page.resize((wide, tall), Image.Resampling.BOX)) > 110
    y, x = np.nonzero(solid)
    frames, durations = [], []

    def show(pause, px, py):
        color = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        across = np.round(px * cell).astype(int) % (wide * cell) + 12
        down = np.round(py * cell).astype(int) % (tall * cell)
        for dy in range(cell):
            for dx in range(cell):
                color[(down + dy) % HEIGHT, np.minimum(across + dx, WIDTH - 1)] = GRAY
        frames.append(Image.fromarray(color, "RGBA"))
        durations.append(pause)

    show(1800, x, y)
    for _ in range(6):
        pace = 13
        push = 13 * (y - tall // 2)
        for step in range(1, pace + 1):
            show(50, x + push * float(smooth(step / pace)), y)
        x = (x + push) % wide
        lift = (3 * (x - wide // 2) + tall // 2) % tall - tall // 2
        for step in range(1, pace + 1):
            show(50, x, y + lift * float(smooth(step / pace)))
        y = (y + lift) % tall
        show(220, x, y)
    return reduced(frames), durations


def weave(settings):
    count, thick = 12, 7
    word = fit(settings.name, 170, 520, count * thick)
    solid = np.zeros((count * thick, word.width), bool)
    head = (count * thick - word.height) // 2
    solid[head:head + word.height] = np.asarray(word) > 120
    mirror = reading(settings.name) == "rtl"
    if mirror:
        solid = solid[:, ::-1]
    random = np.random.default_rng(5)
    order = [int(item) for item in random.permutation(count)]
    layers = [list(order)]
    while order != sorted(order) or len(layers) < 2:
        start = len(layers) % 2
        for spot in range(start, count - 1, 2):
            if order[spot] > order[spot + 1]:
                order[spot], order[spot + 1] = order[spot + 1], order[spot]
        layers.append(list(order))
        if len(layers) > count + 2:
            break
    rest = 1160 - word.width
    first, pitch = 40, (rest - 60) / (len(layers) - 1)
    ranks = np.array([[layer.index(item) for item in range(count)] for layer in layers], float)
    spots = np.arange(WIDTH)
    stage = np.clip((spots - first) / pitch, 0, len(layers) - 1.0001)
    base = stage.astype(int)
    blend = smooth(np.clip((stage - base - 0.12) / 0.76, 0, 1))
    tracks = ranks[base] * (1 - blend[:, None]) + ranks[base + 1] * blend[:, None]
    top = 6 + np.round(tracks * thick).astype(int)
    backdrop = np.zeros((HEIGHT, WIDTH, 4), "uint8")
    for item in range(count):
        backdrop[top[:, item] + 3, spots] = DIM
    home = WIDTH - 60 - word.width
    frames, durations = [], []

    def show(pause, left):
        color = backdrop.copy()
        left = round(left)
        for item in range(count):
            for line in range(thick):
                ink = np.nonzero(solid[item * thick + line])[0] + left
                ink = ink[(ink >= 0) & (ink < WIDTH)]
                color[top[ink, item] + line, ink] = GRAY
        if mirror:
            color = color[:, ::-1]
        frames.append(Image.fromarray(color.copy(), "RGBA"))
        durations.append(pause)

    show(2000, home)
    for step in range(1, 17):
        show(50, home + (WIDTH - home + 10) * (step / 16) ** 2)
    total = 150
    for step in range(total + 1):
        part = step / total
        show(50, -word.width + (home + word.width) * (1 - (1 - part) ** 1.35))
    return reduced(frames), durations


def critters(settings):
    cell = 3
    wide, tall = WIDTH // cell, HEIGHT // cell
    word = fit(settings.name, 170, 1040, 80)
    page = Image.new("L", (WIDTH, HEIGHT))
    page.paste(word, ((WIDTH - word.width) // 2, round(MIDDLE - word.height / 2)))
    alive = np.asarray(page.resize((wide, tall), Image.Resampling.BOX)) > 110
    frames, durations = [], []
    states = [alive]
    for step in range(100):
        shift = step % 2
        world = np.roll(alive, (-shift, -shift), (0, 1))
        block = world.reshape(tall // 2, 2, wide // 2, 2).transpose(0, 2, 1, 3)
        total = block.sum((2, 3))
        after = np.where((total == 2)[..., None, None], block, ~block)
        after = np.where((total == 3)[..., None, None], after[:, :, ::-1, ::-1], after)
        world = after.transpose(0, 2, 1, 3).reshape(tall, wide)
        alive = np.roll(world, (shift, shift), (0, 1))
        states.append(alive if step % 2 else ~alive)

    def show(pause, state):
        big = np.kron(state, np.ones((cell, cell), bool))
        color = np.zeros((HEIGHT, WIDTH, 4), "uint8")
        color[big] = GRAY
        frames.append(Image.fromarray(color, "RGBA"))
        durations.append(pause)

    show(1700, states[0])
    for state in states[1:]:
        show(60, state)
    show(500, states[-1])
    for state in states[-2:0:-1]:
        show(60, state)
    return reduced(frames), durations
