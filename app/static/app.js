import { KING_DEFS, NIGHT_DEFS, betaal, king, wake } from "/static/cast.js";
import { diagram, gapIn } from "/static/charts.js";
import { DEFS, blank, esc, page, picture, sfx, single } from "/static/kit.js";
import { together } from "/static/account.js";
import { Listener, haunting, hush, play, record, unlock } from "/static/audio.js";
import { TALES, blow, carrying, country, milestones, mist } from "/static/road.js";

const $ = (q, root = document) => root.querySelector(q);
const $$ = (q, root = document) => [...root.querySelectorAll(q)];
const app = $("#app");
$("#defs").innerHTML = `<defs>${DEFS}${KING_DEFS}${NIGHT_DEFS}</defs>`;

/** A finished or half-told page: a comic, or a diagram if that suits the piece better. */
const sheet = (chart, panels, fresh, at) => (chart ? diagram(chart, panels, fresh, at) : page(panels, fresh, at));

/* ---------- what this phone remembers ---------- */
const saved = JSON.parse(localStorage.getItem("betaal") || localStorage.getItem("retold") || "{}");
const me = { language: "ta-IN", books: [], now: "", met: false, weeks: {}, member: "", road: null, ...saved };
for (const old of ["missed", "known", "why"]) delete me[old];
me.id ??= crypto.randomUUID?.() || String(Math.random()).slice(2);
me.name ??= "";
let leaving = false; // Set while another reader is taking over, so this one is not saved on top of them.
const store = () => {
  try {
    localStorage.setItem("betaal", JSON.stringify(me));
  } catch {
    toast("There's no room left on this device, so I couldn't save that. Signing in keeps your shelf safe.");
  }
};
const keep = () => {
  if (leaving) return;
  if (me.account) me.account.unsaved = true;
  store();
  if (me.account) sendSoon();
};

/* ---------- a shelf that follows its reader, once they sign in with Google ---------- */
/** Everything but what belongs to this device. */
const luggage = () => {
  const { id, account, ...rest } = me;
  return rest;
};
/** Swaps in a shelf from their account, keeping this device's own details. */
function unpack(shelf, rev, unsaved = false) {
  const { id, account } = me;
  Object.assign(me, { books: [], now: "", weeks: {}, member: "", road: null, name: "" }, shelf, { id, account: { ...account, rev, unsaved } });
  me.mind = { ...blankMind(), ...me.mind };
  store();
}
let posting = 0;
const sendSoon = () => {
  clearTimeout(posting);
  posting = setTimeout(() => send().catch(() => {}), 1500); // No signal? It goes with the next page, or next time they open Betaal.
};
/** Saves the shelf to their account. If another device saved first, the two are put together and sent again. */
async function send(goes = 3) {
  clearTimeout(posting);
  if (!me.account?.unsaved || me.account.asleep) return;
  me.account.unsaved = false;
  try {
    me.account.rev = (await api("account", { who: me.account.who, rev: me.account.rev, shelf: luggage() }, { method: "PUT" })).rev;
    store();
  } catch (error) {
    me.account.unsaved = true;
    if (error.status === 409 && error.problem.rev && goes) {
      unpack(together(luggage(), error.problem.shelf || {}), error.problem.rev, true);
      return send(goes - 1);
    }
    if (error.status === 401) me.account.asleep = true; // Signed out by time. Their profile offers to sign in again.
    store();
    throw error;
  }
}
/** When Betaal opens: whatever was read on another device since. */
async function catchUp() {
  if (!me.account || me.account.asleep) return;
  try {
    const { who, shelf, rev } = await api("account", null, { method: "GET" });
    if (who !== me.account.who) me.account.asleep = true;
    else if (rev !== me.account.rev && shelf) unpack(me.account.unsaved ? together(luggage(), shelf) : shelf, rev, me.account.unsaved);
    else if (!rev) me.account = { who, rev: 0, unsaved: true };
  } catch (error) {
    if (error.status === 401) me.account.asleep = true;
  }
  store();
  if (me.account.unsaved) sendSoon();
}
/** Google doesn't allow its sign-in inside other apps, so the Android app leaves it out. */
const canSignIn = () => hello.google && !("BetaalApp" in window);
let google = null;
const googleKit = () =>
  (google ??= new Promise((ready, fail) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.onload = () => ready(window.google.accounts.id);
    script.onerror = () => {
      google = null;
      script.remove();
      fail(new Error("I couldn't reach Google. Try again."));
    };
    document.head.append(script);
  }));
function signIn(s, next) {
  const sheet = popUp(
    s,
    `<div class="sheet" aria-label="Keep my shelf everywhere"><h2>Keep my shelf everywhere</h2><p>Sign in, and your books, your comics and what I remember about you turn up on any phone or computer you use.</p>
    <div id="google"></div><p class="fine">I don't keep your name, email or picture from Google. <a href="/privacy" target="_blank">What I do keep</a></p><button class="link">Not now</button></div>`,
  );
  $(".link", sheet).onclick = () => shut(s);
  $(".link", sheet).focus();
  googleKit()
    .then((kit) => {
      if (!sheet.isConnected) return;
      kit.initialize({
        client_id: hello.google,
        callback: async ({ credential }) => {
          try {
            const { who, shelf, rev } = await api("account", { credential });
            const twin = others().find((one) => one.account?.who === who);
            if (twin && me.account?.who !== who) return become({ ...twin, account: { ...twin.account, asleep: false } }); // That's another reader of this phone.
            if (me.account && me.account.who !== who) throw new Error("That's a different Google account from last time. Pick the other one.");
            me.account = { who, rev, unsaved: true };
            unpack(shelf ? together(luggage(), shelf) : luggage(), rev, true);
            if (sheet.isConnected) shut(s);
            await send().catch(() => {});
            toast(me.account.unsaved ? "You're in. I'll save your shelf when the signal's better." : "You're in. Your shelf is safe with me.");
            next();
          } catch (error) {
            toast(error.message);
          }
        },
      });
      kit.renderButton($("#google", sheet), { theme: "outline", size: "large", text: "signin_with", shape: "rectangular", width: 260 });
    })
    .catch((error) => toast(error.message));
}
/** Saves everything, then takes the shelf off this device. It waits in their account. */
async function signOut() {
  if (!me.account.asleep) {
    await send();
    await api("account/out");
  }
  become(others()[0] || {}, false);
}

/* ---------- the readers of this phone, and what Betaal remembers about each ---------- */
const MOST_READERS = 6;
const others = () => JSON.parse(localStorage.getItem("betaal-others") || "[]");
/** Hands the phone to another reader. Everyone has their own books, road and memory. */
function become(reader, stay = true) {
  const rest = others().filter((one) => one.id !== reader.id);
  leaving = true;
  localStorage.setItem("betaal-others", JSON.stringify(stay ? [...rest, me] : rest));
  localStorage.setItem("betaal", JSON.stringify(reader));
  location.replace(location.pathname);
}
const blankMind = () => ({ kinds: {}, knows: [], views: [], tongues: [], asked: 0, pages: 0, brought: [], taste: "" });
me.mind = { ...blankMind(), ...me.mind };
/** The kinds of things this reader skips more than a third of the time, worst first. */
const misses = () =>
  Object.entries(me.mind.kinds)
    .map(([kind, [seen, missed]]) => ({ kind, seen, rate: missed / seen }))
    .filter(({ seen, rate }) => seen >= 3 && rate > 0.34)
    .sort((a, b) => b.rate - a.rate)
    .map(({ kind }) => kind)
    .slice(0, 3);
/** They ask about four or more lines on a usual page, so he keeps it simple. */
const simple = () => me.mind.pages >= 2 && me.mind.asked / me.mind.pages >= 4;
/** Their last three explanations were in their own language, so he starts there. */
const inTheirs = () => me.mind.tongues.length >= 3 && me.mind.tongues.every((tongue) => tongue === me.language);
/** What goes along with a page, so Betaal can talk to this reader and not just anyone. */
const mind = () =>
  JSON.stringify({ name: me.name, misses: misses(), knows: me.mind.knows.slice(-20), views: me.mind.views.slice(-4), simple: simple() });
const note = (list, item, most) => [...list.filter((one) => one !== item), item].slice(-most);
/** What one finished page says about its reader. */
function learn(page) {
  for (const { kind, kept } of page.parts) {
    const [seen, missed] = me.mind.kinds[kind] || [0, 0];
    me.mind.kinds[kind] = [seen + 1, missed + !kept];
  }
  me.mind.pages += 1;
  if (page.view) me.mind.views = note(me.mind.views, page.view, 6);
}

/* Old pages come back when they are about to fade: after a day, then three, then a week, then three weeks. */
const WAITS = [1, 3, 7, 21];
/** The details of a page the reader keeps missing, worst first. Each one comes back until they get it right. */
const slipping = (page) =>
  Object.entries(page.missed || {})
    .map(([i, { times, line }]) => ({ i: Number(i), times, line }))
    .filter(({ i }) => page.parts?.[i])
    .sort((a, b) => b.times - a.times);
/** Gave up on a detail, or needed three goes at it. */
const slip = (missed = {}, i, line) => ({ ...missed, [i]: { times: (missed[i]?.times || 0) + 1, line: line.slice(0, 400) } });
const later = (days) => new Date(Date.now() + days * 864e5).toLocaleDateString("en-CA");
/** The page most in need of remembering today, if there is one. */
function fading() {
  const found = me.books.flatMap((book) => book.pages.filter((page) => page.parts && page.due <= date()).map((page) => ({ book, page })));
  return found.sort((a, b) => (a.page.due < b.page.due ? -1 : 1))[0];
}
const week = () => {
  const monday = new Date();
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
  return monday.toLocaleDateString("en-CA");
};
const ARTICLES = "Blogs and articles";
/** The book being read now, if there is one. Every page told goes into that book's comic. */
const reading = () => me.books.find((book) => book.title === me.now);
/** Gives a book its real name once its first page is told. If that book is already on the shelf, the page joins it. */
function rename(from, to) {
  to = to.trim().slice(0, 60);
  const book = me.books.find((one) => one.title === from);
  const same = me.books.find((one) => one !== book && one.title.toLowerCase() === to.toLowerCase());
  if (same) {
    same.pages = [...same.pages, ...book.pages];
    me.books = me.books.filter((one) => one !== book);
  } else book.title = to;
  me.now = same?.title || to;
  keep();
}
function open(title) {
  title = title.trim().slice(0, 60);
  let book = me.books.find((other) => other.title.toLowerCase() === title.toLowerCase());
  if (!book) me.books.push((book = { title, pages: [] }));
  me.now = book.title;
  me.met = true;
  keep();
  return book;
}
/* The night road: the reader is King Vikram, and every page told carries Betaal one step from his tree. */
const PATIENCE = 3; // Days without a page before he flies home.
const date = () => new Date().toLocaleDateString("en-CA");
const daysAway = () => Math.round((Date.parse(date()) - Date.parse(me.road.last)) / 864e5) || 0;
function road() {
  // Pages told before there was a road still count.
  me.road ??= { step: me.books.reduce((sum, book) => sum + book.pages.length, 0) % TALES, last: date(), away: false, trips: 0 };
  if (!me.road.away && me.road.step && daysAway() >= PATIENCE) me.road.away = true;
  return me.road;
}
/** One page told. If he had flown home, it fetches him back to where the king left off. */
function walk() {
  const now = road();
  const fetched = now.away;
  if (!fetched) now.step = now.step >= TALES ? 1 : now.step + 1;
  if (!fetched && now.step === TALES) now.trips += 1;
  Object.assign(now, { away: false, last: date() });
  if (fetched) return "He's back over your shoulder. Walk on!";
  if (now.step === TALES) return "You carried him the whole way. Nobody's done that in 900 years!";
  return `That's ${now.step} of ${TALES} tales. I'll keep your place.`;
}
const pagesOf = (book) => `${book.pages.length} ${book.pages.length === 1 ? "page" : "pages"}`;

let hello = { demo: false, languages: { "ta-IN": "Tamil" } };
let game = null; // The passage being read.
let result = null; // The finished page.
let recap = null; // Today's strip.
let listener = null;
const DESK = matchMedia("(min-width: 900px) and (hover: hover) and (pointer: fine)"); // A computer, where people read articles more than paper.
let shared = ""; // A link or some text sent here from another app, waiting to be opened.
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
  Object.assign(error, { status: response.status, problem });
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
  const lines = [label].flat();
  let turn = 0;
  button.disabled = true;
  if (label) button.textContent = lines[0];
  // A long wait gets a new line every so often, and stays on the last one.
  const chatter = setInterval(() => button.isConnected && lines[turn + 1] && (button.textContent = lines[++turn]), 2200);
  try {
    return await job();
  } catch (error) {
    toast(error.message);
  } finally {
    clearInterval(chatter);
    button.disabled = false;
    if (label && button.textContent === lines[turn]) button.innerHTML = before;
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
  for (let size = parseFloat(getComputedStyle(box).fontSize); size > 11.5 && box.scrollHeight > box.clientHeight + 1; ) {
    box.style.fontSize = `${(size -= 1)}px`;
  }
  // A language's letters load the first time they are used, and change the size of the text.
  if (again) document.fonts.ready.then(() => box.isConnected && snug(box, false));
}

const HOME = '<button class="home" aria-label="Back to the cover"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4.5 7.5 12l7.5 7.5"/></svg></button>';
const bar = (title, over = "") => `<header class="bar">${HOME}<h1>${over ? `<small>${esc(over)}</small>` : ""}${esc(title)}</h1></header>`;
/** Betaal hanging from the edge above him, with what he's saying. */
/** Where he lives: a full moon, and the banyan tree he hangs from. */
const TREE = `<svg class="scene" viewBox="0 0 390 440" preserveAspectRatio="xMidYMin slice" aria-hidden="true"><rect width="390" height="440" fill="#1d6f78"/><rect width="390" height="250" fill="#1a2750"/><rect y="150" width="390" height="290" fill="url(#mist)"/>
<g filter="url(#ink)"><path d="M0 252Q90 214 190 246T390 226V262Q290 250 190 270T0 284Z" fill="#1d6f78"/><circle cx="150" cy="214" r="136" fill="#f0c95a"/></g><circle cx="150" cy="214" r="136" fill="url(#d1)" opacity=".28"/>
<g filter="url(#ink)" fill="#231a1c"><path d="M0 0H390V34Q330 30 292 44T206 38Q160 58 104 42T0 66Z"/><path d="M38 48Q42 120 34 176Q30 120 26 54ZM84 44Q90 86 84 128Q78 90 76 44ZM232 36Q240 96 230 158Q226 96 222 38ZM300 36Q306 110 298 186Q290 110 290 38ZM346 30Q356 88 348 132Q340 84 338 30ZM262 40Q266 66 262 92Q256 66 255 40Z"/><path d="M326 74q8-9 15 0q7-9 15 0q-3 2-5 7q-5-4-10 1q-5-5-10-1q-2-5-5-7ZM250 118q6-7 11 0q5-7 11 0q-2 2-4 5q-4-3-7 1q-3-4-7-1q-2-3-4-5Z" fill="#231a1c"/><path d="M0 398Q60 376 128 392T270 388T390 396V440H0Z" fill="#14233f"/></g></svg>`;
const hanging = (mood, words) => `<div class="hang">${TREE}<div class="pal">${betaal(mood)}</div><div class="say"><div class="bubble" aria-live="polite">${words}</div></div></div>`;

const READING = ["Reading it...", "Squinting at the small print...", "Working out what matters...", "Sharpening my pencil...", "Nearly there..."];
/** Opens a page of anything: a photo, a file, a link, some text or a sample. */
const begin = (button, fields, label) =>
  busy(
    button,
    async () => {
      const which = fields.get("sample");
      fields.append("mind", mind());
      game = await api("passages", fields);
      game.panels = Array(game.count).fill(null);
      game.sample = which;
      // A link is its own thing, so it never lands in the middle of a novel.
      game.book = fields.has("url") ? ARTICLES : which ? game.title : me.now || game.title;
      game.aside = fields.has("url") || Boolean(which); // Neither one becomes the book on the go.
      game.unnamed = !game.aside && !me.now;
      const s = read();
      if (!game.aside && me.now && game.title.toLowerCase() !== me.now.toLowerCase()) whose(s);
    },
    label,
  );
/** Which book a new page goes in. He asks before it's told, so it never lands in the wrong one. */
function whose(s) {
  const rest = me.books.filter(({ title, pages }) => title !== me.now && title !== ARTICLES && !pages.some((page) => page.sample));
  const sheet = popUp(
    s,
    `<div class="sheet" aria-label="Which book is this page from?"><h2>Is this from ${esc(me.now)}?</h2><p>So I put it with the right pages.</p>
    <button class="go">Yes, same book</button>${rest.slice(-3).reverse().map(({ title }) => `<button class="btn other" data-title="${esc(title)}">${esc(title)}</button>`).join("")}
    <button class="link">No, something else</button></div>`,
  );
  const pick = (title) => {
    game.book = title;
    shut(s);
  };
  $(".go", sheet).onclick = () => pick(me.now);
  for (const other of $$(".other", sheet)) other.onclick = () => pick(other.dataset.title);
  // Something new gets its name once it's told, like any first page.
  $(".link", sheet).onclick = () => {
    game.unnamed = true;
    pick(game.title);
  };
  $(".go", sheet).focus();
}
/** The next page of a sample, "end" when there is no more of it, or nothing for a real book. */
const following = (page) => (page?.panels[0]?.art === "land1" ? "story2" : page?.sample ? "end" : "");
function onward(s, page, button) {
  const next = following(page);
  if (next === "end") return theEnd(s, page);
  if (next) return begin(button, form({ sample: next }), "Turning the page...");
  cover();
}
/** A sample stops somewhere, and says so. */
function theEnd(s, page) {
  const story = page.sample === "story2";
  const sheet = popUp(
    s,
    `<div class="sheet" aria-label="The end of the sample"><h2>That's all I've got of this one!</h2><p>${story ? "That's how Tolstoy ends it. More of his stories are free to read online at Project Gutenberg. Bring me one, or whatever you're reading." : "That was the whole piece. Bring me something you want to understand: a page, an article, anything."}</p>
    <button class="go">Bring my own page</button><button class="link">Stay here</button></div>`,
  );
  $(".go", sheet).onclick = cover;
  $(".go", sheet).focus();
  $(".link", sheet).onclick = () => shut(s);
}

function cover() {
  const book = reading();
  const told = book?.pages.length;
  const desk = DESK.matches && !hello.demo;
  const { step, away } = road();
  const carried = step > 0 && !away;
  const old = fading();
  const words = old && !away
    ? `${me.name ? `${esc(me.name)}, I` : "I"} was thinking about ${esc(old.book.title)}. Hmm...`
    : away
    ? `${daysAway()} days without a page! I went home.`
    : step === TALES
      ? "We made it! Shall we go again?"
      : told
        ? ["And then? What happened next?!", "Tired already? One more page!", "Mind the puddle. What happened next?"][step % 3]
        : book
          ? "Good pick! Now show me a page of it."
          : step
            ? "What are we reading next?"
            : "My head's empty. Tell me a story!";
  const s = show(
    "cover",
    `<div class="mast"><div class="no">No.<b>${book ? me.books.reduce((sum, b) => sum + b.pages.length, 0) + 1 : 1}</b></div><svg class="name" viewBox="0 0 300 84" role="img" aria-label="Betaal"><g font-family="Bangers" text-anchor="middle" font-size="84" letter-spacing="4" aria-hidden="true"><text x="154" y="74" fill="#231a1c" stroke="#231a1c" stroke-width="12" stroke-linejoin="round">BETAAL</text><text x="149" y="70" fill="#cf4527" stroke="#f6ead0" stroke-width="3" paint-order="stroke">BETAAL</text></g></svg>${canSignIn() && (!me.account || me.account.asleep) ? '<button class="join" id="in" aria-label="Sign in with Google to keep your shelf on every device">Sign<br>in</button>' : ""}</div>
    ${carried ? `<div class="art road"><div class="view" role="img" aria-label="Betaal rides on King Vikram's back along the night road, talking in his ear.">${country(step)}${mist("behind")}${carrying()}${mist("front")}</div><div class="say"><div class="bubble">${words}</div></div></div>` : `<div class="art">
      <div class="frame">${TREE}${king()}</div><div class="pal">${betaal(away ? "sly" : told ? "shout" : "look")}</div>
      <p class="box">${away ? "He flew back<br>to his tree!" : "You read it.<br>He gets it wrong."}</p>
      <div class="say"><div class="bubble">${words}</div></div></div>`}
    <div class="way"><button id="road" aria-label="The night road: ${step} of ${TALES} tales carried${away ? ". Betaal has flown home" : ""}. What is this?">${milestones(step, away)}</button>${old ? `<button id="recall"><b>Still remember?</b><small>One panel is wrong</small></button>` : book ? `<button id="now"><b>${esc(book.title)}</b><small>${told ? `${pagesOf(book)}. Turn back` : "Read, then tell me"}</small></button>` : `<p><b>The night road</b><small>${step} of ${TALES} tales</small></p>`}</div>
    <div class="coupon"><p><span>To</span> Betaal, ${carried ? "over my shoulder" : "up the banyan tree"}</p><p><span>Here's</span> what I'm reading:</p>
      ${desk ? '<textarea id="box" rows="4" aria-label="A link, or the passage itself" placeholder="Paste a link or a passage"></textarea>' : ""}
      <button class="go" id="scan">${hello.demo ? "Try the sample" : desk ? "Read it with me" : "Scan a page"}</button>
      <div class="links">${desk ? '<button class="link" id="snap" aria-label="Open a photo of a page">a photo</button>' : '<button class="link" id="paste">Paste text or link</button>'}<button class="link" id="drop" aria-label="Open a file">a file</button></div>
      <div class="links try"><span>Or try</span><button class="link" id="sample" aria-label="Try a story, How Much Land Does a Man Need?">a story</button><button class="link" id="tech" aria-label="Try an explainer, how a web page loads">an explainer</button></div>${desk ? '<p class="drop">Or drop a file anywhere on this page.</p>' : ""}</div>
    <nav><button id="to-shelf">Books</button><button id="to-today">My day</button><button id="to-club">Club</button><button id="to-me" aria-label="${me.name ? `${esc(me.name)}, and what Betaal remembers` : "You, and what Betaal remembers"}">${esc(me.name || "Me")}</button></nav>
    <input class="sr" type="file" id="photo" accept="image/*" capture="environment" tabindex="-1" aria-hidden="true">
    <input class="sr" type="file" id="file" accept="image/*,application/pdf,.txt,.md,text/plain" tabindex="-1" aria-hidden="true">`,
  );
  if (carried) blow($(".duo", s)).catch(() => {});
  if ($("#in", s)) $("#in", s).onclick = () => signIn(s, cover);
  const scan = $("#scan", s);
  const sample = (which) => (event) => begin(event.currentTarget, form({ sample: which }), "Opening...");
  scan.onclick = hello.demo ? sample("story") : desk ? () => openText(scan, $("#box", s), begin) : () => $("#photo", s).click();
  $("#sample", s).onclick = sample("story");
  $("#tech", s).onclick = sample("tech");
  $("#drop", s).onclick = () => $("#file", s).click();
  const take = (file) => {
    const data = new FormData();
    const small = shrink(file).then((photo) => data.append("file", photo, file.name)); // Uploads faster, reads just as well.
    small.then(() => begin(scan, data, READING));
  };
  for (const input of $$("input[type=file]", s))
    input.onchange = () => {
      const file = input.files[0];
      input.value = "";
      if (file) take(file);
    };
  // Dropped or pasted on the cover: a file opens straight away, a link or passage waits for a tap.
  s.receive = (files, text) => {
    if (scan.disabled) return;
    if (files[0]) take(files[0]);
    else if (text.trim()) offer(text.trim());
  };
  const offer = (text) => {
    if (!desk) return paste(s, begin, text);
    $("#box", s).value = text;
    scan.focus();
  };
  if (desk) $("#snap", s).onclick = () => $("#photo", s).click();
  else $("#paste", s).onclick = () => paste(s, begin);
  $("#to-today", s).onclick = today;
  $("#to-club", s).onclick = club;
  $("#to-shelf", s).onclick = shelf;
  $("#to-me", s).onclick = profile;
  $("#road", s).onclick = () => tale(s);
  if (old) $("#recall", s).onclick = (event) => recall(event.currentTarget, old.book, old.page);
  else if (book) $("#now", s).onclick = () => (told ? story(book) : shelf());
  if (shared) {
    offer(shared);
    shared = "";
  } else if (!me.met) welcome(s, sample);
}

/** Take what another app sent, from #link= or #text=. A hash never leaves the phone, so the server's logs don't see it. */
function receive() {
  const sent = new URLSearchParams(location.hash.slice(1));
  const text = (sent.get("link") || sent.get("text") || "").trim();
  if (!text) return false;
  history.replaceState(null, "", location.pathname + location.search);
  // Apps often send "The headline https://...", and it's the page they mean.
  const link = text.match(/https?:\/\/\S+/)?.[0];
  shared = link && text.replace(link, "").split(/\s+/).length < 40 ? link : text;
  return true;
}
addEventListener("hashchange", () => {
  if (!receive()) return;
  if ($("#tell, #gap, #page, #today")) toast("Finish this one first. I'll open that next.");
  else cover();
});

/* ---------- pop-ups ---------- */
let opener = null; // What was pressed to open the pop-up, so the keyboard goes back to it.
/** Opens a pop-up. Until it shuts, nothing behind it can be tapped or reached with Tab. */
function popUp(s, html) {
  shut(s);
  opener = document.activeElement;
  for (const behind of s.children) behind.inert = true;
  s.insertAdjacentHTML("beforeend", html);
  const sheet = $(".sheet", s);
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.dataset.at = performance.now();
  // Escape, a tap outside and the Android app's back button all press the pop-up's link, so one without a link gets a hidden one.
  if (!$("button.link", sheet)) {
    const link = Object.assign(document.createElement("button"), { type: "button", className: "link", hidden: true });
    link.onclick = () => $(".close", sheet).click();
    sheet.append(link);
  }
  return sheet;
}
function shut(s) {
  const sheet = $(".sheet", s);
  if (!sheet) return;
  sheet.remove();
  for (const behind of s.children) behind.inert = false;
  if (opener?.isConnected) opener.focus({ preventScroll: true });
  opener = null;
}
// Every pop-up has a link that closes it. Escape and a tap outside press that link.
addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !event.isComposing) $(".sheet .link")?.click();
});
let pressed = null;
addEventListener("pointerdown", (event) => (pressed = event.target));
addEventListener("click", (event) => {
  const sheet = $(".sheet");
  if (!sheet || event.timeStamp < Number(sheet.dataset.at) || sheet.contains(event.target) || sheet.contains(pressed)) return;
  // A stray tap doesn't throw away what's been typed.
  if ($$("input, textarea", sheet).some((box) => box.value.trim())) return;
  $(".link", sheet)?.click();
});

/** The first visit: try him on a story that's ready, or go straight to your own book. */
function welcome(s, tryIt) {
  const sheet = popUp(
    s,
    `<div class="sheet" aria-label="Meet Betaal"><h2>I'm Betaal. What are you reading?</h2><p>A novel, an article, how something works. Read a page, then tell me what you remember and I'll draw it. Forget a bit? I'll make it up.</p>
    <button class="go">Try a story</button><button class="ghost" id="fact">Try how a web page loads</button><button class="link close">Bring my own page</button>${canSignIn() ? '<button class="link" id="back">Been here before? Sign in</button>' : ""}</div>`,
  );
  const met = () => {
    me.met = true;
    keep();
  };
  $(".go", sheet).focus({ preventScroll: true });
  $(".go", sheet).onclick = (event) => {
    met();
    tryIt("story")(event);
  };
  if ($("#back", sheet))
    $("#back", sheet).onclick = () => {
      met();
      signIn(s, cover);
    };
  $("#fact", sheet).onclick = (event) => {
    met();
    tryIt("tech")(event);
  };
  $(".close", sheet).onclick = () => {
    met();
    shut(s);
    ($("#box", s) || $("#scan", s)).focus({ preventScroll: true });
  };
}

/** Asked whenever there's a new book for the shelf. */
function ask(s) {
  const sheet = popUp(
    s,
    `<form class="sheet" aria-label="What are you reading?"><h2>What are you reading?</h2><p>Tell me what happens as you go. I'll draw it, so you never lose your place.</p>
    <input type="text" maxlength="60" aria-label="The book's name" placeholder="A novel, a comic, anything" autocomplete="off">
    <button class="go">This one!</button><button class="link" type="button">Never mind</button></form>`,
  );
  sheet.onsubmit = (event) => {
    event.preventDefault();
    const title = $("input", sheet).value.trim();
    if (!title) return $("input", sheet).focus();
    open(title);
    cover();
    $("#box")?.focus();
  };
  $(".link", sheet).onclick = () => shut(s);
}

/** Every book, as the comic it is turning into. */
function shelf() {
  const s = show(
    "shelf",
    `${bar("My books")}<div class="in grow scroll">
    ${me.books.length ? `<div class="grid">${me.books
      .map((book, i) => {
        const last = book.pages.at(-1);
        return `<button class="card ${book.title === me.now ? "me" : ""}" data-i="${i}"><span class="art">${last ? picture(last.panels[0]) : `<span class="new">${esc(book.title.slice(0, 1))}</span>`}</span><b>${esc(book.title)}</b><small>${book.pages.length ? pagesOf(book) : "Just started"}</small></button>`;
      })
      .join("")}</div>` : ""}
    ${hanging("look", me.books.length ? "What are we reading next?" : "Nothing up there yet! Every book you tell me about turns into a comic.")}</div>${canSignIn() && (!me.account || me.account.asleep) ? `<button class="link" id="in">${me.books.length ? "Keep my shelf everywhere" : "Already have a shelf? Sign in"}</button>` : ""}${hello.errand ? '<button class="ghost wide" id="fetch">Fetch my next book</button>' : ""}<button class="go">New book</button>`,
  );
  $$(".card", s).forEach((card) => {
    card.onclick = () => story(me.books[card.dataset.i]);
  });
  $(".go", s).onclick = () => ask(s);
  if ($("#fetch", s)) $("#fetch", s).onclick = () => errand(s);
  if ($("#in", s)) $("#in", s).onclick = () => signIn(s, shelf);
}

const MOODS = ["Something funny", "A ghost story", "Something short", "Something true", "By an Indian writer"];
const AWAY = ["Off I go. Don't touch my tree.", "Asking a very old librarian...", "She says shhh.", "Sniffing the dusty shelves...", "Found one! No, too soggy.", "Nearly back. My arms are full."];

const NOPES = ["I've read it", "Too long", "Too serious", "Not my kind of book"];
/** The shelf as Betaal reads it: what each book was about, and how much of it he was told. Trying the samples isn't taste. */
function readSoFar() {
  const real = me.books.filter((book) => !book.pages.length || book.pages.some((page) => !page.sample));
  return (real.length ? real : me.books)
    .map((book) => ({ book, last: book.pages.at(-1)?.at || "" }))
    .sort((a, b) => (a.last < b.last ? -1 : a.last > b.last ? 1 : 0))
    .slice(-20)
    .map(({ book }) => {
      const about = book.pages.slice(-3).map((page) => (book.title === ARTICLES ? `${page.title}. ` : "") + (page.recap || page.said || ""));
      return { title: book.title, pages: book.pages.length, about: about.join(" ").slice(0, 300), now: book.title === me.now };
    });
}
/** Remembers a book he brought, and what the reader made of it. */
function made(found, said) {
  const rest = (me.mind.brought || []).filter((one) => one.title !== found.title);
  me.mind.brought = [...rest, { title: found.title.slice(0, 120), author: found.author.slice(0, 80), said }].slice(-20);
  keep();
}

/** Betaal goes and finds the reader's next book, somewhere on the internet. */
function errand(s, moods = [], wish = "", noted = "") {
  const ask = `${noted ? "Noted. " : me.books.length ? "I've been through your shelf. " : ""}What do you fancy? Pick a few, or let me choose.`;
  const sheet = popUp(
    s,
    `<div class="sheet errand" aria-label="Fetch my next book"><h2>Fetch my next book</h2><p>${ask}</p>
    ${me.mind.taste ? `<p class="guess">My guess: ${esc(me.mind.taste.replace(/^You/, "you"))}</p>` : ""}
    <div class="moods">${MOODS.map((one) => `<button class="link" aria-pressed="${moods.includes(one)}">${one}</button>`).join("")}</div>
    <input type="text" maxlength="120" aria-label="Anything else you want" placeholder="Anything else? Say it your way" value="${esc(wish)}">
    <button class="go">Off you go!</button><button class="link shut">Close</button></div>`,
  );
  const [box, go] = [$("input", sheet), $(".go", sheet)];
  $$(".moods button", sheet).forEach((one) => (one.onclick = () => one.setAttribute("aria-pressed", one.getAttribute("aria-pressed") !== "true")));
  box.onkeydown = (event) => {
    if (event.key === "Enter") go.click();
  };
  $(".shut", sheet).onclick = () => shut(s);
  go.onclick = () =>
    busy(go, async () => {
      const chosen = $$('.moods [aria-pressed="true"]', sheet).map((one) => one.textContent);
      const mood = box.value.trim();
      let i = 0;
      $("p", sheet).textContent = AWAY[0];
      sheet.classList.add("away");
      const clock = setInterval(() => ($("p", sheet).textContent = AWAY[Math.min(++i, AWAY.length - 1)]), 5000);
      try {
        const found = await api("errand", { read: readSoFar(), brought: me.mind.brought || [], moods: chosen, mood, mind: mind() });
        if (found.taste) me.mind.taste = found.taste.slice(0, 120);
        made(found, "not decided yet");
        if (sheet.isConnected) fetched(s, found, chosen, mood);
      } catch (error) {
        $("p", sheet).textContent = "That didn't work. What do you fancy?";
        throw error;
      } finally {
        clearInterval(clock);
        sheet.classList.remove("away");
      }
    }, "Looking...");
}

/** What he came back with. */
function fetched(s, found, moods, wish) {
  const sheet = popUp(
    s,
    `<div class="sheet errand" aria-label="Your next book"><h2>${esc(found.title)}</h2><p class="by">by ${esc(found.author)}</p>${found.because ? `<p class="because">Because you read <b>${esc(found.because)}</b></p>` : ""}<blockquote>${esc(found.why)}</blockquote>
    ${found.dare ? `<p><b>${esc(found.dare)}</b></p>` : ""}
    <button class="go">Put it on my shelf</button><div class="pair">${found.link ? `<a class="ghost" href="${esc(found.link)}" target="_blank" rel="noopener noreferrer">Read it free</a>` : ""}<button class="ghost" id="other">Not this one</button></div><button class="link shut">Close</button></div>`,
  );
  $(".go", sheet).onclick = () => {
    made(found, "put it on their shelf");
    open(found.title);
    cover();
  };
  $("#other", sheet).onclick = () => nope(s, found, moods, wish);
  $(".shut", sheet).onclick = () => shut(s);
  $(".go", sheet).focus();
}

/** Turning a book down teaches him something, if they say why. */
function nope(s, found, moods, wish) {
  const sheet = popUp(
    s,
    `<div class="sheet errand" aria-label="What was wrong with it?"><h2>What was wrong with it?</h2><p>Tell me, and I'll choose better.</p>
    <div class="moods">${NOPES.map((one) => `<button class="link">${one}</button>`).join("")}</div>
    <button class="ghost" id="just">Just find another</button><button class="link shut">Close</button></div>`,
  );
  const again = (said, noted) => {
    made(found, said);
    errand(s, moods, wish, noted);
  };
  $$(".moods button", sheet).forEach((one, i) => (one.onclick = () => again(i ? `turned it down: ${one.textContent.toLowerCase()}` : "had already read it", true)));
  $("#just", sheet).onclick = () => again("turned it down");
  $(".shut", sheet).onclick = () => shut(s);
  $(".moods button", sheet).focus();
}

/** Everything told so far, for picking a book back up. */
function story(book) {
  const s = show(
    "story",
    `${bar(book.title, "Previously, in")}
    <div class="grow scroll">${book.pages.map(({ panels, said, chart, recap, parts }, i) => `<figure><div class="sheet-of">${sheet(chart, panels)}</div><figcaption><b>Page ${i + 1}</b>${recap ? esc(recap) : `“${esc(said)}”`}${parts ? `<button class="link" data-i="${i}">Let Betaal mess with it</button>` : ""}</figcaption></figure>`).join("") || `${hanging("look", "You haven't told me any of this one yet.")}`}</div>
    <button class="go">Read on</button>`,
  );
  $$("figcaption .link", s).forEach((button) => {
    button.onclick = () => recall(button, book, book.pages[button.dataset.i]);
  });
  $(".go", s).onclick = (event) => {
    const last = book.pages.at(-1);
    if (following(last)) return onward(s, last, event.currentTarget);
    open(book.title);
    cover();
  };
}

/** "Still remember yesterday?" He has one panel of an old page wrong, and the reader puts it back. */
const recall = (button, book, page) =>
  busy(
    button,
    async () => {
      // The very detail they missed last time. Then what they skipped at first, the kinds of things they tend to skip, and each panel in turn.
      const [stuck] = slipping(page);
      const ranked = page.parts.map((part, i) => ({ i, rank: part.kept ? 1 + !misses().includes(part.kind) : 0 }));
      const tried = page.tried || [];
      const fresh = ranked.filter(({ i }) => !tried.includes(i));
      const { i } = stuck || (fresh.length ? fresh : ranked).sort((a, b) => a.rank - b.rank)[0];
      const days = Math.round((Date.parse(date()) - Date.parse(page.at)) / 864e5);
      const parts = page.parts.map(({ text, ask }) => ({ text, ask }));
      const when = ["just now", "yesterday"][days] || "the other day";
      const wrong = await api("recalls", { title: book.title, parts, part: i, when, before: stuck?.line || "", mind: mind() });
      game = { id: wrong.id, title: book.title, lines: [], panels: [] };
      let knew = true;
      let wrongs = 0;
      const truth = page.panels[i];
      const s = question({
        top: stuck ? "This one got you before..." : `From ${book.title}...`,
        scene: wrong.scene,
        says: wrong.line,
        mood: "sly",
        ask: wrong.ask,
        answer: async (body) => {
          const heard = await api(`passages/${wrong.id}/fix/${wrong.part}`, body);
          if (heard.said && !heard.right) wrongs += 1;
          return { ...heard, scene: truth };
        },
        giveUp: async () => {
          knew = false;
          return { ...(await api(`passages/${wrong.id}/reveal/${wrong.part}`)), scene: truth };
        },
        next: async () => {
          const got = knew && wrongs < 2;
          page.tried = fresh.length ? [...new Set([...tried, i])] : [i];
          if (got) delete page.missed?.[i];
          else page.missed = slip(page.missed, i, wrong.line);
          const [seen, missed] = me.mind.kinds[page.parts[i].kind] || [0, 0];
          me.mind.kinds[page.parts[i].kind] = [seen + 1, missed + !got];
          page.stage = slipping(page).length ? 0 : Math.min((page.stage || 0) + 1, WAITS.length - 1);
          page.due = later(WAITS[page.stage]);
          if (!road().away) me.road.last = date(); // Remembering counts as a visit, so he stays.
          keep();
          cover();
          toast(
            !got
              ? "I'll try that same one on you again tomorrow."
              : slipping(page).length
                ? "Got it! There's one more here that got you. Tomorrow, then."
                : stuck
                  ? "You got it this time! I'll leave that one alone."
                  : "You still had it! That page is safe.",
          );
        },
        yes: "Fine, fine. You remembered.",
      });
      s.classList.add("recall");
      if (hello.demo) return;
      spoken({ part: wrong.part })
        .then((clip) => s.isConnected && !s.dataset.heard && play(clip, true))
        .catch(() => {});
    },
    "Hmm...",
  );

/* ---------- the reader ---------- */
const HABITS = {
  who: "who did what",
  what: "what happened",
  why: "why things happen",
  how: "how things happen",
  where: "where things happen",
  when: "when things happen",
};
/** What he has picked up so far, in plain words, each with a way to forget it. */
function memories() {
  const { mind } = me;
  const reset = (kind) => () => delete mind.kinds[kind];
  return [
    ...misses().map((kind) => ({ text: `You often skip <b>${HABITS[kind]}</b>, so I ask about that first.`, forget: reset(kind) })),
    simple() && { text: "You ask about a lot of lines, so I <b>keep it simple</b>.", forget: () => (mind.asked = 0) },
    inTheirs() && { text: `You like it in <b>${hello.languages[me.language]}</b>, so I start there.`, forget: () => (mind.tongues = []) },
    ...me.books
      .flatMap((book) => book.pages.flatMap((page) => slipping(page).map(({ i, times }) => ({ book, page, i, times }))))
      .sort((a, b) => b.times - a.times)
      .slice(0, 3)
      .map(({ book, page, i }) => ({
        text: `This one got you, so I'll bring it back: <b>${esc(page.parts[i].ask)}</b> (${esc(book.title)})`,
        forget: () => delete page.missed[i],
      })),
    mind.knows.length && { text: `Words I've explained, so I won't again: <b>${mind.knows.map(esc).join(", ")}</b>`, forget: () => (mind.knows = []) },
    mind.taste && { text: `When I pick your next book: <b>${esc(mind.taste)}</b>`, forget: () => (mind.taste = "") },
    ...mind.brought
      .filter(({ said }) => said.startsWith("turned it down"))
      .slice(-4)
      .map((one) => ({ text: `You turned down <b>${esc(one.title)}</b>${one.said.includes(":") ? `, ${esc(one.said.split(": ")[1])}` : ""}`, forget: () => (mind.brought = mind.brought.filter((other) => other !== one)) })),
    ...mind.views.map((view) => ({ text: `You told me: ${esc(view)}`, forget: () => (mind.views = mind.views.filter((one) => one !== view)) })),
  ].filter(Boolean);
}
function profile() {
  const known = memories();
  const pages = me.books.reduce((sum, book) => sum + book.pages.length, 0);
  const s = show(
    "me",
    `${bar(me.name || "You")}<div class="in grow scroll"><div class="in">
    <p class="count"><b>${pages}</b> ${pages === 1 ? "page" : "pages"} told <b>${me.books.length}</b> ${me.books.length === 1 ? "book" : "books"}</p>
    <h2>What Betaal remembers about you</h2>
    ${known.length ? `<ul>${known.map(({ text }, i) => `<li><span>${text}</span><button class="link" data-i="${i}">Forget</button></li>`).join("")}</ul>` : "<p>Nothing yet. Tell me a few pages, and I'll notice what you skip, what you ask about and what you believe.</p>"}
    <p class="fine">${me.account ? "This is saved to your account, so it's on every device you sign in on." : `This stays on this ${DESK.matches ? "computer" : "phone"}. It goes along with a page while you read it, or when I look for a book, and isn't kept anywhere else.`}</p></div>
    <div class="in"><h2>Who's reading?</h2><div class="who"><button class="btn on" id="name">${esc(me.name || "Add your name")}</button>${others()
      .map((one, i) => `<button class="btn" data-reader="${i}">${esc(one.name || "Someone")}</button>`)
      .join("")}${others().length < MOST_READERS - 1 ? '<button class="btn" id="add">+ Add a reader</button>' : ""}</div>
    ${me.account && !me.account.asleep ? '<h2>Your shelf is saved</h2><button class="ghost wide" id="out">Sign out</button>' : canSignIn() ? `<h2>${me.account ? "You've been signed out" : "Read on more than one device?"}</h2><button class="ghost wide" id="in">${me.account ? "Sign in again" : "Keep my shelf everywhere"}</button>` : ""}
    <button class="link" id="forget">Forget me and my books</button></div></div>`,
  );
  $$("li .link", s).forEach((button) => {
    button.onclick = () => {
      known[button.dataset.i].forget();
      keep();
      profile();
    };
  });
  if ($("#in", s)) $("#in", s).onclick = () => signIn(s, profile);
  if ($("#out", s)) $("#out", s).onclick = () => busy($("#out", s), signOut, "Saving first...");
  $("#name", s).onclick = () => callMe(s, profile);
  $$("[data-reader]", s).forEach((button) => {
    button.onclick = () => become(others()[button.dataset.reader]);
  });
  if ($("#add", s))
    $("#add", s).onclick = () =>
      callMe(s, null, (name) => become({ id: crypto.randomUUID?.() || String(Math.random()).slice(2), name, language: me.language, met: true }));
  $("#forget", s).onclick = () => {
    const next = others()[0];
    const sheet = popUp(
      s,
      `<div class="sheet" aria-label="Forget everything?"><h2>Forget ${esc(me.name || "you")}?</h2><p>This deletes ${pages} ${pages === 1 ? "page" : "pages"} of comics and everything I remember${me.account ? ", on every device" : ""}. It can't be undone.</p><button class="go">Delete it all</button><button class="link">Keep it</button></div>`,
    );
    $(".go", sheet).onclick = () =>
      busy($(".go", sheet), async () => {
        if (me.account) {
          if (me.account.asleep) throw new Error("Sign in again first, so I can delete your account's copy too.");
          clearTimeout(posting);
          await api("account", null, { method: "DELETE" });
        }
        become(next || {}, false);
      });
    $(".link", sheet).onclick = () => shut(s);
    $(".link", sheet).focus();
  };
}
/** Asks for a name: this reader's own, or a new reader's. */
function callMe(s, next, save = null) {
  const sheet = popUp(
    s,
    `<form class="sheet" aria-label="What should I call you?"><h2>${save ? "Who's this?" : "What should I call you?"}</h2><p>${save ? "They get their own books, and I'll get to know them from scratch." : "I'll remember what you skip and what you ask about, and get better at catching you."}</p>
    <input type="text" maxlength="20" aria-label="Name" placeholder="A name" autocomplete="off" value="${save ? "" : esc(me.name)}">
    <button class="go">That's ${save ? "them" : "me"}</button><button class="link" type="button">${save ? "Never mind" : "Skip"}</button></form>`,
  );
  const box = $("input", sheet);
  box.focus();
  sheet.onsubmit = (event) => {
    event.preventDefault();
    const name = box.value.trim();
    if (!name) return nothing(box, "Type a name first.");
    if (save) return save(name);
    me.name = name;
    keep();
    shut(s);
    next();
  };
  $(".link", sheet).onclick = () => {
    shut(s);
    if (!save) next();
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

/** Pressing the button with nothing typed. */
function nothing(box, words = "Paste a link or a passage first.") {
  toast(words);
  box.focus();
}

function openText(button, box, begin) {
  const text = box.value.trim();
  if (!text) return nothing(box);
  const link = !/\s/.test(text) && /\./.test(text);
  begin(button, form(link ? { url: text } : { text }), READING);
}

/* ---------- a desktop's own ways in ---------- */
const typing = (event) => event.target.closest?.("input, textarea");
addEventListener("paste", (event) => {
  const s = $("#cover");
  if (!s || typing(event)) return;
  event.preventDefault();
  s.receive(event.clipboardData.files, event.clipboardData.getData("text"));
});
addEventListener("dragover", (event) => {
  event.preventDefault(); // Without this the browser would leave Betaal and open the file.
  if ($("#cover")) app.classList.add("over");
});
addEventListener("dragleave", (event) => event.relatedTarget || app.classList.remove("over"));
addEventListener("drop", (event) => {
  app.classList.remove("over");
  if (typing(event) && !event.dataTransfer.files.length) return;
  event.preventDefault();
  const link = event.dataTransfer.getData("text/uri-list") || event.dataTransfer.getData("text");
  $("#cover")?.receive(event.dataTransfer.files, link);
});

function paste(s, begin, text = "") {
  const sheet = popUp(
    s,
    `<div class="sheet" aria-label="Paste a link or a passage"><h2>What are you reading?</h2>
    <textarea rows="4" aria-label="A link, or the passage itself" placeholder="Paste a link, or the passage itself"></textarea>
    <button class="go">Read it with me</button><button class="link" id="close">Never mind</button></div>`,
  );
  const box = $("textarea", sheet);
  box.value = text;
  if (text) $(".go", sheet).focus();
  else box.focus();
  $("#close", sheet).onclick = () => shut(s);
  $(".go", sheet).onclick = (event) => openText(event.currentTarget, box, begin);
}

function read() {
  let line = 0;
  let shown = null; // Which explanation is in the bubble, so "Hear it" can read that instead.
  const s = show(
    "read",
    `<div class="paper grow">${bar(game.title)}<div class="text grow scroll">${game.lines.map((text, i) => `<span role="button" tabindex="0" data-i="${i}">${esc(text)}</span> `).join("")}
      ${game.trimmed ? "<small>That's enough for one go. Come back for the next bit.</small>" : ""}</div><button class="more" tabindex="-1" aria-hidden="true">More below &#9662;</button></div>
    <div class="help">${hanging("look", "Tap any line you don't get. I'll explain it.")}
      <div class="tools"><button class="btn" id="hear">Hear it</button><button class="btn" id="why">But why?</button>
        <div class="lang"><button class="btn" id="mine"></button><label title="Change language">▼<select aria-label="Your language">${Object.entries(hello.languages).map(([code, name]) => `<option value="${code}" ${code === me.language ? "selected" : ""}>${esc(name)}</option>`).join("")}</select></label></div></div>
      <button class="go">${game.chart ? "Tell Betaal how it works" : game.ideas ? "Tell Betaal the idea" : "Tell Betaal what happened"}</button></div>`,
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
      if (told.word) me.mind.knows = note(me.mind.knows, told.word, 20);
      me.mind.tongues = [...me.mind.tongues, language].slice(-3);
      keep();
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
      me.mind.asked += 1;
      explain("simple", inTheirs() ? me.language : "en-IN");
    };
    span.onkeydown = (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        span.click();
      }
    };
  });
  mark(0);
  const name = () => ($("#mine", s).textContent = `${hello.languages[me.language] || "Tamil"}`);
  name();
  $("#why", s).onclick = () => explain("why");
  const text = $(".text", s);
  const more = () => $(".paper", s).classList.toggle("on", text.scrollHeight - text.clientHeight - text.scrollTop > 14);
  text.onscroll = more;
  new ResizeObserver(more).observe(text);
  document.fonts?.ready.then(more);
  $(".more", s).onclick = () => text.scrollBy({ top: text.clientHeight * 0.8, behavior: "smooth" });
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
    await busy(button, async () => play(await spoken(ask), haunted(ask)), "Wait...");
  };
  $(".go", s).onclick = tell;
  return s;
}

/** The page again, for anyone who needs another look. Nothing said so far is lost. */
function peek(s) {
  const sheet = popUp(
    s,
    `<div class="sheet peek" aria-label="The page"><h2>${esc(game.title)}</h2><div class="scroll" tabindex="0">${game.lines.map(esc).join(" ")}</div><button class="go close">Got it</button></div>`,
  );
  $(".close", sheet).onclick = () => shut(s);
  $(".close", sheet).focus({ preventScroll: true });
}

const over = () => (game.chart ? "That's it" : game.ideas ? "That's the idea" : "That's the story");
/** The end of what the reader just said, short enough for the box beside Betaal. */
function lastWords(text, most = 62) {
  if (text.length <= most) return text;
  return `...${text.slice(-most).replace(/^\S*\s+/, "")}`;
}

function tell() {
  const s = show(
    "tell",
    `<div class="stage grow"></div><div class="talk">${TREE}
    <div class="pal"></div><div class="side"><div class="say"><div class="cap bubble" aria-live="polite">${game.chart ? "So? How does it work?" : game.ideas ? "So? What's the big idea?" : "So? What happened?"}</div></div><button class="btn"><i></i>Start talking</button><div class="swap"><button class="link" id="swap">Type instead</button><button class="link" id="peek" aria-label="Peek at the page again">Peek</button></div></div></div>`,
  );
  const cap = $(".cap", s);
  const button = $(".btn", s);
  const face = (mood) => ($(".pal", s).innerHTML = betaal(mood));
  let pen = null;
  const draw = (fresh = []) => {
    $(".stage", s).innerHTML = sheet(game.chart, game.panels, fresh, 'preserveAspectRatio="xMidYMid meet"');
    pen = null;
  };
  // The voice is the pen: it scribbles in the first blank panel, taller when louder.
  scribble = (value) => {
    if (!s.isConnected) return (scribble = null);
    if (value < 0.08) return;
    if (!pen) {
      const spot = game.chart ? gapIn(game.chart, game.panels) : blank(game.panels);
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
          cap.textContent = lastWords(heard.said);
          snug(cap);
        }
        for (const { part, scene } of heard.panels) game.panels[part] = scene;
        if (heard.panels.length) {
          draw(heard.panels.map((panel) => panel.part));
          face("shout");
          setTimeout(() => s.isConnected && face("look"), 1600);
          if (game.panels.every(Boolean)) {
            stopListening();
            button.textContent = `${over()}!`;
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
        // He thinks of his objection while the reader is busy with the skipped bits.
        if (game.argues) game.quarrel = api(`passages/${game.id}/argue`).catch(() => null);
        if (gaps.length) gap(gaps);
        else await wrapUp();
      },
      waiting || listener ? "One second..." : "Drawing...",
    );
  const say = $(".say", s);
  const swap = $("#swap", s);
  let box = null; // The typing box, when the reader would rather type.
  const start = async () => {
    await busy(button, async () => {
      await listen((clip) => send(clip));
      cap.textContent = hello.demo ? "Demo: I can't hear without a Sarvam key, so sample lines play as you talk." : "I'm listening...";
    });
    if (listener) button.innerHTML = `<i></i>${over()}`;
  };
  const talk = () => {
    box?.remove();
    box = null;
    say.style.display = "";
    swap.textContent = "Type instead";
    button.innerHTML = "<i></i>Start talking";
    button.onclick = () => (listener || button.textContent.startsWith(over()) || game.panels.every(Boolean) ? end() : start());
  };
  const type = () => {
    stopListening();
    say.style.display = "none";
    swap.textContent = "Talk instead";
    say.insertAdjacentHTML("afterend", `<textarea rows="3" aria-label="${game.chart ? "Tell Betaal how it works" : game.ideas ? "Tell Betaal the idea" : "Tell the story"}" placeholder="${game.panels.some(Boolean) ? "What else?" : game.chart ? "So first..." : game.ideas ? "So the writer thinks..." : "So there was this man..."}"></textarea>`);
    box = $("textarea", s);
    const label = () => (button.textContent = box?.value.trim() || !game.panels.some(Boolean) ? "Say it" : over());
    label();
    box.oninput = label;
    box.focus();
    button.onclick = async () => {
      const text = box.value.trim();
      if (!text) return game.panels.some(Boolean) ? end() : nothing(box, "Type what happened first.");
      box.value = "";
      send(null, text);
      await busy(button, () => line, "...");
      if (!s.isConnected || !box) return;
      box.placeholder = game.ideas ? "What else?" : "What else happened?";
      label();
    };
  };
  talk();
  swap.onclick = () => {
    if (!box) return type();
    talk();
    if (!game.panels.every(Boolean)) start();
  };
  $("#peek", s).onclick = () => peek(s);
}

/** A spoken line. Kept for this visit, so hearing it again is instant and costs nothing. */
const clips = new Map();
/** The page is read in the reader's voice. Everything else is Betaal talking. */
const haunted = (ask) => "part" in ask || "argue" in ask || (ask.how || "read") !== "read";
async function spoken(ask) {
  const key = `${game.id} ${JSON.stringify(ask)}`;
  if (!clips.has(key)) clips.set(key, await api(`passages/${game.id}/say`, ask, { raw: true }));
  return clips.get(key).slice(0); // Playing a clip uses up its bytes.
}

/** Betaal's version of a bit the reader skipped. They can put it right by voice or typing, or just be told. */
function question({ top, scene, says, mood, ask, answer, giveUp, next, go = "No, Betaal!", quit = "Just tell me", again = "Try again", yes = "Fine, fine. That's what happened." }) {
  const s = show(
    "gap",
    `${HOME}<div class="hang">${TREE}<p class="box">${esc(top)}</p><div class="pal">${betaal(mood)}</div><div class="say"><div class="bubble" aria-live="polite">${esc(says)}</div></div></div>
    <div class="panel slam">${single(scene)}</div>
    <div class="low"><button class="go red">${go}</button><div class="crown">${king()}</div></div>
    <div class="alt"><button class="link" id="type">Type it</button><button class="link" id="peek" aria-label="Peek at the page again">Peek</button><button class="link" id="show">${quit}</button></div>`,
  );
  const button = $(".go", s);
  const bubble = $(".bubble", s);
  const settle = (picture, words, face) => {
    s.dataset.heard = "1";
    $(".panel", s).outerHTML = `<div class="panel slam">${single(picture)}</div>`;
    $(".pal", s).innerHTML = betaal(face);
    $(".crown", s).innerHTML = king();
    $(".hang .box", s)?.remove();
    bubble.textContent = words;
    snug(bubble);
    $(".alt", s).style.visibility = "hidden";
    shut(s);
    button.classList.remove("red");
    button.textContent = "Keep going";
    button.focus({ preventScroll: true });
    button.onclick = () => busy(button, next, "Drawing...");
  };
  const check = async (body) => {
    button.textContent = "Hmm...";
    const heard = await answer(body);
    if (!s.isConnected) return;
    if (heard.right) return settle(heard.scene, heard.line || yes, heard.mood || "glee");
    if (heard.line) {
      // He has said something new, so the typing box makes way for it.
      shut(s);
    }
    bubble.textContent = heard.said ? heard.line || `Really? ${ask}` : "I didn't catch that. Again?";
    snug(bubble);
    button.textContent = again;
  };
  const speak = async () => {
    // Not busy(): while it listens, the same button is the stop button.
    if (button.dataset.on) return;
    button.dataset.on = s.dataset.heard = "1"; // He doesn't talk over the reader.
    $(".crown", s).innerHTML = king("shout");
    try {
      const clip = await oneAnswer(button);
      if (s.isConnected) await check(said(clip ? await clip : null, ""));
    } catch (error) {
      toast(error.message);
      button.textContent = again;
    }
    delete button.dataset.on;
  };
  button.onclick = speak;
  $("#peek", s).onclick = () => peek(s);
  $("#type", s).onclick = () => {
    if (go === "No, Betaal!") bubble.textContent = ask;
    const sheet = popUp(
      s,
      `<div class="sheet"><h2>${esc(ask)}</h2><input type="text" aria-label="Your answer" maxlength="300" autocomplete="off"><button class="go">Tell him</button><button class="link">Never mind</button></div>`,
    );
    sheet.setAttribute("aria-label", ask);
    const box = $("input", sheet);
    const tell = $(".go", sheet);
    box.focus();
    tell.onclick = () => (box.value.trim() ? busy(tell, () => check(said(null, box.value)), "Hmm...") : nothing(box, "Type your answer first."));
    // Braces matter here: a key handler that returns false cancels the key, and nothing can be typed.
    box.onkeydown = (event) => {
      if (event.key === "Enter" && !event.isComposing) tell.click();
    };
    $(".link", sheet).onclick = () => shut(s);
  };
  snug(bubble);
  $("#show", s).onclick = (event) =>
    busy(event.currentTarget, async () => {
      stopListening();
      const truth = await giveUp();
      settle(truth.scene, truth.text || truth.line, truth.mood || "look");
    });
  return s;
}

function gap(gaps) {
  const [first, ...rest] = gaps;
  const s = question({
    top: "You skipped a bit, so...",
    scene: first.scene,
    says: first.line,
    mood: "sly",
    ask: first.ask,
    answer: async (body) => {
      const heard = await api(`passages/${game.id}/fix/${first.part}`, body);
      if (heard.right) game.panels[first.part] = heard.scene;
      return heard;
    },
    giveUp: async () => {
      const truth = await api(`passages/${game.id}/reveal/${first.part}`);
      game.missed = slip(game.missed, first.part, first.line); // He'll bring this one back tomorrow.
      return truth;
    },
    next: () => (rest.length ? gap(rest) : wrapUp()),
    yes: game.ideas ? "Fine, fine. That's what it says." : undefined,
  });
  if (hello.demo) return;
  spoken({ part: first.part })
    .then((clip) => s.isConnected && !s.dataset.heard && play(clip, true))
    .catch(() => {});
}

/** After the telling: an argument if the piece was about ideas, then the finished page. */
async function wrapUp() {
  const quarrel = await game.quarrel;
  if (quarrel) argue(quarrel);
  else await done();
}

/** Betaal won't believe the writer. The reader talks him round, or lets him win. */
function argue(quarrel) {
  const voice = (turn) => {
    if (hello.demo) return;
    spoken({ argue: turn })
      .then((clip) => s.isConnected && !listener && play(clip, true))
      .catch(() => {});
  };
  const face = { won: "glee", draw: "sly", lost: "shout" };
  const heard = (now) => {
    if (now.said !== "") voice(now.turn);
    return { ...now, right: Boolean(now.ended), mood: face[now.ended] };
  };
  const s = question({
    top: quarrel.riddle ? "One riddle, O king..." : "Betaal doubts it!",
    scene: quarrel.scene,
    says: quarrel.line,
    mood: "sly",
    ask: quarrel.riddle ? "What do you think, and why?" : "So what's the answer?",
    go: quarrel.riddle ? "Answer him" : "Argue back",
    again: quarrel.riddle ? "Answer him" : "Argue back",
    quit: quarrel.riddle ? "Keep quiet" : "You win",
    answer: async (body) => heard(await api(`passages/${game.id}/answer`, body)),
    giveUp: async () => heard(await api(`passages/${game.id}/concede`)),
    next: done,
  });
  s.classList.add("argue");
  snug($(".bubble", s));
  voice(quarrel.turn);
}

async function done() {
  result = await api(`passages/${game.id}/done`);
  const now = me.now;
  const book = open(game.book);
  if (game.aside) me.now = now;
  const page = {
    title: result.title,
    panels: result.panels,
    said: result.said.slice(0, 500),
    recap: result.recap,
    ...(result.chart && { chart: result.chart }),
    ...(game.sample && { sample: game.sample }),
    ...(game.argues && { parts: result.parts, at: date(), due: later(WAITS[0]), ...(game.missed && { missed: game.missed }) }), // He never jokes about a sad or serious page.
  };
  book.pages = [...book.pages, page]; // Every page stays, however long the book.
  learn(result);
  Object.assign(result, { unnamed: game.unnamed, argues: game.argues, id: game.id, sample: game.sample, book: book.title, page: book.pages.length });
  me.weeks = { [week()]: (me.weeks[week()] || 0) + 1 };
  result.walked = walk();
  keep();
  finished();
}

/** What the road is, in the words of the old story. */
function tale(s) {
  const sheet = popUp(
    s,
    `<div class="sheet old" aria-label="The old tale"><h2>The old tale</h2><p>King Vikram had to carry a ghost from his tree to a yogi's fire, without a word. On the way, Betaal told him stories. The king could never keep quiet, and each time he spoke, Betaal flew home.</p>
    <p><b>Now you're the king.</b> Every page you tell him is one step. Leave him for ${PATIENCE} days and he flies back to his tree. One page fetches him again, and your comics are always safe.</p><button class="go">Walk on</button><button class="link">Close</button></div>`,
  );
  $(".go", sheet).onclick = $(".link", sheet).onclick = () => shut(s);
  $(".go", sheet).focus();
}
function finished() {
  const s = show(
    "page",
    `<div class="pal">${betaal("glee")}</div>${bar(result.ended !== "won" ? "You made this!" : result.riddle ? "The king has spoken!" : "You beat Betaal!")}
    <div class="sheet-wrap"><div class="comic slam">${sheet(result.chart, result.panels)}</div></div>
    <p class="note"><b>${esc(result.book)}, page ${result.page}</b>${result.walked}</p>
    <div class="row"><button class="ghost" id="share">${result.chart ? "Share my diagram" : "Share a panel"}</button><button class="ghost" id="send">Send to my club</button></div>
    ${hello.demo ? "" : '<button class="ghost wide" id="lend">Read it in my voice</button>'}${hello.live && result.argues ? '<button class="ghost wide" id="call">Argue with him live</button>' : ""}<button class="go">Keep reading</button>`,
  );
  // On a desktop his moon ends where the title starts, however long the title is.
  new ResizeObserver(() => s.style.setProperty("--note-top", `${$(".note", s).offsetTop}px`)).observe(s);
  if ($("#call", s)) $("#call", s).onclick = () => call(s);
  if ($("#lend", s)) $("#lend", s).onclick = () => lend(s);
  s.classList.toggle("captioned", Boolean(result.chart) || result.panels.some((panel) => panel.cap)); // Keeps him off the words.
  // Drawn ahead of time, because phones only allow sharing right after a tap.
  const ready = new Promise((ok) => setTimeout(ok, 700)).then(poster);
  ready.catch(() => {});
  $("#share", s).onclick = (event) => busy(event.currentTarget, async () => share(await ready), "Inking...");
  $("#send", s).onclick = (event) => sendToClub(event.currentTarget, result.id);
  $(".go", s).onclick = (event) => {
    const button = event.currentTarget;
    const next = () => (result.unnamed ? christen(s) : onward(s, result, button));
    if (me.name || me.shy) return next();
    me.shy = true; // Asked once. After that it's up to them.
    keep();
    callMe(s, next);
  };
}

/** Sarvam's own microphone and speaker, with his ghost voice put on just before the speaker. */
function ghostLine(kit) {
  const line = new kit.BrowserAudioInterface(16000);
  const [speak, cutOff] = [line.output.bind(line), line.interrupt.bind(line)];
  const haunts = new Map();
  line.interrupt = () => (haunts.clear(), cutOff()); // Cut off mid-word, he starts his next line fresh.
  line.output = (bytes, rate = 16000) => {
    if (!haunts.has(rate)) haunts.set(rate, haunting(rate));
    const spooky = haunts.get(rate)(line.decodeInt16PCM(bytes));
    return speak(new Uint8Array(Int16Array.from(spooky, (x) => Math.round(x * 32767)).buffer), rate);
  };
  return line;
}

/** A live chat about the page, like a phone call: either of them can cut in. Sarvam Voice Agents runs it. */
function call(s) {
  const sheet = popUp(
    s,
    `<div class="sheet call" aria-label="Argue with him live"><h2>Argue with him live</h2><p aria-live="polite">Talk to me like it's a phone call, and cut in whenever you like. You get 3 minutes. You'll need them.</p>
    <button class="go">Call Betaal</button><p class="fine">Live calls go through Sarvam, which keeps a recording. Only call if that's fine with you.</p><button class="link">Close</button></div>`,
  );
  const [go, words] = [$(".go", sheet), $("p", sheet)];
  let agent = null;
  let clock = 0;
  const hangUp = (last) => {
    clearInterval(clock);
    const gone = agent;
    agent = null;
    gone?.stop().catch(() => {});
    if (!sheet.isConnected) return;
    sheet.classList.remove("on");
    go.classList.remove("red");
    go.textContent = "Call again";
    if (last) words.textContent = last;
  };
  $(".link", sheet).onclick = () => (hangUp(), shut(s));
  go.onclick = () => {
    if (agent) return hangUp("Hanging up on a ghost? Rude.");
    hush();
    busy(go, async () => {
      const [line, kit] = await Promise.all([api(`passages/${result.id}/live`, null), import("/static/voice-agents.js"), unlock()]);
      const mine = new kit.ConversationAgent({
        apiKey: "kept-on-the-server",
        baseUrl: `${location.origin}/api/live/${result.id}/`,
        config: {
          org_id: line.org,
          workspace_id: line.workspace,
          app_id: line.agent,
          interaction_type: kit.InteractionType.CALL,
          user_identifier_type: "custom",
          user_identifier: `reader-${Math.random().toString(36).slice(2)}`, // A new one each time, so calls can't be tied together.
          input_sample_rate: 16000,
          output_sample_rate: 16000,
          agent_variables: line.know,
        },
        audioInterface: ghostLine(kit),
        transcriptCallback: async ({ role, content }) => {
          if (agent === mine) words.innerHTML = `<b>${/user/i.test(role) ? "You" : "Betaal"}:</b> ${esc(content)}`;
        },
        endCallback: async () => agent === mine && hangUp("He's gone. For now."),
      });
      try {
        await mine.start();
        if (!(await mine.waitForConnect(12))) throw new Error();
      } catch (error) {
        console.warn(error);
        mine.stop().catch(() => {});
        throw new Error("I couldn't pick up. Check the microphone is allowed, then call again.");
      }
      if (!sheet.isConnected) return mine.stop();
      agent = mine;
      let left = line.minutes * 60;
      clock = setInterval(() => {
        if (!sheet.isConnected || --left <= 0) return hangUp("Time's up. I'm calling that a win.");
        go.textContent = `Hang up (${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")})`;
      }, 1000);
    }, "Ringing...").then(() => {
      if (!agent) return;
      if (!$("b", words)) words.textContent = "He's on the line. Go on, tell him he's wrong.";
      sheet.classList.add("on");
      go.classList.add("red");
      go.textContent = "Hang up";
    });
  };
  go.focus();
}

let sample = null; // The reader's own voice. It stays in this page's memory and goes when they close it.

/** The finished comic, read out in the reader's own voice, in any language Betaal knows. */
function lend(s) {
  const names = Object.entries({ "en-IN": "English", ...hello.languages });
  const sheet = popUp(
    s,
    `<div class="sheet lend" aria-label="Read it in my voice"><h2>${sample ? "In your voice" : "Lend me your voice"}</h2><p class="ask">Read this out loud, like you're telling a story:</p>
    <blockquote>This is my own voice, and Betaal may borrow it to read my comic. The moon was up, the road was long, and a ghost kept whispering in my ear. "You're wrong," I told him, and walked on.</blockquote>
    <label class="into">Read my comic in <select aria-label="Language to read it in">${names.map(([code, name]) => `<option value="${code}">${esc(name)}</option>`).join("")}</select></label>
    <button class="go"></button><p class="fine">Only your own voice, please. The recording goes to Sarvam to make this reading. Betaal never saves it.</p>
    <button class="ghost" id="redo">Record again</button><button class="link">Close</button></div>`,
  );
  const [go, language, redo] = [$(".go", sheet), $("select", sheet), $("#redo", sheet)];
  const close = $(".link", sheet);
  const readings = new Map();
  let take = null;
  const dress = () => {
    sheet.classList.toggle("ready", Boolean(sample));
    $("h2", sheet).textContent = sample ? "In your voice" : "Lend me your voice";
    go.textContent = sample ? "Read my comic" : "Start recording";
    go.classList.remove("red");
  };
  const reading = async () => {
    if (!readings.has(language.value)) {
      const body = form({ language: language.value });
      body.append("clip", sample, "me.wav");
      readings.set(language.value, await api(`passages/${result.id}/my-voice`, body, { raw: true }));
    }
    return readings.get(language.value).slice(0); // Playing a clip uses up its bytes.
  };
  go.onclick = async () => {
    if (take) return take.stop();
    await unlock();
    hush();
    if (!sample) {
      try {
        take = await record(14.5, (left) => (go.textContent = `● ${left}s. Tap to stop`));
      } catch (error) {
        console.warn(error);
        return toast("I can't hear you. Allow the microphone, then try again.");
      }
      go.classList.add("red");
      const wav = await take.wav.catch(() => null);
      take = null;
      if (!sheet.isConnected) return;
      dress();
      if (!wav || wav.size < 5 * 32000) return toast("I need a bit more than that. Read it all out loud.");
      sample = wav;
      dress();
    }
    await busy(
      go,
      async () => {
        const bytes = await reading().catch((error) => {
          if (error.stage === "borrow") sample = null; // Too noisy or too quiet, so the next tap records again.
          throw error;
        });
        if (!sheet.isConnected) return;
        go.textContent = "Reading...";
        await play(bytes);
      },
      "Learning your voice...",
    );
    if (sheet.isConnected) dress();
  };
  language.onchange = hush;
  redo.onclick = () => {
    hush();
    sample = null;
    readings.clear();
    dress();
  };
  close.onclick = () => {
    take?.stop();
    hush();
    shut(s);
  };
  dress();
  go.focus();
}

/** The first page of a new book is told, so now it needs its name. */
function christen(s) {
  const sheet = popUp(
    s,
    `<form class="sheet" aria-label="Which book is this from?"><h2>Which book is this from?</h2><p>I'll keep its pages together, so you can pick up where you left off.</p>
    <input type="text" maxlength="60" aria-label="The book's name" placeholder="The name on the cover" autocomplete="off">
    <button class="go">Save it</button><button class="link" type="button">Skip</button></form>`,
  );
  const box = $("input", sheet);
  box.focus();
  sheet.onsubmit = (event) => {
    event.preventDefault();
    if (!box.value.trim()) return nothing(box, "Type the book's name, or skip.");
    rename(result.book, box.value);
    result.unnamed = false;
    cover();
  };
  $(".link", sheet).onclick = () => {
    result.unnamed = false;
    cover();
  };
}

/** One panel to share, with its lettering built in. */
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
  // A diagram is the reader's own notes on how something works, so all of it can go.
  if (result.chart) return ink(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 390 650" width="1170" height="1950"><style>@font-face{font-family:Bangers;src:url(${font})}</style><defs>${DEFS}</defs><rect width="390" height="650" fill="#f1e2bb"/>${diagram(result.chart, result.panels, [], 'width="390" height="602"')}<text x="16" y="634" font-family="Bangers" font-size="20" letter-spacing=".5" fill="#231a1c">I explained this out loud to a ghost.</text>${sfx("BETAAL", 336, 638, 30, "#cf4527", -3)}</svg>`, 1170, 1950);
  // Only the opening panel goes out. The full page stays with the reader, so nobody's book gets republished as a comic.
  const panel = single(result.panels[0]).replace(/^<svg[^>]*>|<\/svg>$/g, "");
  const title = result.book.length > 30 ? `${result.book.slice(0, 29).trim()}...` : result.book;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 390 470" width="1170" height="1410"><style>@font-face{font-family:Bangers;src:url(${font})}</style><defs>${DEFS}</defs><rect width="390" height="470" fill="#f1e2bb"/><rect x="12" y="12" width="366" height="54" fill="#eab13a" stroke="#231a1c" stroke-width="4"/><text x="195" y="48" font-family="Bangers" font-size="${Math.min(29, 640 / title.length)}" text-anchor="middle" letter-spacing=".5" fill="#231a1c">${esc(title)}</text><svg x="12" y="76" width="366" height="305" viewBox="0 0 240 200">${panel}</svg><g font-family="Bangers" fill="#231a1c" letter-spacing=".5"><text x="18" y="418" font-size="21">I'm reading this.</text><text x="18" y="444" font-size="21" fill="#a5301a">You should too!</text></g>${sfx("BETAAL", 306, 440, 42, "#cf4527", -3)}</svg>`;
  return ink(svg, 1170, 1410);
}

/** A drawing as a picture file. */
async function ink(svg, width, height) {
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await image.decode();
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = [width, height];
  canvas.getContext("2d").drawImage(image, 0, 0);
  return new Promise((ok) => canvas.toBlob(ok, "image/png"));
}

async function share(blob) {
  const file = new File([blob], "my-betaal-panel.png", { type: "image/png" });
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
    `${bar("Your day")}
    <div class="minute grow"><div class="moon"></div><div class="pal">${betaal("look")}</div><div class="say"><div class="bubble" aria-live="polite">What did you read today? You've got one minute.</div></div></div>
    <div class="side"><button class="btn"><i></i>Start my minute</button><button class="link">Type instead</button></div>`,
  );
  const button = $(".btn", s);
  const clips = [];
  let clock;
  const make = (data) =>
    busy(
      button,
      async () => {
        recap = await api("today", data);
        if (!road().away) me.road.last = date(); // A minute with him counts as company.
        keep();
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
      button.innerHTML = "<i></i>Start my minute";
      return toast("I didn't hear anything. Try again?");
    }
    button.innerHTML = "<i></i>Start my minute";
    await make(data);
  };
  button.onclick = async () => {
    if (listener) return end();
    await busy(button, () => listen((clip) => clips.push(clip)));
    if (!listener) return;
    let left = 60;
    button.innerHTML = `<i></i>Done (${left})`;
    clock = setInterval(() => {
      if (!s.isConnected) return clearInterval(clock);
      left -= 1;
      button.innerHTML = `<i></i>Done (${left})`;
      s.style.setProperty("--spent", 1 - left / 60); // The moon is the clock.
      if (left <= 0) end();
    }, 1000);
  };
  $(".link", s).onclick = (event) => {
    event.currentTarget.remove();
    clearInterval(clock);
    stopListening();
    $(".minute", s).insertAdjacentHTML("beforeend", '<textarea rows="5" aria-label="What you read today" placeholder="Today I read..."></textarea>');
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
    `${bar("Today's strip")}
    <div class="strip grow scroll">${recap.strip.map(({ caption, scene }) => `<div class="cell slam">${picture(scene, true)}<p>${esc(caption)}</p></div>`).join("")}</div>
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
    `${bar(invited ? "Join the club" : "Book club")}<div class="in grow scroll">${hanging("look", "Bring your friends! Every page you all tell goes into one comic.")}
    <p>No spoilers: a friend's page stays shut until you've read it too.</p>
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
    `<div class="card ${mine ? "me" : ""}"><span class="art">${latest?.scene ? picture(latest.scene) : '<span class="new">?</span>'}</span><b>${esc(name)}${right === "" ? "" : `<em>${esc(right)}</em>`}</b>
    <small>${latest ? (latest.locked ? `Read ${esc(latest.title)} to see it` : esc(latest.title)) : "Nothing yet"}</small></div>`;
  const s = show(
    "club",
    `${bar(view.name)}<div class="in grow scroll"><div class="goal"><p><b>${view.pages} of ${view.goal}</b> pages this week<span>${view.points} points</span></p><div class="meter"><i style="width:${Math.min(100, (view.pages / view.goal) * 100)}%"></i></div></div>
    <div class="grid">${view.members.map((member) => card(member.me ? "You" : member.name, member.points, member.latest, member.me)).join("")}
      <button class="card" id="invite"><span class="art"><span class="new">+</span></span><b>Invite a friend</b><small>Code ${esc(view.code)}</small></button></div>
    ${view.issue ? `<h2>This week's issue</h2><div class="grid">${view.issue.map((item) => card(item.name, "", item, false)).join("")}</div>` : ""}
    ${hanging(left ? "look" : "glee", left ? `${left} more ${left === 1 ? "page" : "pages"} and your comic goes to print!` : "It's ready! You all made this.")}</div>
    <button class="go">Tell a page</button>`,
  );
  $(".go", s).onclick = cover;
  $("#invite", s).onclick = async () => {
    const url = `${location.origin}/?club=${view.code}`;
    try {
      if (navigator.share) await navigator.share({ title: "Join my Betaal club", url });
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
wake();
try {
  hello = await api("hello", null, { method: "GET" });
} catch (error) {
  toast(error.message);
}
await Promise.race([catchUp(), new Promise((late) => setTimeout(late, 3000))]);
if (!(me.language in hello.languages)) me.language = Object.keys(hello.languages)[0];
receive();
if (invited && !me.member) club();
else cover();
