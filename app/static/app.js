import { DEFS, blank, bub, esc, fade, friend, page, picture, sfx, single } from "/static/kit.js";
import { Listener, hush, play, unlock } from "/static/audio.js";

const $ = (q, root = document) => root.querySelector(q);
const $$ = (q, root = document) => [...root.querySelectorAll(q)];
const app = $("#app");
$("#defs").innerHTML = `<defs>${DEFS}</defs>`;

/* ---------- what this phone remembers ---------- */
const saved = JSON.parse(localStorage.getItem("retold") || "{}");
const me = { language: "ta-IN", books: [], now: "", met: false, weeks: {}, member: "", ...saved };
for (const old of ["missed", "known", "why"]) delete me[old];
const GOAL = 3; // Pages a week.
const keep = () => localStorage.setItem("retold", JSON.stringify(me));
const week = () => {
  const monday = new Date();
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
  return monday.toLocaleDateString("en-CA");
};
const ARTICLES = "Blogs and articles";
/** The book being read now, if there is one. Every page told goes into that book's comic. */
const reading = () => me.books.find((book) => book.title === me.now);
function open(title) {
  title = title.trim().slice(0, 60);
  let book = me.books.find((other) => other.title.toLowerCase() === title.toLowerCase());
  if (!book) me.books.push((book = { title, pages: [] }));
  me.now = book.title;
  me.met = true;
  keep();
  return book;
}
const pagesOf = (book) => `${book.pages.length} ${book.pages.length === 1 ? "page" : "pages"}`;

let hello = { demo: false, languages: { "ta-IN": "Tamil" } };
let game = null; // The passage being read.
let result = null; // The finished page.
let recap = null; // Today's strip.
let listener = null;
const invited = new URLSearchParams(location.search).get("club") || "";

/* ---------- talking to the server ---------- */
async function api(path, body, { method = "POST", raw = false } = {}) {
  const options = { method, headers: {} };
  if (me.member) options.headers["X-Member"] = me.member;
  if (body instanceof FormData) options.body = body;
  else if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(`/api/${path}`, options);
  } catch {
    throw new Error("You seem to be offline. Try again.");
  }
  if (response.ok) return raw ? response.arrayBuffer() : response.json();
  const problem = await response.json().catch(() => ({}));
  const error = new Error(typeof problem.detail === "string" ? problem.detail : "Something broke. Try again.");
  error.stage = problem.stage;
  throw error;
}

const form = (fields) => {
  const data = new FormData();
  for (const [key, value] of Object.entries(fields)) data.append(key, value);
  return data;
};
/** What the reader said: a recording, or typed text. */
const said = (clip, text, more = {}) => {
  const data = new FormData();
  if (clip) data.append("clip", clip, "clip.wav");
  else data.append("text", text);
  for (const [key, value] of Object.entries(more)) data.append(key, value);
  return data;
};

let toastTimer;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("on"), 4200);
}

/** Runs one job for a button: no double taps, and problems are shown in plain words. */
async function busy(button, job, label) {
  if (button.disabled) return;
  const before = button.innerHTML;
  button.disabled = true;
  if (label) button.textContent = label;
  try {
    return await job();
  } catch (error) {
    toast(error.message);
  } finally {
    button.disabled = false;
    if (label && button.textContent === label) button.innerHTML = before;
  }
}

/* ---------- listening ---------- */
let scribble = null; // Draws the voice into a blank panel while the reader tells the story.
const level = (value) => {
  app.style.setProperty("--lvl", value.toFixed(2));
  scribble?.(value);
};

async function listen(onClip) {
  await unlock();
  hush();
  listener = new Listener(onClip, level);
  try {
    await listener.start();
  } catch (error) {
    listener = null;
    console.warn(error);
    throw new Error("I can't hear you. Allow the microphone, or type instead.");
  }
}

function stopListening() {
  listener?.stop();
  listener = null;
}

/** One answer: resolves to a WAV when the reader pauses or taps stop, or null if they said nothing. */
async function oneAnswer(button) {
  let answer = null;
  let finish;
  const over = new Promise((done) => (finish = done));
  await listen((clip) => {
    answer ??= clip;
    finish();
  });
  button.textContent = "● Listening...";
  button.classList.add("red");
  const stop = () => {
    stopListening();
    finish();
  };
  button.addEventListener("click", stop);
  await over;
  button.removeEventListener("click", stop);
  stopListening();
  button.classList.remove("red");
  return answer;
}

/* ---------- screens ---------- */
function show(id, html) {
  stopListening();
  hush();
  $("#toast").classList.remove("on");
  scribble = null;
  app.innerHTML = `<section class="s" id="${id}">${html}</section>`;
  $(".home", app)?.addEventListener("click", cover);
  window.scrollTo(0, 0);
  return $(`#${id}`);
}
/** Shrinks long text until it fits its balloon. Tamil and Malayalam run longer than English. */
function snug(box, again = true) {
  box.style.fontSize = "";
  for (let size = parseFloat(getComputedStyle(box).fontSize); size > 13 && box.scrollHeight > box.clientHeight + 1; ) {
    box.style.fontSize = `${(size -= 1)}px`;
  }
  // A language's letters load the first time they are used, and change the size of the text.
  if (again) document.fonts.ready.then(() => box.isConnected && snug(box, false));
}

const back = (paper, dot) => `<div class="bg"><svg viewBox="0 0 390 844" preserveAspectRatio="xMidYMid slice">${fade(paper, dot)}</svg></div>`;
const HOME = '<button class="home" aria-label="Back to the cover">X</button>';

function cover() {
  const book = reading();
  const pages = me.weeks[week()] || 0;
  const full = Math.min(1, pages / GOAL); // Their head fills up as the reader's week does.
  const s = show(
    "cover",
    `${back("#ee4b2b", "#c93317")}
    <div class="art"><svg viewBox="0 0 390 622" preserveAspectRatio="xMidYMax meet" role="img" aria-label="Retold. A friend whose head is an empty speech balloon says: my head's empty, tell me something!">
      ${sfx("RETOLD", 197, 122, 134, "#ffc91f", -3)}${friend(full ? "shout" : "look", 'x="22" y="246" width="346" height="390"', full)}
      ${full >= 1 ? bub(["MY HEAD'S", "FULL!"], 168, 138, 204, [236, 262], 38) : book?.pages.length ? bub(["AND THEN WHAT", "HAPPENED?!"], 150, 138, 226, [240, 262], 36) : book ? bub(["OOH! WHAT'S", "IT ABOUT?"], 176, 138, 196, [240, 262], 36) : bub(["MY HEAD'S EMPTY.", "TELL ME SOMETHING!"], 112, 140, 266, [240, 262], 31)}</svg></div>
    ${book ? `<button id="now" class="cap" style="text-align:left"><b>${esc(book.title)}</b><br>${book.pages.length ? `${pagesOf(book)} so far. Tap for the story up to here.` : "Read a bit, then tell me what happens."}</button>` : ""}
    <div class="foot">
      <p class="tag bang"><i style="font-style:normal">Read a bit. Tell me. <span>Get a comic.</span></i></p>
      ${pages ? `<p class="count">${pages} ${pages === 1 ? "page" : "pages"} told this week.</p>` : ""}
      <div class="row"><button id="paste">Paste a link</button><button id="drop">Drop a file</button></div>
      <button class="go" id="scan">${hello.demo ? "Try the sample" : "Scan a page"}</button>
      <div class="links">${hello.demo ? "" : '<button class="link" id="sample">Sample</button>'}<button class="link" id="to-shelf">My books</button><button class="link" id="to-today">My day</button><button class="link" id="to-club">My club</button></div>
    </div>
    <input class="sr" type="file" id="photo" accept="image/*" capture="environment" tabindex="-1" aria-hidden="true">
    <input class="sr" type="file" id="file" accept="image/*,application/pdf,.txt,.md,text/plain" tabindex="-1" aria-hidden="true">`,
  );
  const scan = $("#scan", s);
  const begin = (button, fields, label) =>
    busy(
      button,
      async () => {
        game = await api("passages", fields);
        game.panels = Array(game.count).fill(null);
        // A link is its own thing, so it never lands in the middle of a novel.
        game.book = fields.has("url") ? ARTICLES : fields.has("sample") ? game.title : me.now || game.title;
        read();
      },
      label,
    );
  const sample = (event) => begin(event.currentTarget, form({ sample: "true" }), "Opening...");
  scan.onclick = hello.demo ? sample : () => $("#photo", s).click();
  if (!hello.demo) $("#sample", s).onclick = sample;
  $("#drop", s).onclick = () => $("#file", s).click();
  for (const input of $$("input[type=file]", s))
    input.onchange = () => {
      const file = input.files[0];
      input.value = "";
      if (!file) return;
      const data = new FormData();
      const small = shrink(file).then((photo) => data.append("file", photo, file.name)); // Uploads faster, reads just as well.
      small.then(() => begin(scan, data, "Reading it..."));
    };
  $("#paste", s).onclick = () => paste(s, begin);
  $("#to-today", s).onclick = today;
  $("#to-club", s).onclick = club;
  $("#to-shelf", s).onclick = shelf;
  if (book) $("#now", s).onclick = () => (book.pages.length ? story(book) : shelf());
  if (!me.met) ask(s);
}

/** What are you reading? Asked on the first visit, and whenever there's a new book. */
function ask(s) {
  $(".sheet", s)?.remove();
  s.insertAdjacentHTML(
    "beforeend",
    `<form class="sheet" role="dialog" aria-label="What are you reading?"><h2>What are you reading?</h2><p>Tell me about it as you go. I'll draw it, so you never lose your place.</p>
    <input type="text" maxlength="60" aria-label="The book's name" placeholder="A novel, a comic, anything" autocomplete="off">
    <button class="go">This one!</button><button class="link" type="button">${me.met ? "Never mind" : "Just looking"}</button></form>`,
  );
  const sheet = $(".sheet", s);
  sheet.onsubmit = (event) => {
    event.preventDefault();
    const title = $("input", sheet).value.trim();
    if (!title) return $("input", sheet).focus();
    open(title);
    cover();
  };
  $(".link", sheet).onclick = () => {
    me.met = true;
    keep();
    sheet.remove();
  };
}

/** Every book, as the comic it is turning into. */
function shelf() {
  const s = show(
    "shelf",
    `${back("#8fb2ef", "#4d86dd")}${HOME}<div class="in grow scroll"><h1>My books</h1>
    ${me.books.length ? "" : '<div class="cap">Nothing here yet. Every book you tell me about turns into a comic.</div>'}
    <div class="grid">${me.books
      .map((book, i) => {
        const last = book.pages.at(-1);
        return `<button class="card ${book.title === me.now ? "me" : ""}" data-i="${i}">${last ? picture(last.panels[0]) : friend("look")}<span class="who"><span>${esc(book.title)}</span></span><span class="count">${book.pages.length ? pagesOf(book) : "Just started"}</span></button>`;
      })
      .join("")}</div></div><button class="go">New book!</button>`,
  );
  $$(".card", s).forEach((card) => {
    card.onclick = () => story(me.books[card.dataset.i]);
  });
  $(".go", s).onclick = () => ask(s);
}

/** Everything told so far, for picking a book back up. */
function story(book) {
  const s = show(
    "story",
    `${HOME}<div class="top"><p>Previously, in</p><h1>${esc(book.title)}</h1></div>
    <div class="grow scroll">${book.pages.map(({ panels, said }, i) => `<figure>${page(panels)}<figcaption class="cap"><b>Page ${i + 1}</b><br>“${esc(said)}”</figcaption></figure>`).join("") || '<div class="cap">You haven\'t told me any of this one yet.</div>'}</div>
    <button class="go">Read on!</button>`,
  );
  $(".go", s).onclick = () => {
    open(book.title);
    cover();
  };
}

async function shrink(file) {
  if (!file.type.startsWith("image/")) return file;
  try {
    const image = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, 2200 / Math.max(image.width, image.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    return (await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.88))) || file;
  } catch {
    return file;
  }
}

function paste(s, begin) {
  $(".sheet", s)?.remove();
  s.insertAdjacentHTML(
    "beforeend",
    `<div class="sheet" role="dialog" aria-label="Paste a link or a passage"><h2>What are you reading?</h2>
    <textarea rows="4" aria-label="A link, or the passage itself" placeholder="Paste a link, or the passage itself"></textarea>
    <button class="go">Read it with me</button><button class="link" id="close">Never mind</button></div>`,
  );
  const sheet = $(".sheet", s);
  const box = $("textarea", sheet);
  box.focus();
  $("#close", sheet).onclick = () => sheet.remove();
  $(".go", sheet).onclick = (event) => {
    const text = box.value.trim();
    if (!text) return box.focus();
    const link = !/\s/.test(text) && /\./.test(text);
    begin(event.currentTarget, form(link ? { url: text } : { text }), "Reading it...");
  };
}

function read() {
  let line = 0;
  let shown = null; // Which explanation is in the bubble, so "Hear it" can read that instead.
  const s = show(
    "read",
    `${HOME}<h1 class="head">${esc(game.title)}</h1><div class="text grow scroll">${game.lines.map((text, i) => `<span role="button" tabindex="0" data-i="${i}">${esc(text)}</span> `).join("")}
      ${game.trimmed ? "<small>That's enough for one go. Come back for the next bit.</small>" : ""}</div>
    <div class="help">${back("#8fb2ef", "#4d86dd")}<div class="pal">${friend("look")}</div>
      <div class="bubble" aria-live="polite">Tap any line you don't get. I'll explain it.</div>
      <div class="tools"><button class="btn" id="hear">▶ Hear it</button><button class="btn" id="why">But why?</button>
        <div class="lang"><button class="btn" id="mine"></button><label title="Change language">▼<select aria-label="Your language">${Object.entries(hello.languages).map(([code, name]) => `<option value="${code}" ${code === me.language ? "selected" : ""}>${esc(name)}</option>`).join("")}</select></label></div></div>
      <button class="go">Guess what happened!</button></div>`,
  );
  const bubble = $(".bubble", s);
  const spans = $$(".text span", s);
  const mark = (i) => {
    line = i;
    spans.forEach((span, n) => span.classList.toggle("on", n === i));
  };
  let latest = 0;
  async function explain(how, language = "en-IN") {
    const mine = ++latest;
    const asked = line;
    mark(asked);
    hush();
    bubble.textContent = "Hmm...";
    try {
      const told = await api(`passages/${game.id}/explain`, { line: asked, how, language });
      if (mine !== latest) return;
      shown = { line: asked, how, language };
      bubble.innerHTML = `${told.word ? `<b>${esc(told.word)} = ${esc(told.means)}</b>` : ""}${esc(told.text)}`;
      snug(bubble);
      const at = told.word ? game.lines[asked].toLowerCase().indexOf(told.word.toLowerCase()) : -1;
      if (at >= 0) {
        const text = game.lines[asked];
        const end = at + told.word.length;
        spans[asked].innerHTML = `${esc(text.slice(0, at))}<u>${esc(text.slice(at, end))}</u>${esc(text.slice(end))}`;
      }
    } catch (error) {
      if (mine === latest) bubble.textContent = error.message;
    }
  }
  spans.forEach((span, i) => {
    span.onclick = () => {
      mark(i);
      explain("simple");
    };
    span.onkeydown = (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        span.click();
      }
    };
  });
  mark(0);
  const name = () => ($("#mine", s).textContent = `In ${hello.languages[me.language] || "Tamil"}`);
  name();
  $("#why", s).onclick = () => explain("why");
  $("#mine", s).onclick = () => explain(shown?.line === line ? shown.how : "simple", me.language);
  $("select", s).onchange = (event) => {
    me.language = event.target.value;
    keep();
    name();
    $("#mine", s).click();
  };
  $("#hear", s).onclick = async (event) => {
    const button = event.currentTarget;
    await unlock();
    // The line itself, or the explanation when it is in the reader's own language.
    const ask = shown?.line === line && shown.language !== "en-IN" ? shown : { line };
    await busy(button, async () => play(await api(`passages/${game.id}/say`, ask, { raw: true })), "▶ ...");
  };
  $(".go", s).onclick = tell;
}

function tell() {
  const s = show(
    "tell",
    `<div class="stage grow"></div><div class="talk"><div class="bg"><svg viewBox="0 0 390 844" preserveAspectRatio="xMidYMax slice">${fade("#ffc91f", "#f2a900")}</svg></div>
    <div class="pal"></div><div class="side"><div class="cap" aria-live="polite">So? What happened?</div><button class="btn">● Start talking</button><button class="link">Type instead</button></div></div>`,
  );
  const cap = $(".cap", s);
  const button = $(".btn", s);
  const face = (mood) => ($(".pal", s).innerHTML = friend(mood, undefined, game.panels.filter(Boolean).length / game.count));
  let pen = null;
  const draw = (fresh = []) => {
    $(".stage", s).innerHTML = page(game.panels, fresh, 'preserveAspectRatio="xMidYMid meet"');
    pen = null;
  };
  // The voice is the pen: it scribbles in the first blank panel, taller when louder.
  scribble = (value) => {
    if (!s.isConnected) return (scribble = null);
    if (value < 0.08) return;
    if (!pen) {
      const spot = blank(game.panels);
      if (!spot) return;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.id = "voice";
      $(".page", s).append(path);
      pen = { ...spot, path, at: 0, row: 0, d: "" };
    }
    const tall = pen.h / 4;
    const x = pen.x + pen.at;
    const y = pen.y + tall * (pen.row + 0.5);
    const up = Math.min(1, value * 1.6) * tall * 0.55;
    pen.d += pen.at ? `q3-${up} 6 0t5 0` : `M${x} ${y}`;
    pen.at += 11;
    if (pen.at > pen.w - 11) {
      pen.at = 0;
      pen.row = (pen.row + 1) % 4;
      if (!pen.row) pen.d = "";
    }
    pen.path.setAttribute("d", pen.d);
  };
  draw();
  face("look");
  let line = Promise.resolve(); // Clips are sent in order, one at a time.
  let waiting = 0;
  const send = (clip, text) => {
    waiting += 1;
    line = line.then(async () => {
      try {
        const heard = await api(`passages/${game.id}/tell`, said(await clip, text));
        if (heard.said) {
          cap.textContent = heard.said;
          snug(cap);
        }
        for (const { part, scene } of heard.panels) game.panels[part] = scene;
        if (heard.panels.length) {
          draw(heard.panels.map((panel) => panel.part));
          face("shout");
          setTimeout(() => s.isConnected && face("look"), 1600);
          if (game.panels.every(Boolean)) {
            stopListening();
            button.textContent = "That's the story!";
          }
        }
      } catch (error) {
        toast(error.message);
      } finally {
        waiting -= 1;
      }
    });
  };
  const end = () =>
    busy(
      button,
      async () => {
        stopListening();
        await line;
        const { gaps } = await api(`passages/${game.id}/finish`);
        if (gaps.length) gap(gaps);
        else await done();
      },
      waiting || listener ? "One second..." : "Drawing...",
    );
  button.onclick = async () => {
    if (listener || game.panels.some(Boolean)) return end();
    await busy(button, async () => {
      await listen((clip) => send(clip));
      cap.textContent = hello.demo ? "Demo: I can't hear without a Sarvam key, so sample lines play as you talk." : "I'm listening...";
    });
    if (listener) button.textContent = "● That's the story";
  };
  $(".link", s).onclick = (event) => {
    event.currentTarget.remove();
    stopListening();
    button.textContent = "Say it";
    cap.outerHTML = '<textarea rows="3" aria-label="Tell the story" placeholder="So there was this wolf..."></textarea>';
    const box = $("textarea", s);
    box.focus();
    button.onclick = async () => {
      const text = box.value.trim();
      if (!text) return game.panels.some(Boolean) ? end() : box.focus();
      box.value = "";
      send(null, text);
      await busy(button, () => line, "...");
      box.placeholder = "What else happened?";
      if (s.isConnected) button.textContent = "That's the story";
      box.oninput = () => (button.textContent = box.value.trim() ? "Say it" : "That's the story");
    };
  };
}

/** The friend's version of a bit the reader skipped. They can put it right by voice or typing, or just be told. */
function question({ top, scene, says, mood, ask, answer, giveUp, next }) {
  const s = show(
    "gap",
    `${back("#ee4b2b", "#c93317")}${HOME}<div class="cap top"><b>${esc(top)}</b></div>
    <div class="panel slam">${single(scene)}</div>
    <div class="low"><div class="pal">${friend(mood)}</div><div class="bubble" aria-live="polite">${esc(says)}</div></div>
    <button class="go">No! That's not it!</button>
    <div class="alt"><button class="link" id="type">Type instead</button><button class="link" id="show">What happened?</button></div>`,
  );
  const button = $(".go", s);
  const bubble = $(".bubble", s);
  let typing = false;
  const settle = (picture, words, face) => {
    $(".panel", s).outerHTML = `<div class="panel slam">${single(picture)}</div>`;
    $(".pal", s).innerHTML = friend(face);
    bubble.textContent = words;
    $(".alt", s).style.visibility = "hidden";
    $(".sheet", s)?.remove();
    button.textContent = "Keep going!";
    button.onclick = () => busy(button, next, "Drawing...");
  };
  const check = async (body) => {
    button.textContent = "Hmm...";
    const heard = await answer(body);
    if (!s.isConnected) return;
    if (heard.right) return settle(heard.scene, "Ohhh, right!", "shout");
    bubble.textContent = heard.said ? `Really? ${ask}` : "I didn't catch that. Again?";
    button.textContent = "Try again";
  };
  const speak = async () => {
    // Not busy(): while it listens, the same button is the stop button.
    if (button.dataset.on) return;
    button.dataset.on = "1";
    try {
      const clip = await oneAnswer(button);
      if (s.isConnected) await check(said(clip ? await clip : null, ""));
    } catch (error) {
      toast(error.message);
      button.textContent = "Try again";
    }
    delete button.dataset.on;
  };
  button.onclick = speak;
  $("#type", s).onclick = () => {
    if (typing) return;
    typing = true;
    bubble.textContent = ask;
    s.insertAdjacentHTML(
      "beforeend",
      `<div class="sheet"><h2>${esc(ask)}</h2><input type="text" aria-label="Your answer" maxlength="300"><button class="go">Tell them</button></div>`,
    );
    const box = $(".sheet input", s);
    box.focus();
    const submit = () => box.value.trim() && busy($(".sheet .go", s), () => check(said(null, box.value)), "Hmm...");
    $(".sheet .go", s).onclick = submit;
    box.onkeydown = (event) => event.key === "Enter" && submit();
  };
  $("#show", s).onclick = (event) =>
    busy(event.currentTarget, async () => {
      stopListening();
      const truth = await giveUp();
      settle(truth.scene, truth.text, "look");
    });
  return s;
}

function gap(gaps) {
  const [first, ...rest] = gaps;
  question({
    top: "You skipped a bit. So I drew it.",
    scene: first.scene,
    says: first.line,
    mood: "sly",
    ask: first.ask,
    answer: async (body) => {
      const heard = await api(`passages/${game.id}/fix/${first.part}`, body);
      if (heard.right) game.panels[first.part] = heard.scene;
      return heard;
    },
    giveUp: () => api(`passages/${game.id}/reveal/${first.part}`),
    next: () => (rest.length ? gap(rest) : done()),
  });
  if (!hello.demo) api(`passages/${game.id}/say`, { part: first.part }, { raw: true }).then(play).catch(() => {});
}

async function done() {
  result = await api(`passages/${game.id}/done`);
  const now = me.now;
  const book = open(game.book);
  if (game.book === ARTICLES && now) me.now = now; // An article doesn't replace the book on the go.
  book.pages = [...book.pages, { title: result.title, panels: result.panels, said: result.said.slice(0, 500) }].slice(-80);
  Object.assign(result, { id: game.id, book: book.title, page: book.pages.length });
  me.weeks = { [week()]: (me.weeks[week()] || 0) + 1 };
  keep();
  finished();
}

function finished() {
  const s = show(
    "page",
    `${back("#1f4fa8", "#122a5c")}${HOME}<div class="top"><svg viewBox="0 0 390 74" width="100%" role="img" aria-label="You made this!">${sfx("YOU MADE THIS!", 172, 56, 47, "#ffc91f", -3)}</svg></div>
    <div class="sheet-wrap"><div class="comic slam">${page(result.panels)}</div></div>
    <div class="cap"><b>${esc(result.book)}, page ${result.page}.</b><br>Put it down whenever you like. I'll keep your place.</div>
    <div class="row bang"><button class="link" id="share">Share my comic</button><button class="link" id="send">Send to my club</button></div>
    <button class="go">Keep reading!</button>`,
  );
  // Drawn ahead of time, because phones only allow sharing right after a tap.
  const ready = new Promise((ok) => setTimeout(ok, 700)).then(poster);
  ready.catch(() => {});
  $("#share", s).onclick = (event) => busy(event.currentTarget, async () => share(await ready), "Inking...");
  $("#send", s).onclick = (event) => sendToClub(event.currentTarget, result.id);
  $(".go", s).onclick = cover;
}

/** The comic as a picture, with its lettering built in. */
async function poster() {
  const css = await (await fetch("https://fonts.googleapis.com/css2?family=Bangers")).text();
  const link = css.match(/url\((https:[^)]+)\)(?![\s\S]*url\()/)?.[1];
  let font = "";
  if (link) {
    const blob = await (await fetch(link)).blob();
    font = await new Promise((ok) => {
      const reader = new FileReader();
      reader.onload = () => ok(reader.result);
      reader.readAsDataURL(blob);
    });
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 390 690" width="1170" height="2070"><style>@font-face{font-family:Bangers;src:url(${font})}</style><defs>${DEFS}</defs><rect width="390" height="690" fill="#f6ecd2"/><svg y="6" width="390" height="602" viewBox="0 0 390 602">${page(result.panels).replace(/^<svg[^>]*>|<\/svg>$/g, "")}</svg><g font-family="Bangers" fill="#15110f"><text x="14" y="642" font-size="26" letter-spacing=".5">${esc(result.book.slice(0, 26))}</text><text x="14" y="670" font-size="17">Page ${result.page} of my comic</text></g>${sfx("RETOLD", 318, 666, 40, "#ffc91f", -3)}</svg>`;
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await image.decode();
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = [1170, 2070];
  canvas.getContext("2d").drawImage(image, 0, 0);
  return new Promise((ok) => canvas.toBlob(ok, "image/png"));
}

async function share(blob) {
  const file = new File([blob], "my-retold-comic.png", { type: "image/png" });
  if (navigator.canShare?.({ files: [file] })) {
    await navigator.share({ files: [file] }).catch((error) => {
      if (error.name !== "AbortError") throw new Error("Sharing didn't work. Try again.");
    });
  } else {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = file.name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    toast("Saved to your downloads.");
  }
}

let sending = null; // A page waiting for the reader to join a club first.
async function sendToClub(button, id) {
  if (!me.member) {
    sending = id;
    return club();
  }
  await busy(button, async () => clubView(await api("club/pages", { id })), "Sending...");
}

function today() {
  if (recap) return strip();
  const s = show(
    "today",
    `${HOME}<div class="top"><h1>Your day</h1><p>What did you read today? You've got one minute.</p></div>
    <div class="grow scroll" style="padding:0 16px"><div class="cap" aria-live="polite">Say it out loud, in any language. I'll turn it into a strip.</div></div>
    <div class="talk"><div class="bg"><svg viewBox="0 0 390 844" preserveAspectRatio="xMidYMax slice">${fade("#ffc91f", "#f2a900")}</svg></div><div class="pal">${friend("look")}</div>
    <div class="side" style="justify-content:center"><button class="btn">● Start my minute</button><button class="link">Type instead</button></div></div>`,
  );
  const button = $(".btn", s);
  const clips = [];
  let clock;
  const make = (data) =>
    busy(
      button,
      async () => {
        recap = await api("today", data);
        strip();
      },
      "Drawing...",
    );
  const end = async () => {
    clearInterval(clock);
    stopListening();
    const data = new FormData();
    for (const clip of await Promise.all(clips.splice(0))) data.append("clips", clip, "clip.wav");
    if (![...data.keys()].length) {
      button.textContent = "● Start my minute";
      return toast("I didn't hear anything. Try again?");
    }
    button.textContent = "● Start my minute";
    await make(data);
  };
  button.onclick = async () => {
    if (listener) return end();
    await busy(button, () => listen((clip) => clips.push(clip)));
    if (!listener) return;
    let left = 60;
    button.textContent = `● Done (${left})`;
    clock = setInterval(() => {
      if (!s.isConnected) return clearInterval(clock);
      left -= 1;
      button.textContent = `● Done (${left})`;
      if (left <= 0) end();
    }, 1000);
  };
  $(".link", s).onclick = (event) => {
    event.currentTarget.remove();
    clearInterval(clock);
    stopListening();
    $(".cap", s).outerHTML = '<textarea rows="5" aria-label="What you read today" placeholder="Today I read..."></textarea>';
    $("textarea", s).focus();
    button.textContent = "Make my strip";
    button.onclick = () => {
      const text = $("textarea", s).value.trim();
      if (text) make(form({ text }));
      else $("textarea", s).focus();
    };
  };
}

function strip() {
  const s = show(
    "today",
    `${HOME}<div class="top"><h1>Today's strip</h1><p>You had one minute. This is what you said.</p></div>
    <div class="strip grow scroll">${recap.strip.map(({ caption, scene }) => `<div class="cell slam">${picture(scene, true)}<div class="cap">${esc(caption)}</div></div>`).join("")}</div>
    <button class="go">Send to my club</button>`,
  );
  $(".go", s).onclick = (event) => sendToClub(event.currentTarget, recap.id);
}

async function club() {
  if (me.member) {
    try {
      return clubView(await api("club", null, { method: "GET" }));
    } catch (error) {
      if (!/Join the club/.test(error.message)) {
        toast(error.message);
        return $("section") || cover();
      }
      me.member = "";
      keep();
    }
  }
  const s = show(
    "club",
    `${back("#8fb2ef", "#4d86dd")}${HOME}<div class="in grow scroll"><h1>${invited ? "Join the club" : "Book club"}</h1><div class="cap">Read with your friends. Every page anyone tells goes into one comic you all make together. No spoilers: a friend's page stays shut until you've read it too.</div>
    <form><input type="text" id="name" maxlength="20" placeholder="Your name" aria-label="Your name" autocomplete="given-name" required>
      <input type="text" id="code" maxlength="8" placeholder="Club code" aria-label="Club code, if you have one" value="${esc(invited)}" autocapitalize="characters" autocomplete="off">
      <button class="go">${invited ? "Join" : "Start or join"}</button><p>No code? Leave it empty and I'll start a club for you.</p></form></div>`,
  );
  $("form", s).onsubmit = (event) => {
    event.preventDefault();
    busy($(".go", s), async () => {
      const name = $("#name", s).value.trim();
      const code = $("#code", s).value.trim();
      const joined = code ? await api(`clubs/${encodeURIComponent(code)}/join`, { name }) : await api("clubs", { club: `${name}'s club`, name });
      me.member = joined.member;
      keep();
      const id = sending;
      sending = null;
      clubView(id ? await api("club/pages", { id }) : await api("club", null, { method: "GET" }));
    });
  };
}

function clubView(view) {
  const left = Math.max(0, view.goal - view.pages);
  const card = (name, right, latest, mine) =>
    `<div class="card ${mine ? "me" : ""}">${latest?.scene ? picture(latest.scene) : single(null)}<div class="who"><span>${esc(name)}</span><span>${esc(right)}</span></div>
    <p style="padding:2px 9px 4px;font-size:15px">${latest ? (latest.locked ? `Read ${esc(latest.title)} to see it` : esc(latest.title)) : "Nothing yet"}</p></div>`;
  const s = show(
    "club",
    `${back("#8fb2ef", "#4d86dd")}${HOME}<div class="in grow scroll"><h1>${esc(view.name)}</h1><div class="cap"><b>${view.pages} of ${view.goal} pages told.</b><div class="bar"><i style="width:${Math.min(100, (view.pages / view.goal) * 100)}%"></i></div>
      ${left ? `${left} more this week and your comic goes to print.` : "Your comic is ready. You all made this."} ${view.points} points together.</div>
    <div class="grid">${view.members.map((member) => card(member.me ? "You" : member.name, member.points, member.latest, member.me)).join("")}</div>
    ${view.issue ? `<h1>This week's issue</h1><div class="grid">${view.issue.map((item) => card(item.name, "", item, false)).join("")}</div>` : ""}</div>
    <button class="link bang" id="invite" style="font-size:22px">Invite a friend (${esc(view.code)})</button><button class="go">Tell a page!</button>`,
  );
  $(".go", s).onclick = cover;
  $("#invite", s).onclick = async () => {
    const url = `${location.origin}/?club=${view.code}`;
    try {
      if (navigator.share) await navigator.share({ title: "Join my Retold club", url });
      else {
        await navigator.clipboard.writeText(url);
        toast("Link copied. Send it to a friend.");
      }
    } catch (error) {
      if (error.name !== "AbortError") toast(`Your club code is ${view.code}`);
    }
  };
}

/* ---------- go ---------- */
try {
  hello = await api("hello", null, { method: "GET" });
} catch (error) {
  toast(error.message);
}
if (!(me.language in hello.languages)) me.language = Object.keys(hello.languages)[0];
if (invited && !me.member) club();
else cover();
