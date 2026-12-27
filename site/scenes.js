const GRAY = "#8b8a84";
const DIM = "#62615c";
const GOLD = "#c89c50";
const TURN = Math.PI * 2;
const SHADOW = 17;
const BEND = 26;

const sprites = {};
for (const [key, source] of Object.entries({ near: "site/near.webp", wide: "site/wide.webp", horse: "site/horse.png", tea: "site/tea.png" })) {
  sprites[key] = new Image();
  sprites[key].src = source;
}

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

function chance(seed) {
  let state = seed;
  const next = () => {
    state = (state + 0x6d2b79f5) | 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
  next.between = (low, high) => low + next() * (high - low);
  next.normal = (middle, spread) => middle + spread * Math.sqrt(-2 * Math.log(1 - next())) * Math.cos(TURN * next());
  return next;
}

function sheet(width, height) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

const isArabic = (text) => /\p{Script=Arabic}/u.test(text);
const direction = (text) => (/^[^\p{L}]*\p{Script=Arabic}/u.test(text) ? "rtl" : "ltr");

function fit(text, size, width, height, family = "Aref Ruqaa") {
  const probe = sheet(1, 1).getContext("2d");
  let box;
  for (; size >= 8; size--) {
    probe.font = `700 ${size}px "${family}"`;
    probe.direction = direction(text);
    probe.textAlign = "left";
    box = probe.measureText(text);
    if (box.actualBoundingBoxLeft + box.actualBoundingBoxRight <= width
      && box.actualBoundingBoxAscent + box.actualBoundingBoxDescent <= height) break;
  }
  const across = Math.max(1, Math.ceil(box.actualBoundingBoxLeft + box.actualBoundingBoxRight));
  const tall = Math.max(1, Math.ceil(box.actualBoundingBoxAscent + box.actualBoundingBoxDescent));
  const image = sheet(across, tall);
  const pen = image.getContext("2d", { willReadFrequently: true });
  pen.font = probe.font;
  pen.direction = probe.direction;
  pen.textAlign = "left";
  pen.fillStyle = GRAY;
  pen.fillText(text, box.actualBoundingBoxLeft, box.actualBoundingBoxAscent);
  const pixels = pen.getImageData(0, 0, across, tall).data;
  const alpha = new Uint8Array(across * tall);
  for (let index = 0; index < alpha.length; index++) alpha[index] = pixels[index * 4 + 3];
  return { image, alpha, width: across, height: tall };
}

function scatter() {
  const random = chance(3);
  return Array.from({ length: 150 }, () => ({
    x: random.between(-40, 1312),
    y: random.between(-14, 110),
    size: [1, 1, 1, 2, 2, 3][Math.floor(random() * 6)],
    color: random() < 0.75 ? GRAY : DIM,
  }));
}

function stars(pen, field, center, drift = 0) {
  for (const star of field) {
    const x = ((((star.x + 40 - drift) % 1352) + 1352) % 1352) - 40;
    const dx = x - center;
    const dy = star.y - 48;
    const distance = Math.hypot(dx, dy) + 1e-6;
    const root = Math.sqrt(distance * distance + 4 * BEND * BEND);
    const stretch = Math.min(5, Math.floor((BEND / distance) * 2.2));
    for (const image of [(distance + root) / 2, (distance - root) / 2]) {
      const radius = Math.abs(image);
      if (radius < SHADOW + 2) continue;
      const px = center + (dx / distance) * image;
      const py = 48 + (dy / distance) * image;
      if (stretch) {
        const angle = Math.atan2(py - 48, px - center);
        pen.beginPath();
        pen.arc(center, 48, radius, angle - stretch * 0.085, angle + stretch * 0.085);
        pen.strokeStyle = star.color;
        pen.lineWidth = Math.max(1, star.size - 1);
        pen.stroke();
      } else {
        pen.fillStyle = star.color;
        pen.fillRect(Math.floor(px), Math.floor(py), star.size, star.size);
      }
    }
  }
}

function disk(pen, sprite, width, center, frame, glow = 0) {
  if (!sprite.complete || !sprite.naturalWidth) return;
  const top = (Math.floor(frame) % 100) * 96;
  pen.drawImage(sprite, 0, top, width, 96, center - width / 2, 0, width, 96);
  if (glow <= 0) return;
  pen.save();
  pen.globalCompositeOperation = "lighter";
  pen.globalAlpha = Math.min(1, glow);
  pen.drawImage(sprite, 0, top, width, 96, center - width / 2, 0, width, 96);
  pen.restore();
}

function* hole(pen) {
  const field = scatter();
  for (let index = 0; ; index = (index + 1) % 100) {
    pen.clearRect(0, 0, 1272, 96);
    stars(pen, field, 636, index * 13.52);
    disk(pen, sprites.wide, 560, 636, index);
    yield 60;
  }
}

function* lens(pen, name) {
  const word = fit(name, 66, 880, 72);
  const field = scatter();
  const left = Math.round(636 - word.width / 2);
  const top = Math.round(48 - word.height / 2);
  const layer = sheet(1272, 96);
  const ink = layer.getContext("2d");
  const pixels = ink.createImageData(1272, 96);
  const read = (x, y) => (x < 0 || y < 0 || x >= word.width || y >= word.height ? 0 : word.alpha[y * word.width + x]);
  for (let index = 20; ; index = (index + 1) % 170) {
    const center = -110 + (1492 * index) / 170;
    for (let y = 0, at = 0; y < 96; y++) {
      for (let x = 0; x < 1272; x++, at += 4) {
        const dx = x + 0.5 - center;
        const dy = y + 0.5 - 48;
        const square = dx * dx + dy * dy + 1e-6;
        const pull = 1 - (BEND * BEND) / square;
        const fromX = center + dx * pull - left - 0.5;
        const fromY = 48 + dy * pull - top - 0.5;
        const column = Math.floor(fromX);
        const row = Math.floor(fromY);
        const u = fromX - column;
        const v = fromY - row;
        pixels.data[at] = 139;
        pixels.data[at + 1] = 138;
        pixels.data[at + 2] = 132;
        pixels.data[at + 3] = square < SHADOW * SHADOW ? 0
          : (read(column, row) * (1 - u) + read(column + 1, row) * u) * (1 - v)
            + (read(column, row + 1) * (1 - u) + read(column + 1, row + 1) * u) * v;
      }
    }
    ink.putImageData(pixels, 0, 0);
    pen.clearRect(0, 0, 1272, 96);
    stars(pen, field, center);
    pen.drawImage(layer, 0, 0);
    pen.beginPath();
    pen.arc(center, 48, SHADOW + 1, 0, TURN);
    pen.fillStyle = "#000";
    pen.fill();
    pen.strokeStyle = "#fadaa0";
    pen.lineWidth = 2;
    pen.stroke();
    yield 60;
  }
}

function* eaten(pen, name) {
  const word = fit(name, 66, 690, 72);
  const left = Math.round(386 - word.width / 2);
  const top = Math.round(48 - word.height / 2);
  const field = scatter();
  const random = chance(6);
  const bits = [];
  for (let y = 0; y < word.height; y += 2) {
    for (let x = 0; x < word.width; x += 2) {
      if (word.alpha[y * word.width + x] > 110) bits.push({ x: left + x, y: top + y, row: y, column: x });
    }
  }
  const last = Math.max(...bits.map((bit) => bit.x), 0);
  const rate = Math.min(0.28, 60 / Math.max(1, word.width));
  let end = 0;
  for (const bit of bits) {
    bit.start = (last - bit.x) * rate + random.between(0, 12);
    bit.length = random.between(42, 54);
    bit.swirl = random.between(3.5, 7);
    bit.spread = random.between(-35, 35);
    bit.far = Math.hypot(bit.x - 930, bit.y - 48);
    bit.angle = Math.atan2(bit.y - 48, bit.x - 930);
    end = Math.max(end, bit.start + bit.length);
  }
  const path = (bit, progress) => {
    const u = clamp(progress, 0, 1);
    const radius = 24 + (bit.far - 24) * (1 - u ** 2.4);
    const angle = bit.angle + bit.swirl * u ** 7;
    let blend = clamp(u / 0.6, 0, 1);
    blend = blend * blend * (3 - 2 * blend);
    const height = Math.sin(angle) * Math.min(36, radius * 0.3 + 6);
    return [930 + radius * Math.cos(angle), 48 + (bit.y - 48) * (1 - blend) + blend * height];
  };
  const burst = 34 + Math.ceil(end) + 24;
  const total = burst + 56;
  for (let index = 0; ; index = (index + 1) % total) {
    const time = index - 34;
    const glow = index < burst ? 0.3 * clamp((time - 20) / 60, 0, 1) : Math.exp((burst - index) / 5);
    pen.clearRect(0, 0, 1272, 96);
    stars(pen, field, 930);
    disk(pen, sprites.near, 420, 930, index * 0.5, glow);
    const done = (index - burst + 1) / 26;
    if (time <= 0 || done >= 1) {
      pen.drawImage(word.image, left, top);
    } else if (index < burst) {
      const trails = [[GRAY, 3, []], [GRAY, 2, []], [GOLD, 2, []]];
      for (const bit of bits) {
        const progress = (time - bit.start) / bit.length;
        if (progress <= 0) pen.drawImage(word.image, bit.column, bit.row, 2, 2, bit.x, bit.y, 2, 2);
        else if (progress < 1) trails[progress < 0.6 ? 0 : progress < 0.75 ? 1 : 2][2].push([bit, progress]);
      }
      for (const [color, width, moving] of trails) {
        pen.beginPath();
        for (const [bit, progress] of moving) {
          pen.moveTo(...path(bit, progress - 0.024));
          for (const lag of [0.016, 0.008, 0]) pen.lineTo(...path(bit, progress - lag));
        }
        pen.strokeStyle = color;
        pen.lineWidth = width;
        pen.stroke();
      }
    } else {
      const eased = 1 - (1 - done) ** 3;
      pen.fillStyle = done < 0.45 ? GOLD : GRAY;
      for (const bit of bits) {
        pen.fillRect(900 + (bit.x - 900) * eased, 48 + (bit.y - 48) * eased + Math.sin(Math.PI * eased) * bit.spread, 2, 2);
      }
    }
    yield index === 0 ? 600 : 50;
  }
}

function* sand(pen, name) {
  const word = fit(name, 84, 440, 46);
  const width = word.width + 4;
  const height = 50;
  const random = chance(4);
  const first = new Uint8Array(width * height);
  const release = new Float32Array(width * height);
  const rate = Math.min(0.32, 60 / width);
  for (let y = 0; y < word.height; y++) {
    for (let x = 0; x < word.width; x++) {
      if (word.alpha[y * word.width + x] < 128) continue;
      const at = (y + 2) * width + x + 2;
      first[at] = 1;
      release[at] = (x + 2) * rate + (height - y - 2) * 0.25 + random() * 9;
    }
  }
  const small = sheet(width, height);
  const ink = small.getContext("2d");
  const pixels = ink.createImageData(width, height);
  const show = (grains) => {
    for (let at = 0; at < grains.length; at++) pixels.data.set([139, 138, 132, grains[at] ? 255 : 0], at * 4);
    ink.putImageData(pixels, 0, 0);
    pen.clearRect(0, 0, 1696, 150);
    pen.imageSmoothingEnabled = false;
    pen.drawImage(small, 0, 0, width * 3, 150);
  };
  while (true) {
    const grains = first.slice();
    const past = [];
    show(grains);
    yield 1800;
    for (let time = 0; time < 400; time++) {
      let waiting = false;
      let moved = false;
      for (let at = 0; at < grains.length; at++) {
        if (grains[at] !== 1) continue;
        if (release[at] <= time) grains[at] = 2;
        else waiting = true;
      }
      for (let pass = 0; pass < 2; pass++) {
        for (let y = height - 2; y >= 0; y--) {
          for (let x = 0; x < width; x++) {
            const at = y * width + x;
            if (grains[at] !== 2) continue;
            const side = x + (random() < 0.5 ? -1 : 1);
            const spot = !grains[at + width] ? at + width
              : side >= 0 && side < width && !grains[(y + 1) * width + side] ? (y + 1) * width + side : -1;
            if (spot < 0) continue;
            grains[at] = 0;
            grains[spot] = 2;
            moved = true;
          }
        }
      }
      past.push(grains.slice());
      show(grains);
      yield 60;
      if (!waiting && !moved) break;
    }
    yield 1100;
    for (let index = past.length - 1; index >= 0; index -= 2) {
      show(past[index]);
      yield 40;
    }
  }
}

function* smash(pen, name) {
  const word = fit(name, 68, 480, 42);
  const random = chance(3);
  const homes = [];
  for (let y = 0; y < word.height; y++) {
    for (let x = 0; x < word.width; x++) {
      if (word.alpha[y * word.width + x] > 127) homes.push([x + Math.floor((636 - word.width) / 2), y + 46 - word.height]);
    }
  }
  const low = Math.min(...homes.map((home) => home[0]), 636);
  const wide = Math.max(1, word.width);
  const show = (grains, x = null, step = 0) => {
    pen.clearRect(0, 0, 1272, 96);
    pen.fillStyle = GRAY;
    for (const grain of grains) pen.fillRect(Math.round(grain.x) * 2, Math.round(grain.y) * 2, 2, 2);
    if (x !== null) pen.drawImage(sprites.horse, (step % 15) * 156, 0, 156, 88, x, 6, 156, 88);
  };
  while (true) {
    const grains = homes.map(([x, y]) => ({ x, y, vx: 0, vy: 0, state: 0 }));
    const piles = new Uint8Array(636);
    show(grains);
    yield 2000;
    for (let step = 0, x = -156; step < 110 || (step < 300 && grains.some((grain) => grain.state === 1)); step++, x += 17) {
      const nose = (x + 145) / 2;
      for (const grain of grains) {
        if (grain.state === 0 && grain.x < nose) {
          grain.state = 1;
          grain.vx = random.normal(3.4, 1.5);
          grain.vy = 1.15 * (Math.log(1 - random()) + Math.log(1 - random()));
        }
        if (grain.state !== 1) continue;
        grain.vy += 0.24;
        grain.vx *= 0.985;
        grain.x += grain.vx;
        grain.y += grain.vy;
        let column = Math.floor(grain.x);
        if (column < 0 || column >= 636) {
          grain.state = 2;
          continue;
        }
        if (grain.y < 47 - piles[column]) continue;
        for (const side of [1, -1, 2, -2]) {
          if (column + side >= 0 && column + side < 636 && piles[column + side] < piles[column] - 1) {
            column += side;
            break;
          }
        }
        grain.x = column;
        grain.y = 47 - piles[column]++;
        grain.state = 2;
      }
      show(grains, x < 1272 ? x : null, step);
      yield 50;
    }
    yield 900;
    const fallen = grains.map((grain) => [grain.x, grain.y, random() * 10]);
    for (let step = 1; step < 58; step++) {
      grains.forEach((grain, index) => {
        const [fromX, fromY, late] = fallen[index];
        const [toX, toY] = homes[index];
        const part = clamp((step - ((toX - low) / wide) * 22 - late) / 24, 0, 1);
        const eased = part * part * (3 - 2 * part);
        grain.x = fromX + (toX - fromX) * eased;
        grain.y = fromY + (toY - fromY) * eased - Math.sin(Math.PI * part) * 6;
      });
      show(grains);
      yield 50;
    }
  }
}

function* dvd(pen, name) {
  const word = isArabic(name) ? fit(name, 46, 640, 33) : fit(name, 40, 640, 33, "0xProto");
  const width = word.width + 6;
  const colors = [GRAY, "#c49648", "#708cd6", "#c45c4c", "#5ca078", "#ba7098"];
  const logos = Object.fromEntries([...colors, "#e2ded0"].map((color) => {
    const logo = sheet(width, 48);
    const ink = logo.getContext("2d");
    ink.drawImage(word.image, 3, 33 - word.height);
    ink.globalCompositeOperation = "source-in";
    ink.fillStyle = color;
    ink.fillRect(0, 0, width, 48);
    ink.globalCompositeOperation = "source-over";
    ink.beginPath();
    ink.ellipse(width / 2, 41, width / 2 - 6, 6, 0, 0, TURN);
    ink.ellipse(width / 2, 41, 8, 2, 0, 0, TURN);
    ink.fill("evenodd");
    return [color, logo];
  }));
  const bounce = (index, period) => 1 - Math.abs((index % (2 * period)) / period - 1);
  for (let index = 0, turn = 0; ; index = (index + 1) % 420) {
    if (index % 70 === 0 || index % 30 === 0) turn = (turn + 1) % colors.length;
    const corner = index % 210;
    const color = corner < 10 && corner % 2 === 0 ? (corner % 4 ? "#e2ded0" : colors[1]) : colors[turn];
    pen.clearRect(0, 0, 1272, 96);
    pen.drawImage(logos[color], Math.round((1272 - width) * bounce(index, 70)), Math.round(48 * bounce(index, 30)));
    yield corner === 0 ? 450 : 60;
  }
}

function* eclipse(pen, name) {
  const word = fit(name, 62, 660, 66);
  const radius = 33;
  const span = 140 + word.width;
  const center = (1272 - span) / 2 + radius;
  const left = Math.round(center + 107);
  const top = Math.round(48 - word.height / 2);
  const reach = 250;
  const width = reach * 2;
  const from = Math.round(center) - reach;
  const random = chance(12);
  const waves = [2, 3, 5, 8, 13, 21, 34].map((count) => ({ count, shift: random.between(0, TURN), size: random.between(0.5, 1) / Math.sqrt(count) }));
  const field = scatter().filter((star) => Math.abs(star.x - center) > radius + 40);
  const cells = width * 96;
  const fade = new Float32Array(cells);
  const cosines = waves.map(() => new Float32Array(cells));
  const sines = waves.map(() => new Float32Array(cells));
  for (let y = 0, at = 0; y < 96; y++) {
    for (let x = 0; x < width; x++, at++) {
      const dx = from + x + 0.5 - center;
      const far = Math.hypot(dx, y - 47.5);
      const turn = Math.atan2(y - 47.5, dx);
      fade[at] = far < radius ? 0 : (far / radius) ** (-2.7 + 0.9 * Math.cos(turn) ** 2);
      waves.forEach(({ count, shift, size }, index) => {
        cosines[index][at] = Math.cos(count * turn + shift) * size;
        sines[index][at] = Math.sin(count * turn + shift) * size;
      });
    }
  }
  const layer = sheet(width, 96);
  const ink = layer.getContext("2d");
  const pixels = ink.createImageData(width, 96);
  const stops = [[0, 70, 60, 48], [0.15, 150, 122, 84], [0.45, 224, 190, 130], [1, 255, 248, 226]];
  const ramp = new Uint8ClampedArray(768);
  for (let index = 0; index < 256; index++) {
    const value = index / 255;
    const high = Math.max(1, stops.findIndex((stop) => stop[0] >= value));
    const [a, b] = [stops[high - 1], stops[high]];
    for (let channel = 0; channel < 3; channel++) {
      ramp[index * 3 + channel] = a[channel + 1] + (b[channel + 1] - a[channel + 1]) * ((value - a[0]) / (b[0] - a[0]));
    }
  }
  const sun = sheet(68, 68);
  const face = sun.getContext("2d");
  const heat = face.createRadialGradient(34, 34, 0, 34, 34, radius);
  heat.addColorStop(0, "#ffd680");
  heat.addColorStop(0.7, "#f3b45f");
  heat.addColorStop(1, "#d0702c");
  face.fillStyle = heat;
  face.beginPath();
  face.arc(34, 34, radius, 0, TURN);
  face.fill();
  face.globalCompositeOperation = "source-atop";
  for (let index = 0; index < 90; index++) {
    face.fillStyle = random() < 0.5 ? "#ffe3a01f" : "#b85c201f";
    face.beginPath();
    face.arc(random() * 68, random() * 68, random.between(2, 6), 0, TURN);
    face.fill();
  }
  const lit = sheet(1272, 96);
  const lamp = lit.getContext("2d");
  const smooth = (value) => clamp(value, 0, 1) ** 2 * (3 - 2 * clamp(value, 0, 1));
  for (let index = 88; ; index = (index + 1) % 204) {
    const phase = index < 62 ? "in" : index < 128 ? "total" : index < 190 ? "out" : "rest";
    const part = phase === "in" ? index / 62 : phase === "total" ? (index - 62) / 66 : (index - 128) / 62;
    const dark = phase === "in" ? smooth((part - 0.72) / 0.28) : phase === "total" ? 1 : phase === "out" ? 1 - smooth(part / 0.25) : 0;
    pen.clearRect(0, 0, 1272, 96);
    field.forEach((star, place) => {
      if (place / field.length >= dark) return;
      pen.fillStyle = star.color;
      pen.fillRect(Math.floor(star.x), Math.floor(star.y), star.size, star.size);
    });
    if (dark > 0) {
      const turns = waves.map(({ count }) => 0.5 * Math.sin(index / 14 + count)).map((angle) => [Math.cos(angle), Math.sin(angle)]);
      for (let at = 0; at < cells; at++) {
        let shine = 0;
        if (fade[at] > 0.03) {
          let streams = 0;
          for (let wave = 0; wave < 7; wave++) streams += cosines[wave][at] * turns[wave][0] - sines[wave][at] * turns[wave][1];
          shine = clamp(dark * fade[at] * (0.85 + 0.2 * streams), 0, 1);
        }
        const tone = Math.round(shine * 255) * 3;
        pixels.data[at * 4] = ramp[tone];
        pixels.data[at * 4 + 1] = ramp[tone + 1];
        pixels.data[at * 4 + 2] = ramp[tone + 2];
        pixels.data[at * 4 + 3] = clamp(shine * 1.7 - 0.1, 0, 1) * 255;
      }
      ink.putImageData(pixels, 0, 0);
      pen.drawImage(layer, from, 0);
    }
    if (phase === "total") {
      pen.beginPath();
      pen.arc(center, 48, radius, 0, TURN);
      pen.fillStyle = "#000";
      pen.fill();
      const edge = Math.min(index - 62, 127 - index);
      if (edge < 5) {
        const side = index > 100 ? 1 : -1;
        const bead = pen.createRadialGradient(center + side * 31, 42, 0, center + side * 31, 42, 22);
        bead.addColorStop(0, `rgba(255, 255, 250, ${1 - edge / 5})`);
        bead.addColorStop(1, "rgba(255, 200, 110, 0)");
        pen.fillStyle = bead;
        pen.fillRect(center - 70, 0, 140, 96);
      }
      const front = center + radius + (part / 0.3) * (span + 60);
      const back = center + radius + ((part - 0.78) / 0.22) * (span + 60);
      lamp.globalCompositeOperation = "copy";
      lamp.drawImage(word.image, left, top);
      lamp.globalCompositeOperation = "source-in";
      const sweep = lamp.createLinearGradient(front - 91, 0, front, 0);
      sweep.addColorStop(0, "#c8a668");
      sweep.addColorStop(1, part < 0.45 ? "#fff0ce" : "#c8a668");
      lamp.fillStyle = sweep;
      lamp.fillRect(0, 0, 1272, 96);
      const start = Math.max(0, back);
      const wide = Math.min(1272, front) - start;
      if (wide > 0) pen.drawImage(lit, start, 0, wide, 96, start, 0, wide, 96);
    } else {
      pen.drawImage(sun, center - 34, 14);
      if (phase !== "rest") {
        pen.save();
        pen.beginPath();
        pen.arc(center, 48, radius + 0.5, 0, TURN);
        pen.clip();
        pen.beginPath();
        pen.arc(center + (phase === "in" ? 82 * (1 - part) : -82 * part), 48, radius + 0.6, 0, TURN);
        pen.fillStyle = "#000";
        pen.fill();
        pen.restore();
      }
    }
    yield index === 203 ? 500 : 60;
  }
}

function* koi(pen, name) {
  const word = fit(name, 74, 860, 74);
  const left = Math.round(636 - word.width / 2);
  const top = Math.round(48 - word.height / 2);
  const wide = 636;
  const tall = 48;
  const cells = wide * tall;
  const layer = sheet(1272, 96);
  const ink = layer.getContext("2d");
  const pixels = ink.createImageData(1272, 96);
  const image = new Uint32Array(pixels.data.buffer);
  const read = (field, x, y) => {
    const px = clamp(x, 0, wide - 1.001);
    const py = clamp(y, 0, tall - 1.001);
    const column = px | 0;
    const row = py | 0;
    const a = px - column;
    const b = py - row;
    const at = row * wide + column;
    return (field[at] * (1 - a) + field[at + 1] * a) * (1 - b) + (field[at + wide] * (1 - a) + field[at + wide + 1] * a) * b;
  };
  const spine = (time) => Array.from({ length: 26 }, (_, index) => {
    const part = index / 25;
    const x = -30 + time * 6.2 - part * 66;
    return [x, 24 + 5 * Math.sin(x / 75 + 0.6) + (0.8 + 7.5 * part ** 1.8) * Math.sin(time * 0.62 - part * 4.4)];
  });
  const shape = (points) => {
    pen.beginPath();
    points.forEach(([x, y], index) => (index ? pen.lineTo(x, y) : pen.moveTo(x, y)));
    pen.closePath();
  };
  const fish = (points) => {
    const spots = points.map(([x, y]) => [x * 2, y * 2]);
    const ahead = spots.map((_, index) => {
      const a = spots[Math.max(0, index - 1)];
      const b = spots[Math.min(25, index + 1)];
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      return [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    });
    const move = (index, along, across) => [
      spots[index][0] + ahead[index][0] * along - ahead[index][1] * across,
      spots[index][1] + ahead[index][1] * along + ahead[index][0] * across,
    ];
    const girth = spots.map((_, index) => {
      const part = index / 25;
      return 12.5 * Math.sqrt(clamp(part / 0.16, 0, 1)) * (1 - 0.86 * clamp((part - 0.2) / 0.62, 0, 1) ** 1.15);
    });
    for (const sign of [1, -1]) {
      const root = sign * girth[6] * 0.8;
      pen.fillStyle = "#c4bcac";
      shape([move(6, -4, root), move(6, 15, root + sign * 15), move(6, 24, root + sign * 13), move(6, 9, root)]);
      pen.fill();
      pen.fillStyle = "#e27848";
      shape([spots[20], move(25, 10, sign * 13), move(25, 0, sign * 3)]);
      pen.fill();
    }
    const outline = [];
    for (let index = 0; index < 21; index++) outline.push(move(index, 0, girth[index]));
    for (let index = 20; index >= 0; index--) outline.push(move(index, 0, -girth[index]));
    pen.save();
    shape(outline);
    pen.fillStyle = "#eee8d8";
    pen.fill();
    pen.clip();
    pen.fillStyle = "#da5828";
    for (const [index, size, drift] of [[2, 9, 2], [8, 12, -5], [9, 8, 3], [15, 8, 2]]) {
      pen.beginPath();
      pen.ellipse(...move(index, 0, drift), size * 1.2, size * 0.8, 0, 0, TURN);
      pen.fill();
    }
    pen.restore();
    pen.fillStyle = "#141210";
    for (const sign of [1, -1]) {
      pen.beginPath();
      pen.arc(...move(2, 0, sign * girth[2] * 0.72), 1.6, 0, TURN);
      pen.fill();
    }
  };
  while (true) {
    let mapX = Float32Array.from({ length: cells }, (_, at) => at % wide);
    let mapY = Float32Array.from({ length: cells }, (_, at) => Math.floor(at / wide));
    let u = new Float32Array(cells);
    let v = new Float32Array(cells);
    const pressure = new Float32Array(cells);
    const spread = new Float32Array(cells);
    const show = (points) => {
      for (let y = 0, at = 0; y < 96; y++) {
        for (let x = 0; x < 1272; x++, at++) {
          const fromX = Math.round(read(mapX, (x - 0.5) / 2, (y - 0.5) / 2) * 2 + 0.5) - left;
          const fromY = Math.round(read(mapY, (x - 0.5) / 2, (y - 0.5) / 2) * 2 + 0.5) - top;
          const inside = fromX >= 0 && fromY >= 0 && fromX < word.width && fromY < word.height;
          image[at] = 0x00848a8b | ((inside ? word.alpha[fromY * word.width + fromX] : 0) << 24);
        }
      }
      ink.putImageData(pixels, 0, 0);
      pen.clearRect(0, 0, 1272, 96);
      pen.drawImage(layer, 0, 0);
      if (points) fish(points);
    };
    show();
    yield 1500;
    let before = spine(0);
    for (let time = 1; time < 150; time++) {
      const points = spine(time);
      for (let index = 1; time < 122 && index < 25; index++) {
        const [x, y] = points[index];
        const dx = x - before[index][0];
        const dy = y - before[index][1];
        const reach = index < 14 ? 42 : 64;
        const pull = index < 16 ? 0.55 : 0.75;
        for (let row = Math.max(0, Math.floor(y - 18)); row < Math.min(tall, y + 18); row++) {
          for (let column = Math.max(0, Math.floor(x - 18)); column < Math.min(wide, x + 18); column++) {
            const at = row * wide + column;
            const near = Math.exp(-((column - x) ** 2 + (row - y) ** 2) / reach) * pull;
            u[at] += (dx * 0.8 - u[at]) * near * 0.5;
            v[at] += (dy * 1.5 - v[at]) * near;
          }
        }
      }
      before = points;
      const at = (x, y) => clamp(y, 0, tall - 1) * wide + clamp(x, 0, wide - 1);
      for (let y = 0; y < tall; y++) {
        for (let x = 0; x < wide; x++) {
          spread[y * wide + x] = (u[at(x + 1, y)] - u[at(x - 1, y)]
            + (y < tall - 1 ? v[at(x, y + 1)] : -v[at(x, y)]) - (y > 0 ? v[at(x, y - 1)] : -v[at(x, y)])) / 2;
        }
      }
      for (let pass = 0; pass < 26; pass++) {
        for (let y = 0; y < tall; y++) {
          const up = y > 0 ? -wide : 0;
          const down = y < tall - 1 ? wide : 0;
          for (let x = 1 + ((y + pass) & 1), spot = y * wide + x; x < wide - 1; x += 2, spot += 2) {
            const goal = (pressure[spot - 1] + pressure[spot + 1] + pressure[spot + up] + pressure[spot + down] - spread[spot]) / 4;
            pressure[spot] += (goal - pressure[spot]) * 1.7;
          }
        }
      }
      const nextU = new Float32Array(cells);
      const nextV = new Float32Array(cells);
      const nextX = new Float32Array(cells);
      const nextY = new Float32Array(cells);
      for (let y = 0; y < tall; y++) {
        for (let x = 0; x < wide; x++) {
          const spot = y * wide + x;
          u[spot] -= (pressure[at(x + 1, y)] - pressure[at(x - 1, y)]) / 2;
          v[spot] -= (pressure[at(x, y + 1)] - pressure[at(x, y - 1)]) / 2;
        }
      }
      for (let y = 0, spot = 0; y < tall; y++) {
        for (let x = 0; x < wide; x++, spot++) {
          const backX = x - u[spot];
          const backY = y - v[spot];
          nextU[spot] = read(u, backX, backY) * 0.975;
          nextV[spot] = read(v, backX, backY) * 0.975;
          nextX[spot] = read(mapX, backX, backY);
          nextY[spot] = read(mapY, backX, backY);
        }
      }
      [u, v, mapX, mapY] = [nextU, nextV, nextX, nextY];
      show(points[25][0] < wide + 20 ? points : null);
      yield 60;
    }
    yield 440;
    const bentX = mapX.slice();
    const bentY = mapY.slice();
    for (let step = 1; step < 46; step++) {
      const part = step / 45;
      const rest = 1 - part * part * (3 - 2 * part);
      for (let spot = 0; spot < cells; spot++) {
        const x = spot % wide;
        const y = Math.floor(spot / wide);
        mapX[spot] = x + (bentX[spot] - x) * rest;
        mapY[spot] = y + (bentY[spot] - y) * rest;
      }
      show();
      yield 60;
    }
  }
}

function pick(word, left, top, gap, random) {
  const spots = [];
  for (let y = 0; y < word.height; y++) {
    for (let x = 0; x < word.width; x++) if (word.alpha[y * word.width + x] > 120) spots.push([x, y]);
  }
  for (let index = spots.length - 1; index > 0; index--) {
    const other = Math.floor(random() * (index + 1));
    [spots[index], spots[other]] = [spots[other], spots[index]];
  }
  const taken = new Map();
  const near = (x, y) => {
    for (let a = -1; a < 2; a++) {
      for (let b = -1; b < 2; b++) {
        const found = taken.get(`${Math.floor(x / gap) + a},${Math.floor(y / gap) + b}`) ?? [];
        if (found.some(([px, py]) => (px - x) ** 2 + (py - y) ** 2 < gap * gap)) return true;
      }
    }
    return false;
  };
  return spots.filter(([x, y]) => {
    if (near(x, y)) return false;
    const key = `${Math.floor(x / gap)},${Math.floor(y / gap)}`;
    taken.set(key, [...(taken.get(key) ?? []), [x, y]]);
    return true;
  }).map(([x, y]) => [left + x, top + y]);
}

const ease = (value) => clamp(value, 0, 1) ** 2 * (3 - 2 * clamp(value, 0, 1));

function glow(radius, stops) {
  const image = sheet(radius * 2, radius * 2);
  const pen = image.getContext("2d");
  const light = pen.createRadialGradient(radius, radius, 0, radius, radius, radius);
  for (const [at, color] of stops) light.addColorStop(at, color);
  pen.fillStyle = light;
  pen.fillRect(0, 0, radius * 2, radius * 2);
  return image;
}

function* fireflies(pen, name) {
  const word = fit(name, 72, 840, 66);
  const random = chance(14);
  const home = pick(word, 636 - word.width / 2, 40 - word.height / 2, 6.2, random);
  const whole = (low, high) => Math.floor(random.between(low, high));
  const flies = Array.from({ length: home.length + 26 }, (_, index) => ({
    home: home[index],
    x: home[index] ? home[index][0] + random.normal(0, 210) : random.between(0, 1272),
    y: random.between(10, 82),
    sway: [1.5, 0.45, 1, 0.35].map((scale) => ({ size: random.between(10, 46) * scale, laps: whole(1, 5), shift: random.between(0, TURN) })),
    arrive: random.between(24, 74),
    leave: random.between(186, 212),
    own: random(),
    rate: whole(7, 14),
  }));
  const grass = sheet(1272, 96);
  const blade = grass.getContext("2d");
  for (let index = 0; index < 170; index++) {
    const x = random.between(-10, 1282);
    const high = random.between(5, 25);
    const bend = random.normal(0, 7);
    blade.strokeStyle = random() < 0.6 ? "#243428" : "#344832";
    blade.lineWidth = high > 14 ? 1.6 : 1;
    blade.beginPath();
    blade.moveTo(x, 96);
    blade.quadraticCurveTo(x, 96 - high / 2, x + bend, 96 - high);
    blade.stroke();
  }
  const light = glow(13, [[0, "#fcffd6"], [0.16, "#e2f078"], [0.32, "#b0c43a88"], [0.6, "#70802430"], [1, "#70802400"]]);
  for (let index = 158; ; index = (index + 1) % 250) {
    const time = index / 250;
    const agree = ease((index - 78) / 52) * (1 - ease((index - 196) / 24));
    const chorus = (time * 10) % 1;
    pen.clearRect(0, 0, 1272, 96);
    pen.drawImage(grass, 0, 0);
    pen.save();
    pen.globalCompositeOperation = "lighter";
    for (const fly of flies) {
      const swing = fly.sway.map(({ size, laps, shift }) => size * Math.sin(TURN * laps * time + shift));
      let x = fly.x + swing[0] + swing[2];
      let y = fly.y + swing[1] + swing[3];
      const held = fly.home ? ease((index - fly.arrive) / 34) * (1 - ease((index - fly.leave) / 34)) : 0;
      if (fly.home) {
        x += (fly.home[0] - x) * held;
        y += (fly.home[1] - y) * held;
      }
      const solo = (fly.own + fly.rate * time) % 1;
      const gap = ((chorus - solo + 1.5) % 1) - 0.5;
      const phase = (solo + gap * agree + 1) % 1;
      const floor = 0.1 + 0.13 * held;
      pen.globalAlpha = floor + (1 - floor) * Math.exp(-(((phase - 0.3) / 0.13) ** 2));
      pen.drawImage(light, x - 13, clamp(y, 5, 88) - 13);
    }
    pen.restore();
    yield 60;
  }
}

function* tea(pen, name) {
  const word = fit(name, 66, 760, 64);
  const random = chance(8);
  const wisps = pick(word, 300, Math.round(44 - word.height / 2), 2.2, random).map(([x, y]) => {
    const across = (x - 300) / Math.max(1, word.width);
    return { x, y, start: random.between(8, 62) + across * 20, travel: random.between(38, 58), lane: random.normal(0, 1), leave: random.between(164, 186) + across * 10 };
  });
  const waves = Array.from({ length: 5 }, () => [random.between(0.008, 0.03), random.between(0.03, 0.09), Math.floor(random.between(1, 5)), random.between(0, TURN)]);
  const steam = Array.from({ length: 330 }, () => ({ phase: random(), lane: random.normal(0, 1), rate: Math.floor(random.between(3, 6)) }));
  const cloud = glow(5, [[0, "#c8c6bc"], [0.4, "#b4b2a870"], [1, "#a8a69c00"]]);
  const puff = (x, y, strength) => {
    if (strength < 0.01) return;
    pen.globalAlpha = Math.min(1, strength);
    pen.drawImage(cloud, x - 5, y - 5);
  };
  for (let index = 146; ; index = (index + 1) % 230) {
    const time = index / 230;
    pen.clearRect(0, 0, 1272, 96);
    for (const { x, y, start, travel, lane, leave } of wisps) {
      const part = clamp((index - start) / travel, 0, 1);
      const away = clamp((index - leave) / 44, 0, 1);
      if (part === 0 || away === 1) continue;
      const eased = ease(part);
      const arc = Math.sin(Math.PI * part);
      const drift = waves.reduce((sum, [a, b, laps, turn]) => sum + Math.sin(x * a + y * b + TURN * laps * time + turn), 0);
      const calm = 1.1 * Math.sin(x * 0.045 + index * 0.16) * clamp((index - start - travel) / 10, 0, 1);
      puff(
        92 + (x - 92) * eased + arc * lane * 10 + away ** 1.4 * (60 + 26 * drift),
        30 + (y - 30) * eased - arc * (12 + lane * 7) + Math.sin(part * 9 + x * 0.01 + index * 0.05) * arc * 9 + calm
          - away ** 1.3 * (46 + 20 * Math.cos(drift * 1.7)) + away * 10 * Math.sin(x * 0.05 + index * 0.12),
        0.34 * clamp(part * 7, 0, 1) * (1 - away) ** 1.2,
      );
    }
    for (const { phase, lane, rate } of steam) {
      const life = (phase + rate * time) % 1;
      puff(92 + lane * (3 + 10 * life) + Math.sin(life * 8 + index * 0.05) * (2 + 14 * life) + life * 26, 30 - life * 38, Math.sin(Math.PI * Math.min(1, life * 1.05)) * 0.16);
    }
    pen.globalAlpha = 1;
    pen.drawImage(sprites.tea, 40, 0);
    yield index === 146 ? 500 : 60;
  }
}

function* zoom(pen, name) {
  const ratio = 8;
  let points = 68;
  const probe = sheet(1, 1).getContext("2d");
  let box;
  for (; points >= 8; points--) {
    probe.font = `700 ${points}px "Aref Ruqaa"`;
    probe.direction = direction(name);
    probe.textAlign = "left";
    box = probe.measureText(name);
    if (box.actualBoundingBoxLeft + box.actualBoundingBoxRight <= 860
      && box.actualBoundingBoxAscent + box.actualBoundingBoxDescent <= 70) break;
  }
  const startX = 636 - (box.actualBoundingBoxRight - box.actualBoundingBoxLeft) / 2;
  const startY = 48 - (box.actualBoundingBoxDescent - box.actualBoundingBoxAscent) / 2;
  const left = Math.floor(startX - box.actualBoundingBoxLeft) - 1;
  const top = Math.floor(startY - box.actualBoundingBoxAscent) - 1;
  const wide = Math.ceil(box.actualBoundingBoxLeft + box.actualBoundingBoxRight + 3) * ratio;
  const tall = Math.ceil(box.actualBoundingBoxAscent + box.actualBoundingBoxDescent + 3) * ratio;
  const write = (target, scale, x, y, color) => {
    target.setTransform(scale, 0, 0, scale, x, y);
    target.font = probe.font;
    target.direction = probe.direction;
    target.textAlign = "left";
    target.fillStyle = color;
    target.fillText(name, startX, startY);
    target.setTransform(1, 0, 0, 1, 0, 0);
  };
  const large = sheet(wide, tall).getContext("2d", { willReadFrequently: true });
  write(large, ratio, -left * ratio, -top * ratio, "#000");
  const pixels = large.getImageData(0, 0, wide, tall).data;
  const across = wide + 1;
  const total = new Uint32Array(across * (tall + 1));
  for (let y = 0; y < tall; y++) {
    let row = 0;
    for (let x = 0; x < wide; x++) {
      row += pixels[(y * wide + x) * 4 + 3] > 128 ? 1 : 0;
      total[(y + 1) * across + x + 1] = total[y * across + x + 1] + row;
    }
  }
  const room = (width) => {
    const height = Math.ceil((width * 96) / 1272) + 2;
    let found = null;
    let nearest = Infinity;
    for (let y = 0; y + height <= tall; y++) {
      for (let x = 0; x + width <= wide; x++) {
        const above = y * across + x;
        const below = (y + height) * across + x;
        if (total[below + width] - total[above + width] - total[below] + total[above] !== width * height) continue;
        const middleX = left + (x + width / 2) / ratio;
        const middleY = top + (y + height / 2) / ratio;
        const far = Math.abs(middleX - 636) + Math.abs(middleY - 48);
        if (far < nearest) [nearest, found] = [far, [middleX, middleY, width / ratio]];
      }
    }
    return found;
  };
  let low = 4;
  let high = wide;
  let best = [636, 48, 4];
  while (high - low > 2) {
    const middle = Math.floor((low + high) / 2);
    const found = room(middle);
    if (found) [low, best] = [middle, found];
    else high = middle;
  }
  const depth = 1272 / best[2];
  const fixedX = (best[0] * depth - 636) / (depth - 1);
  const fixedY = (best[1] * depth - 48) / (depth - 1);
  const draw = (scale, mode) => {
    pen.globalCompositeOperation = mode;
    write(pen, scale, fixedX * (1 - scale), fixedY * (1 - scale), GRAY);
  };
  while (true) {
    for (const flip of [false, true]) {
      for (let index = 0; index < 84; index++) {
        const part = index / 84;
        const scale = depth ** (part - (0.82 * Math.sin(TURN * part)) / TURN);
        pen.clearRect(0, 0, 1272, 96);
        if (flip) {
          pen.fillStyle = GRAY;
          pen.fillRect(0, 0, 1272, 96);
        }
        draw(scale, flip ? "destination-out" : "source-over");
        draw(scale / depth, flip ? "source-over" : "destination-out");
        pen.globalCompositeOperation = "source-over";
        yield index === 0 ? 700 : 50;
      }
    }
  }
}

function outlines({ alpha, width, height }) {
  const solid = (x, y) => x >= 0 && y >= 0 && x < width && y < height && alpha[y * width + x] > 120;
  const after = new Map();
  const across = width + 1;
  const join = (ax, ay, bx, by) => {
    const key = ay * across + ax;
    if (!after.has(key)) after.set(key, []);
    after.get(key).push(by * across + bx);
  };
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (!solid(x, y)) continue;
      if (!solid(x, y - 1)) join(x, y, x + 1, y);
      if (!solid(x + 1, y)) join(x + 1, y, x + 1, y + 1);
      if (!solid(x, y + 1)) join(x + 1, y + 1, x, y + 1);
      if (!solid(x - 1, y)) join(x, y + 1, x, y);
    }
  }
  const loops = [];
  while (after.size) {
    let spot = after.keys().next().value;
    const loop = [];
    while (after.has(spot)) {
      const ways = after.get(spot);
      loop.push([spot % across, Math.floor(spot / across)]);
      const next = ways.pop();
      if (!ways.length) after.delete(spot);
      spot = next;
    }
    loops.push(loop);
  }
  return loops;
}

function* fourier(pen, name) {
  const fine = 3;
  const size = 480;
  const word = fit(name, 420, 860 * fine, 66 * fine);
  const left = 636 - word.width / fine / 2;
  const top = 48 - word.height / fine / 2;
  const chains = outlines(word).filter((loop) => loop.length >= 40).map((loop) => {
    const count = loop.length;
    const soft = loop.map((_, index) => {
      let x = 0;
      let y = 0;
      for (let shift = -4; shift < 5; shift++) {
        const spot = loop[(index + shift + count) % count];
        x += spot[0];
        y += spot[1];
      }
      return [left + x / 9 / fine, top + y / 9 / fine];
    });
    soft.push(soft[0]);
    const far = [0];
    for (let index = 1; index <= count; index++) far.push(far[index - 1] + Math.hypot(soft[index][0] - soft[index - 1][0], soft[index][1] - soft[index - 1][1]));
    const even = [];
    for (let index = 0, at = 0; index < size; index++) {
      const goal = (far[count] * index) / size;
      while (far[at + 1] < goal) at++;
      const part = (goal - far[at]) / (far[at + 1] - far[at] || 1);
      even.push([soft[at][0] + (soft[at + 1][0] - soft[at][0]) * part, soft[at][1] + (soft[at + 1][1] - soft[at][1]) * part]);
    }
    const waves = [];
    for (let turn = -80; turn <= 80; turn++) {
      let x = 0;
      let y = 0;
      even.forEach(([px, py], index) => {
        const angle = (-TURN * turn * index) / size;
        x += px * Math.cos(angle) - py * Math.sin(angle);
        y += px * Math.sin(angle) + py * Math.cos(angle);
      });
      waves.push({ turn, x: x / size, y: y / size, reach: Math.hypot(x, y) / size });
    }
    const middle = waves[80];
    const arms = waves.filter(({ turn }) => turn).sort((a, b) => b.reach - a.reach);
    const joints = (time, grow = 1) => {
      let { x, y } = middle;
      const spots = [[x, y]];
      for (const arm of arms) {
        const angle = TURN * arm.turn * time;
        x += (arm.x * Math.cos(angle) - arm.y * Math.sin(angle)) * grow;
        y += (arm.x * Math.sin(angle) + arm.y * Math.cos(angle)) * grow;
        spots.push([x, y]);
      }
      return spots;
    };
    const trail = Array.from({ length: size + 1 }, (_, index) => joints(index / size).at(-1));
    return { middle: middle.x, arms, joints, trail, length: far[count] };
  });
  chains.sort((a, b) => (direction(name) === "rtl" ? b.middle - a.middle : a.middle - b.middle));
  const whole = chains.reduce((sum, chain) => sum + chain.length, 0);
  const stroke = (spots, color, thick) => {
    pen.strokeStyle = color;
    pen.lineWidth = thick;
    pen.beginPath();
    spots.forEach(([x, y], index) => (index ? pen.lineTo(x, y) : pen.moveTo(x, y)));
    pen.stroke();
  };
  const show = (done, current, time = 0, grow = 1) => {
    pen.clearRect(0, 0, 1272, 96);
    pen.lineJoin = "round";
    chains.forEach(({ trail }, index) => {
      if (index < done) stroke(trail, GOLD, 3);
      else if (index === current) stroke(trail.slice(0, Math.round(time * size) + 1), GOLD, 3);
    });
    if (!chains[current]) return;
    const spots = chains[current].joints(time, grow);
    chains[current].arms.forEach(({ reach }, index) => {
      if (reach * grow <= 2) return;
      pen.strokeStyle = reach * grow > 8 ? GRAY : DIM;
      pen.lineWidth = reach * grow > 8 ? 2 : 1;
      pen.beginPath();
      pen.arc(...spots[index], reach * grow, 0, TURN);
      pen.stroke();
    });
    stroke(spots, "#d9d5c8", 2);
    pen.fillStyle = "#d9d5c8";
    pen.beginPath();
    pen.arc(...spots.at(-1), 4, 0, TURN);
    pen.fill();
  };
  while (true) {
    pen.clearRect(0, 0, 1272, 96);
    pen.drawImage(word.image, left, top, word.width / fine, word.height / fine);
    yield 1800;
    const grow = chains.length < 5 ? 6 : 2;
    for (let index = 0; index < chains.length; index++) {
      const steps = Math.max(8, Math.round((170 * chains[index].length) / whole));
      for (let step = 1; step <= grow; step++) {
        show(index, index, 0, ease(step / grow));
        yield 50;
      }
      for (let step = 1; step <= steps; step++) {
        show(index, index, step / steps);
        yield 50;
      }
      for (let step = 1; step < grow; step++) {
        show(index + 1, index, 1, 1 - ease(step / grow));
        yield 50;
      }
    }
    show(chains.length);
    yield 700;
  }
}

function cells(name, wide, tall) {
  const word = fit(name, 170, 1040, 80);
  const pen = sheet(wide, tall).getContext("2d", { willReadFrequently: true });
  const scale = tall / 96;
  pen.imageSmoothingQuality = "high";
  pen.drawImage(word.image, wide / 2 - (word.width * scale) / 2, tall / 2 - (word.height * scale) / 2, word.width * scale, word.height * scale);
  const pixels = pen.getImageData(0, 0, wide, tall).data;
  return Uint8Array.from({ length: wide * tall }, (_, index) => (pixels[index * 4 + 3] > 110 ? 1 : 0));
}

const wrap = (value, size) => ((value % size) + size) % size;

function* arnold(pen, name) {
  const wide = 624;
  const tall = 48;
  const start = [];
  cells(name, wide, tall).forEach((on, index) => on && start.push([index % wide, Math.floor(index / wide)]));
  const show = (spots) => {
    pen.clearRect(0, 0, 1272, 96);
    pen.fillStyle = GRAY;
    for (const [x, y] of spots) pen.fillRect(wrap(Math.round(x * 2), 1248) + 12, wrap(Math.round(y * 2), 96), 2, 2);
  };
  while (true) {
    let spots = start;
    show(spots);
    yield 1800;
    for (let turn = 0; turn < 6; turn++) {
      const push = spots.map(([, y]) => 13 * (y - 24));
      for (let step = 1; step < 14; step++) {
        const part = ease(step / 13);
        show(spots.map(([x, y], index) => [x + push[index] * part, y]));
        yield 50;
      }
      spots = spots.map(([x, y], index) => [wrap(x + push[index], wide), y]);
      const lift = spots.map(([x]) => wrap(3 * (x - 312) + 24, tall) - 24);
      for (let step = 1; step < 14; step++) {
        const part = ease(step / 13);
        show(spots.map(([x, y], index) => [x, y + lift[index] * part]));
        yield 50;
      }
      spots = spots.map(([x, y], index) => [x, wrap(y + lift[index], tall)]);
      yield 220;
    }
  }
}

function* critters(pen, name) {
  const wide = 424;
  const tall = 32;
  let alive = cells(name, wide, tall);
  const states = [alive];
  for (let step = 0; step < 100; step++) {
    const shift = step % 2;
    const next = new Uint8Array(wide * tall);
    for (let y = shift; y < tall + shift; y += 2) {
      for (let x = shift; x < wide + shift; x += 2) {
        const right = (x + 1) % wide;
        const down = ((y + 1) % tall) * wide;
        const spots = [y * wide + x, y * wide + right, down + x, down + right];
        const block = spots.map((spot) => alive[spot]);
        const total = block[0] + block[1] + block[2] + block[3];
        spots.forEach((spot, index) => {
          next[spot] = total === 2 ? block[index] : 1 - block[total === 3 ? 3 - index : index];
        });
      }
    }
    alive = next;
    states.push(shift ? alive : alive.map((on) => 1 - on));
  }
  const show = (state) => {
    pen.clearRect(0, 0, 1272, 96);
    pen.fillStyle = GRAY;
    state.forEach((on, index) => on && pen.fillRect((index % wide) * 3, Math.floor(index / wide) * 3, 3, 3));
  };
  while (true) {
    show(states[0]);
    yield 1700;
    for (let step = 1; step < 101; step++) {
      show(states[step]);
      yield step === 100 ? 560 : 60;
    }
    for (let step = 99; step > 0; step--) {
      show(states[step]);
      yield 60;
    }
  }
}

function* weave(pen, name) {
  const count = 12;
  const thick = 7;
  const word = fit(name, 170, 520, count * thick);
  const head = Math.floor((count * thick - word.height) / 2);
  const mirror = direction(name) === "rtl";
  const random = chance(5);
  const order = Array.from({ length: count }, (_, index) => index);
  for (let index = count - 1; index > 0; index--) {
    const other = Math.floor(random() * (index + 1));
    [order[index], order[other]] = [order[other], order[index]];
  }
  const layers = [[...order]];
  while (layers.length < 2 || order.some((item, index) => item !== index)) {
    for (let spot = layers.length % 2; spot < count - 1; spot += 2) {
      if (order[spot] > order[spot + 1]) [order[spot], order[spot + 1]] = [order[spot + 1], order[spot]];
    }
    layers.push([...order]);
  }
  const ranks = layers.map((layer) => Array.from({ length: count }, (_, item) => layer.indexOf(item)));
  const pitch = (1100 - word.width) / (layers.length - 1);
  const pixels = pen.createImageData(1272, 96);
  const image = new Uint32Array(pixels.data.buffer);
  const backdrop = new Uint32Array(1272 * 96);
  const side = (x) => (mirror ? 1271 - x : x);
  const tracks = Array.from({ length: 1272 }, (_, x) => {
    const stage = clamp((x - 40) / pitch, 0, layers.length - 1.0001);
    const base = Math.floor(stage);
    const blend = ease((stage - base - 0.12) / 0.76);
    return ranks[base].map((rank, item) => {
      const top = 6 + Math.round((rank * (1 - blend) + ranks[base + 1][item] * blend) * thick);
      backdrop[(top + 3) * 1272 + side(x)] = 0xff5c6162;
      return top;
    });
  });
  const show = (left) => {
    image.set(backdrop);
    const start = Math.round(left);
    for (let x = Math.max(0, start); x < Math.min(1272, start + word.width); x++) {
      const column = mirror ? word.width - 1 - (x - start) : x - start;
      for (let y = 0; y < word.height; y++) {
        const alpha = word.alpha[y * word.width + column];
        if (alpha < 90) continue;
        const row = y + head;
        image[(tracks[x][Math.floor(row / thick)] + (row % thick)) * 1272 + side(x)] = 0x00848a8b | (alpha << 24);
      }
    }
    pen.putImageData(pixels, 0, 0);
  };
  const home = 1212 - word.width;
  while (true) {
    show(home);
    yield 2000;
    for (let step = 1; step < 17; step++) {
      show(home + (1282 - home) * (step / 16) ** 2);
      yield 50;
    }
    for (let step = 0; step < 150; step++) {
      show(-word.width + (home + word.width) * (1 - (1 - step / 150) ** 1.35));
      yield 50;
    }
  }
}

function* shadow(pen, name) {
  const base = 56;
  const word = fit(name, 120, 860, 44);
  const left = Math.floor((1272 - word.width) / 2);
  const random = chance(3);
  const pixels = pen.createImageData(1272, 96);
  const image = new Uint32Array(pixels.data.buffer);
  const speck = Uint8Array.from({ length: 1272 * 96 }, () => (random() < 0.07 ? 1 : 0));
  const dune = Array.from({ length: 1272 }, (_, x) => base
    + Math.max(0, 1.5 + 2.2 * Math.sin(x * 0.009 + 1) + 1.4 * Math.sin(x * 0.023)) * ease((Math.abs(x - 636) - word.width / 2 - 20) / 130));
  for (let index = 46; ; index = (index + 1) % 150) {
    const angle = Math.PI * (-0.07 + (1.14 * index) / 149);
    const high = Math.sin(angle);
    const light = clamp(high * 3.2 + 0.12, 0, 1);
    const lean = Math.cos(angle) / Math.max(0.09, high);
    const day = high > 0.35;
    const sand = day ? 0x487ca8 : 0x34588a;
    const grain = day ? 0x5c96c2 : 0x3e6aa4;
    image.fill(0);
    for (let y = base; y < 96; y++) {
      const rise = (y - base) / 0.78;
      const row = Math.round(word.height - 1 - rise);
      for (let x = 0; x < 1272; x++) {
        if (y < dune[x]) continue;
        const column = Math.round(x - left - rise * lean);
        const dark = row >= 0 && column >= 0 && column < word.width ? word.alpha[row * word.width + column] / 255 : 0;
        const edge = clamp(Math.min(x, 1271 - x) / 260, 0, 1) * clamp((98 - y) / 26, 0, 1);
        const at = y * 1272 + x;
        image[at] = (speck[at] ? grain : sand) | (Math.round(255 * edge * light * (1 - dark)) << 24);
      }
    }
    pen.putImageData(pixels, 0, 0);
    pen.save();
    pen.beginPath();
    pen.rect(0, 0, 1272, base);
    pen.clip();
    pen.fillStyle = day ? "#e8aa4a" : "#d67030";
    pen.beginPath();
    pen.arc(636 - Math.cos(angle) * 560, base - 2 - high * 40, 11, 0, TURN);
    pen.fill();
    pen.restore();
    pen.globalAlpha = 0.6 + 0.4 * light;
    pen.drawImage(word.image, left, base - word.height);
    pen.globalAlpha = 1;
    yield index === 0 || index === 149 ? 350 : 60;
  }
}

function* nile(pen, name) {
  const line = 56;
  const word = fit(name, 120, 690, 42);
  const left = Math.floor((1272 - word.width) / 2);
  const boat = sheet(110, 60);
  const brush = boat.getContext("2d");
  const shape = (points, color, thick) => {
    brush.beginPath();
    points.forEach(([x, y], index) => (index ? brush.lineTo(x, y) : brush.moveTo(x, y)));
    if (thick) {
      brush.strokeStyle = color;
      brush.lineWidth = thick;
      brush.stroke();
    } else {
      brush.fillStyle = color;
      brush.fill();
    }
  };
  shape([[10, 48], [98, 46], [88, 57], [24, 57]], "#78482c");
  shape([[10, 48], [98, 46]], "#b07446", 2);
  shape([[62, 48], [62, 14]], "#78482c", 1.5);
  shape([[22, 44], [90, 1], [68, 26], [60, 44]], "#d9d5c8");
  shape([[22, 44], [90, 1], [60, 30]], "#c4beae");
  shape([[18, 47], [92, 0]], "#78482c", 1.5);
  const sky = sheet(1272, line);
  const above = sky.getContext("2d", { willReadFrequently: true });
  const pixels = pen.createImageData(1272, 96 - line);
  const water = new Uint32Array(pixels.data.buffer);
  const river = sheet(1272, 96 - line);
  const surface = river.getContext("2d");
  const random = chance(6);
  const glints = Array.from({ length: 60 }, () => ({
    x: random.between(0, 1272),
    y: Math.floor(random.between(line + 3, 95)),
    size: random.between(10, 46),
    laps: Math.floor(random.between(1, 4)),
    turn: random.between(0, TURN),
  }));
  for (let index = 0; ; index = (index + 1) % 210) {
    const time = index / 210;
    const front = -130 + 1532 * time;
    above.clearRect(0, 0, 1272, line);
    above.fillStyle = "#d67030";
    above.beginPath();
    above.arc(1030, line - 3, 26, 0, TURN);
    above.fill();
    above.save();
    above.clip();
    above.fillStyle = "#e8a046";
    above.fillRect(1000, 0, 60, line - 16);
    above.restore();
    above.drawImage(word.image, left, line - word.height);
    above.drawImage(boat, front, 1 + Math.sin(TURN * time * 9) * 0.8);
    const source = new Uint32Array(above.getImageData(0, 0, 1272, line).data.buffer);
    const calm = clamp((1402 - front) / 260, 0, 1);
    for (let y = line; y < 96; y++) {
      const deep = y - line;
      for (let x = 0; x < 1272; x++) {
        const at = deep * 1272 + x;
        water[at] = 0;
        if (Math.sin(deep * 1.35 - TURN * 8 * time + 0.02 * x) + 0.02 * deep > 1.02) continue;
        const behind = front + 50 - x;
        const wake = (behind > 0 ? Math.exp(-behind / 330) : Math.exp(behind / 26)) * calm;
        let fromX = x + Math.sin(deep * 0.85 - TURN * 8 * time + 0.012 * x) * (0.6 + 0.045 * deep) * 1.6;
        let fromY = line - 1 - deep * 1.18;
        if (wake > 0.02) {
          fromX += wake * (Math.sin(deep * 0.6 + x * 0.05 - TURN * 14 * time) + Math.sin(deep * 1.1 - x * 0.031 + TURN * 11 * time)) * (3 + deep * 0.34);
          fromY += wake * Math.sin(x * 0.07 - TURN * 12 * time + deep * 0.3) * 3.4;
        }
        const color = source[clamp(Math.round(fromY), 0, line - 1) * 1272 + clamp(Math.round(fromX), 0, 1271)];
        water[at] = (color & 0xffffff) | (((color >>> 24) * 0.62) << 24);
      }
    }
    surface.putImageData(pixels, 0, 0);
    pen.clearRect(0, 0, 1272, 96);
    pen.drawImage(sky, 0, 0);
    pen.fillStyle = "#3e4246";
    pen.fillRect(0, line, 1272, 1);
    for (const { x, y, size, laps, turn } of glints) {
      const reach = size * (Math.sin(TURN * laps * time * 2 + turn) - 0.35);
      if (reach > 0) pen.fillRect(x - reach, y, reach * 2, 1);
    }
    pen.drawImage(river, 0, line);
    yield 60;
  }
}

const DRAWN = { eaten, eclipse, koi, fireflies, tea, nile, shadow, fourier, zoom, arnold, weave, critters, lens, smash, sand, dvd, hole };
const LETTERS = [[32,126],[160,255],[305,305],[338,339],[567,567],[710,710],[730,730],[732,732],[768,772],[776,776],[778,778],[807,807],[1548,1548],[1563,1563],[1567,1567],[1569,1594],[1600,1624],[1626,1626],[1632,1642],[1646,1649],[1652,1652],[1657,1657],[1662,1662],[1670,1670],[1672,1672],[1678,1678],[1681,1681],[1685,1685],[1688,1688],[1696,1697],[1700,1700],[1705,1705],[1708,1708],[1711,1711],[1717,1717],[1722,1723],[1725,1726],[1728,1729],[1734,1734],[1740,1740],[1742,1743],[1746,1749],[1761,1761],[1776,1785],[1890,1890],[2289,2289],[8211,8212],[8216,8218],[8220,8222],[8226,8226],[8230,8230],[8249,8250],[8260,8260],[8308,8308],[8364,8364],[8467,8467],[8472,8472],[8486,8486],[8706,8706],[8710,8710],[8722,8722],[8725,8725],[64830,64831]];
