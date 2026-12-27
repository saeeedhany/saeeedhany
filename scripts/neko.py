import json
import math
import os
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

from moon import MONTH, moon_age, moon_disc, moon_surface

SHEET = Path(__file__).resolve().parent.parent / "assets" / "oneko.gif"
GRAY = (139, 138, 132, 255)
DIM = (98, 97, 92, 255)
GOLD = (200, 156, 80, 255)
POSES = {
    "idle": [(3, 3)],
    "alert": [(7, 3)],
    "scratch": [(5, 0), (6, 0)],
    "tired": [(3, 2)],
    "sleep": [(2, 0), (2, 1)],
    "east": [(3, 0), (3, 1)],
    "west": [(4, 2), (4, 3)],
    "push_east": [(2, 2), (2, 3)],
    "push_west": [(4, 0), (4, 1)],
}
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
contributionCalendar { weeks { contributionDays { contributionCount } } } } } }"""


def cat(scale):
    sheet = Image.open(SHEET).convert("RGBA")
    side = 32 * scale
    return {
        pose: [
            sheet.crop((x * 32, y * 32, x * 32 + 32, y * 32 + 32)).resize((side, side), Image.Resampling.NEAREST)
            for x, y in cells
        ]
        for pose, cells in POSES.items()
    }


def place(frame, sprite, x, y):
    x, y = int(x), int(y)
    left, top = max(0, -x), max(0, -y)
    if left < sprite.width and top < sprite.height and x < frame.width and y < frame.height:
        frame.alpha_composite(sprite, (max(0, x), max(0, y)), (left, top))


def yarn(day):
    width, height, radius = 1272, 102, 40
    poses, age, home = cat(3), moon_age(day), 12
    start, distance = 160, 6 * math.pi * radius
    base = moon_surface(radius)
    frames, durations = [], []
    state = {"moon": start, "passed": 0, "turn": 0}

    def show(pose, index, x, pause):
        frame = Image.new("RGBA", (width, height))
        sprites = poses[pose]
        place(frame, sprites[index % len(sprites)], x, 4)
        surface = moon_surface(radius, state["turn"]) if state["turn"] else base
        disc = moon_disc(surface, radius, age + state["passed"])
        place(frame, disc, state["moon"] - radius, height - 2 * radius - 3)
        frames.append(frame)
        durations.append(pause * 10)

    def roll(travelled, passed):
        state.update(moon=start + travelled, turn=travelled / radius, passed=passed)

    for index in range(5):
        show("sleep", index, home, 45)
    show("alert", 0, home, 60)
    show("idle", 0, home, 30)
    for index in range(6):
        show("push_east", index, home + 14, 11)
    x = home
    for step in range(1, 51):
        eased = 1 - (1 - step / 50) ** 2
        roll(distance * eased, MONTH / 2 * eased)
        limit = state["moon"] - radius - 92
        if step > 5:
            x = min(x + 17, limit)
        show("east" if x < limit - 1 or step < 44 else "idle", step // 2, x, 6)
    show("idle", 0, x, 50)
    far = state["moon"] + radius - 4
    while x < far:
        x += 17
        show("east", len(frames) // 2, x, 6)
    show("alert", 0, x, 35)
    for index in range(6):
        show("push_west", index, x - 10, 11)
    for step in range(1, 51):
        eased = 1 - (1 - step / 50) ** 2
        roll(distance * (1 - eased), MONTH / 2 * (1 + eased))
        if step > 5:
            x = max(x - 17, state["moon"] + radius - 4)
        show("west" if step < 44 else "idle", step // 2, x, 6)
    roll(0, 0)
    show("idle", 0, x, 50)
    while x > home:
        x = max(home, x - 13)
        show("west", len(frames) // 2, x, 7)
    show("tired", 0, home, 80)
    return frames, durations


def contributions():
    login = os.environ.get("GITHUB_REPOSITORY_OWNER", "saeeedhany")
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['TOKEN']}", "Content-Type": "application/json"}
    request = urllib.request.Request("https://api.github.com/graphql", body, headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        user = json.load(response)["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks][-53:]


def year(day):
    width, height = 1272, 104
    poses, weeks = cat(2), contributions()
    count, busiest = len(weeks), max(max(weeks), 1)
    step = width // count
    heights = [2 + round(36 * math.sqrt(week / busiest)) for week in weeks]
    skyline = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(skyline)
    for index, tall in enumerate(heights):
        color = GOLD if index == count - 1 else GRAY if tall > 20 else DIM
        draw.rectangle((index * step, height - tall, index * step + step - 5, height - 1), fill=color)
    frames, durations = [], []

    def ground(x):
        under = [tall for index, tall in enumerate(heights) if index * step < x + 44 and (index + 1) * step > x + 20]
        return height - max(under, default=2)

    def show(pose, index, x, y, pause):
        frame = skyline.copy()
        sprites = poses[pose]
        place(frame, sprites[index % len(sprites)], x, y - 63 + (7 if pose == "east" else 1))
        frames.append(frame)
        durations.append(pause * 10)

    bed = min((count - 1) * step + step // 2 - 32, width - 60)
    y = ground(bed)
    for index in range(6):
        show("sleep", index, bed, y, 45)
    show("alert", 0, bed, y, 60)
    x = bed
    while x < width + 8:
        x += 8
        show("east", len(frames) // 2, x, y if x + 20 < width else y + 6, 6)
    x, y, fall = -64, ground(0), 0
    while x < bed:
        x = min(bed, x + 8)
        floor = min(ground(x), ground(x + 14))
        if y > floor + 3:
            y = max(floor, y - max(4, (y - floor) * 0.55))
        elif y < floor:
            fall += 2.2
            y = min(floor, y + fall)
        if y >= floor:
            fall = 0
        show("east", len(frames) // 2, x, y, 6)
        if len(frames) % 61 == 0:
            show("idle", 0, x, y, 60)
    y = ground(bed)
    show("idle", 0, bed, y, 50)
    for index in range(6):
        show("scratch", index, bed, y, 12)
    show("tired", 0, bed, y, 80)
    return frames, durations
