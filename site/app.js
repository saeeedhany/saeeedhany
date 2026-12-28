const SCENES = [
  ["eaten", "space", "name", "A black hole pulls your name into a thread, then spits it back.", true],
  ["lens", "space", "name", "A black hole passes in front of your name and bends it into a ring.", true],
  ["eclipse", "space", "name", "The moon covers the sun, and your name glows in the dark.", true],
  ["hole", "space", "still", "A black hole, drawn by following light as it bends.", true],
  ["moon", "space", "data", "Tonight's moon, in its true phase. It changes every day.", true],
  ["scorpion", "space", "still", "The constellation, and the animal hiding in it.", true],
  ["koi", "nature", "name", "A fish swims through your name, and the ink flows back.", false],
  ["fireflies", "nature", "name", "They gather into your name and start flashing together.", false],
  ["nile", "nature", "name", "A felucca sails past at sunset and shakes your reflection.", false],
  ["shadow", "nature", "name", "The sun crosses the sky, and your name casts its shadow on the sand.", false],
  ["tea", "nature", "name", "Steam from a glass of mint tea writes your name.", true],
  ["sand", "nature", "name", "Your name falls as sand, then rises again.", true],
  ["flock", "nature", "still", "Birds turning together.", false],
  ["fourier", "math", "name", "Spinning circles draw your name, with nothing but rotation.", true],
  ["arnold", "math", "name", "Your name slides into dust. Six rounds later, it is back.", false],
  ["zoom", "math", "name", "Fall into a letter and find your name again, forever.", false],
  ["weave", "math", "name", "Your name goes in scrambled, and crossing threads sort it.", false],
  ["critters", "math", "name", "Your name bursts into cells, then time runs backwards.", false],
  ["neko", "cat", "still", "A cat, a cursor, a chase.", true],
  ["yarn", "cat", "data", "Neko plays with tonight's moon like a ball of yarn.", true],
  ["year", "cat", "data", "Neko walks over your last year of contributions.", false],
  ["wave", "cat", "still", "Neko meets the great wave.", false],
  ["smash", "classics", "name", "A horse runs straight through your name.", false],
  ["dvd", "classics", "name", "Your name bounces like the old DVD logo. Yes, it hits the corner.", false],
  ["horse", "classics", "still", "Muybridge's horse from 1878, still running.", false],
  ["peacocks", "classics", "still", "Two peacocks from a water clock drawn in 1315.", true],
  ["alive", "alive", "still", "Still alive.", true],
  ["ayesh", "alive", "still", "Still alive, in Arabic.", true],
  ["ramadan", "alive", "still", "Still alive, by lantern light.", true],
].map(([id, group, kind, text, dated]) => ({ id, group, kind, text, dated }));
const find = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const players = new Set();
let playing = !calm.matches;
let chosen = "eaten";
let name = "Saeed";

class Player {
  constructor(holder, id) {
    this.holder = holder;
    this.id = id;
    this.visible = false;
    this.due = 0;
    this.canvas = document.createElement("canvas");
    this.canvas.setAttribute("aria-hidden", "true");
    [this.canvas.width, this.canvas.height] = id === "sand" ? [1696, 150] : [1272, 96];
    this.pen = this.canvas.getContext("2d");
    if (DRAWN[id]) {
      holder.replaceChildren(this.canvas);
      this.restart();
    } else {
      this.image = new Image();
      this.image.alt = "";
      this.image.src = `${["moon", "yarn", "year"].includes(id) ? "site/strips" : "assets/gifs"}/${id}.gif`;
      this.image.addEventListener("load", () => {
        [this.canvas.width, this.canvas.height] = [this.image.naturalWidth, this.image.naturalHeight];
        this.freeze();
      });
      holder.replaceChildren(this.image, this.canvas);
      this.freeze();
    }
    this.watcher = new IntersectionObserver(([entry]) => { this.visible = entry.isIntersecting; });
    this.watcher.observe(holder);
    players.add(this);
  }

  restart() {
    if (!DRAWN[this.id]) return;
    this.steps = DRAWN[this.id](this.pen, name);
    this.steps.next();
    this.due = performance.now() + 500;
  }

  freeze() {
    if (!this.image) return;
    if (!playing && this.image.naturalWidth) {
      this.pen.clearRect(0, 0, this.canvas.width, this.canvas.height);
      this.pen.drawImage(this.image, 0, 0);
    }
    this.image.hidden = !playing;
    this.canvas.hidden = playing;
  }

  tick(now) {
    if (!this.steps || !this.visible || now < this.due) return;
    this.due = Math.max(this.due, now - 60) + this.steps.next().value;
  }

  stop() {
    this.watcher.disconnect();
    players.delete(this);
  }
}

function loop(now) {
  if (playing) for (const player of players) player.tick(now);
  requestAnimationFrame(loop);
}

let stage;

function written() {
  const kind = find("date").value;
  if (kind === "off") return null;
  let zone = find("zone").value.trim() || "UTC";
  try {
    new Intl.DateTimeFormat("en", { timeZone: zone });
  } catch {
    zone = "UTC";
  }
  if (kind === "gregorian") {
    return ["ltr", new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: zone }).format()];
  }
  const parts = new Intl.DateTimeFormat("ar-EG-u-ca-islamic-umalqura-nu-arab", { day: "numeric", month: "long", year: "numeric", timeZone: zone }).formatToParts();
  const part = (type) => parts.find((piece) => piece.type === type).value;
  return ["rtl", `${part("day")} ${part("month")} ${part("year")}`];
}

function label() {
  find("live").querySelector(".date")?.remove();
  const date = SCENES.find((scene) => scene.id === chosen).dated && written();
  if (!date) return;
  const text = document.createElement("span");
  text.className = "date";
  [text.dir, text.textContent] = date;
  find("live").append(text);
}

function show() {
  stage?.stop();
  stage = new Player(find("live"), chosen);
  label();
}

function settings() {
  const login = find("login").value.trim() || "octocat";
  const home = `https://github.com/${encodeURIComponent(login)}/${encodeURIComponent(login)}`;
  const date = find("date").value;
  const zone = find("zone").value.trim();
  const lines = [`gif: ${chosen}`, `name: ${name}`];
  if (date !== "off") lines.push(`date: ${date}`);
  if (zone && zone !== "UTC") lines.push(`timezone: ${zone}`);
  if (find("lantern").checked) lines.push("lantern: on");
  find("config").textContent = lines.join("\n");
  find("line").textContent = `<img src="https://raw.githubusercontent.com/${login}/${login}/live/live.gif" width="100%" alt="${login}">`;
  for (const place of document.querySelectorAll(".login")) place.textContent = login;
  for (const link of document.querySelectorAll("#actions, .actions")) link.href = `${home}/actions`;
  find("nameless").textContent = SCENES.find((scene) => scene.id === chosen).kind === "name"
    ? "" : `The ${chosen} scene does not show your name. Pick another one above if you want it there.`;
  find("readme").href = `${home}/edit/main/README.md`;
  find("settings").href = `${home}/edit/main/live.txt`;
}

function measure() {
  const field = find("name");
  const pen = document.createElement("canvas").getContext("2d");
  const style = getComputedStyle(field);
  pen.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  field.dir = direction(field.value);
  field.style.width = `${Math.ceil(pen.measureText(field.value || "you").width) + parseFloat(style.fontSize) * 0.4}px`;
}

const drawable = (letter) => /[\s\p{C}]/u.test(letter)
  || LETTERS.some(([low, high]) => letter.codePointAt(0) >= low && letter.codePointAt(0) <= high);

let waiting;
find("name").addEventListener("input", () => {
  measure();
  clearTimeout(waiting);
  waiting = setTimeout(() => {
    const typed = find("name").value.trim();
    const absent = [...new Set(typed)].filter((letter) => !drawable(letter));
    find("name").setAttribute("aria-invalid", String(absent.length > 0));
    find("trouble").textContent = absent.length
      ? `The font has no ${absent.join(" ")}. Use Arabic or Latin letters.` : "";
    if (!typed || absent.length) return;
    name = typed;
    for (const player of players) {
      if (SCENES.find((scene) => scene.id === player.id).kind === "name") player.restart();
    }
    settings();
  }, 250);
});

for (const scene of SCENES) {
  const row = document.createElement("label");
  row.className = "scene";
  row.dataset.kind = scene.kind;
  row.innerHTML = `<input type="radio" name="scene" value="${scene.id}"><div class="strip"></div><p><b>${scene.id}</b> ${scene.text}${scene.kind === "name" ? "" : " <i>Without your name.</i>"}</p>`;
  const radio = row.querySelector("input");
  radio.checked = scene.id === chosen;
  radio.addEventListener("change", () => {
    chosen = scene.id;
    show();
    settings();
  });
  find(scene.group).append(row);
}

find("mine").addEventListener("change", () => {
  for (const group of document.querySelectorAll("fieldset")) {
    for (const row of group.querySelectorAll(".scene")) row.hidden = find("mine").checked && row.dataset.kind !== "name";
    group.hidden = !group.querySelector(".scene:not([hidden])");
    document.querySelector(`nav [href="#${group.id}"]`).hidden = group.hidden;
  }
});

find("zone").value = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
for (const zone of Intl.supportedValuesOf?.("timeZone") ?? []) find("zones").append(new Option("", zone));

for (const id of ["login", "date", "zone", "lantern"]) {
  find(id).addEventListener("input", () => {
    settings();
    label();
  });
}

for (const button of document.querySelectorAll("[data-copy]")) {
  button.addEventListener("click", async () => {
    const source = find(button.dataset.copy);
    try {
      await navigator.clipboard.writeText(source.textContent);
      button.textContent = "Copied";
      setTimeout(() => { button.textContent = "Copy"; }, 1600);
    } catch {
      getSelection().selectAllChildren(source);
    }
  });
}

function mark() {
  find("pause").textContent = playing ? "Pause" : "Play";
  for (const player of players) player.freeze();
}

find("pause").addEventListener("click", () => {
  playing = !playing;
  mark();
});

addEventListener("resize", measure);

Promise.allSettled(["700 40px 'Aref Ruqaa'", "700 40px '0xProto'"].map((font) => document.fonts.load(font, "Saeed سعيد"))).then(() => {
  measure();
  settings();
  show();
  for (const row of document.querySelectorAll(".scene")) new Player(row.querySelector(".strip"), row.querySelector("input").value);
  mark();
  requestAnimationFrame(loop);
});
