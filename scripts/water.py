import math

import numpy as np
from PIL import Image, ImageDraw

from lettering import fit
from space import GRAY, HEIGHT, MIDDLE, TURN, WIDTH, reduced, smooth


def layer(word, left, top):
    page = Image.new("L", (WIDTH, HEIGHT))
    page.paste(word, (round(left), round(top)))
    return page


def koi(settings):
    word = fit(settings.name, 74, 860, 74)
    page = np.asarray(layer(word, (WIDTH - word.width) / 2, MIDDLE - word.height / 2)).astype(float)
    across, tall = WIDTH // 2, HEIGHT // 2
    gy, gx = np.mgrid[0:tall, 0:across].astype(float)
    map_x, map_y = gx.copy(), gy.copy()
    u, v = np.zeros((tall, across)), np.zeros((tall, across))
    kx = np.fft.fftfreq(across) * TURN
    ky = np.fft.fftfreq(tall * 2) * TURN
    square = kx[None, :] ** 2 + ky[:, None] ** 2
    square[0, 0] = 1

    def sample(field, x, y):
        x, y = np.clip(x, 0, across - 1.001), np.clip(y, 0, tall - 1.001)
        column, row = x.astype(int), y.astype(int)
        a, b = x - column, y - row
        return (field[row, column] * (1 - a) + field[row, column + 1] * a) * (1 - b) + (field[row + 1, column] * (1 - a) + field[row + 1, column + 1] * a) * b

    def still(u, v):
        full_u = np.fft.fft2(np.vstack([u, u[::-1]]))
        full_v = np.fft.fft2(np.vstack([v, -v[::-1]]))
        push = (kx[None, :] * full_u + ky[:, None] * full_v) / square
        return np.real(np.fft.ifft2(full_u - kx[None, :] * push))[:tall], np.real(np.fft.ifft2(full_v - ky[:, None] * push))[:tall]

    def spine(time):
        head = -30 + time * 6.2
        points = []
        for part in np.linspace(0, 1, 26):
            back = head - part * 66
            wave = (0.8 + 7.5 * part ** 1.8) * math.sin(time * 0.62 - part * 4.4)
            points.append((back, 24 + 5 * math.sin(back / 75 + 0.6) + wave))
        return points

    def fish(image, points):
        draw = ImageDraw.Draw(image)
        spots = np.array(points) * 2
        ahead = np.gradient(spots, axis=0)
        ahead /= np.hypot(ahead[:, 0], ahead[:, 1])[:, None]
        side = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
        part = np.linspace(0, 1, len(spots))
        girth = 12.5 * np.sqrt(np.clip(part / 0.16, 0, 1)) * (1 - 0.86 * np.clip((part - 0.2) / 0.62, 0, 1) ** 1.15)
        body = 21
        for sign in (1, -1):
            root = spots[6] + side[6] * sign * girth[6] * 0.8
            tip = root - ahead[6] * -15 + side[6] * sign * 15
            draw.polygon([tuple(root + ahead[6] * -4), tuple(tip), tuple(tip + ahead[6] * 9 - side[6] * sign * 2), tuple(root + ahead[6] * 9)], fill=(196, 188, 172, 255))
        root, end = spots[20], spots[25]
        for sign in (1, -1):
            draw.polygon([tuple(root), tuple(end + side[25] * sign * 13 + ahead[25] * 10), tuple(end + side[25] * sign * 3)], fill=(226, 120, 72, 255))
        outline = [tuple(spots[i] + side[i] * girth[i]) for i in range(body)] + [tuple(spots[i] - side[i] * girth[i]) for i in range(body - 1, -1, -1)]
        draw.polygon(outline, fill=(238, 232, 216, 255))
        patch = Image.new("RGBA", image.size)
        pen = ImageDraw.Draw(patch)
        for at, wide, drift in ((2, 9, 2), (8, 12, -5), (9, 8, 3), (15, 8, 2)):
            x, y = spots[at] + side[at] * drift
            pen.ellipse((x - wide * 1.2, y - wide * 0.8, x + wide * 1.2, y + wide * 0.8), fill=(218, 88, 40, 255))
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        image.paste(patch, (0, 0), Image.fromarray(np.minimum(np.asarray(mask), np.asarray(patch.getchannel("A")))))
        for sign in (1, -1):
            x, y = spots[2] + side[2] * sign * girth[2] * 0.72
            draw.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(20, 18, 16, 255))

    def picture(points=None):
        big_x = np.asarray(Image.fromarray(map_x.astype("float32")).resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)) * 2 + 0.5
        big_y = np.asarray(Image.fromarray(map_y.astype("float32")).resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)) * 2 + 0.5
        ink = page[np.clip(np.round(big_y), 0, HEIGHT - 1).astype(int), np.clip(np.round(big_x), 0, WIDTH - 1).astype(int)] > 118
        image = Image.new("RGBA", (WIDTH, HEIGHT))
        image.paste(GRAY, (0, 0), Image.fromarray(np.where(ink, 255, 0).astype("uint8")))
        if points is not None:
            fish(image, points)
        return image

    frames, durations = [picture()], [1500]
    before = np.array(spine(0))
    for time in range(1, 150):
        points = np.array(spine(time))
        if time < 122:
            for index in range(1, 25):
                x, y = points[index]
                dx, dy = points[index] - before[index]
                reach = 6.5 if index < 14 else 8
                near = np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / reach ** 2)
                pull = 0.55 if index < 16 else 0.75
                u += (dx * 0.8 - u) * near * pull * 0.5
                v += (dy * 1.5 - v) * near * pull
        before = points
        u, v = still(u, v)
        back_x, back_y = gx - u, gy - v
        u, v = sample(u, back_x, back_y) * 0.975, sample(v, back_x, back_y) * 0.975
        map_x, map_y = sample(map_x, back_x, back_y), sample(map_y, back_x, back_y)
        frames.append(picture(points if points[-1][0] < across + 20 else None))
        durations.append(60)
    durations[-1] = 500
    bent_x, bent_y = map_x.copy(), map_y.copy()
    for step in range(1, 46):
        part = float(smooth(step / 45))
        swirl = 1 - part
        map_x, map_y = gx + (bent_x - gx) * swirl, gy + (bent_y - gy) * swirl
        frames.append(picture())
        durations.append(60)
    return reduced(frames), durations
