// Runs inside Betaal's web page, and gives it the few things a web view leaves out.
// Messages go to the app through BetaalApp.postMessage. The app calls the __betaal functions back.
(() => {
  const $ = (q) => document.querySelector(q);
  if (window.__betaal || !$("#app")) return; // Already here, or here too early.
  const tell = (kind, more = {}) => BetaalApp.postMessage(JSON.stringify({ kind, ...more }));

  /* ---------- sharing: web views have no navigator.share ---------- */
  const waiting = new Map();
  let last = 0;
  const base64 = (file) =>
    new Promise((ok, no) => {
      const reader = new FileReader();
      reader.onload = () => ok(reader.result.slice(reader.result.indexOf(",") + 1));
      reader.onerror = () => no(reader.error);
      reader.readAsDataURL(file);
    });
  const canShare = (data) => !!data && (!data.files || (data.files.length === 1 && data.files[0].type === "image/png"));
  const share = async (data = {}) => {
    if (!canShare(data)) throw new TypeError("Betaal can't share that");
    const file = data.files?.[0];
    const more = file ? { image: await base64(file) } : { words: [data.title, data.text, data.url].filter(Boolean).join("\n") };
    return new Promise((ok, no) => {
      const id = (last += 1);
      waiting.set(id, { ok, no });
      tell("share", { id, ...more });
    });
  };
  Object.defineProperty(navigator, "canShare", { value: canShare, configurable: true });
  Object.defineProperty(navigator, "share", { value: share, configurable: true });

  /* ---------- the daily knock: a line at the foot of "My day" ---------- */
  let knock = "";
  const label = () => (knock ? `I'll knock at ${knock}` : "Remind me every day");
  const offer = () => {
    const side = $("#today > .side");
    if (!side || $("#app-knock")) return;
    const button = document.createElement("button");
    button.id = "app-knock";
    button.className = "link";
    button.textContent = label();
    button.onclick = () => tell("knock");
    side.append(button);
  };

  /* ---------- what the app needs to know ---------- */
  const screen = () => $("#app > .s")?.id || "";
  const shelf = () => {
    let me = {};
    try {
      me = JSON.parse(localStorage.getItem("betaal") || "{}");
    } catch {}
    const books = Array.isArray(me.books) ? me.books : [];
    const book = books.some((b) => b.title === me.now) ? me.now : "";
    const { step, last, away } = me.road || {}; // The night road. Missing until the first page is told.
    return {
      book,
      pages: books.reduce((sum, b) => sum + (b.pages?.length || 0), 0),
      last: String(last || ""),
      step: Math.trunc(step) || 0,
      flown: Boolean(away),
    };
  };
  const changed = () => {
    if (!screen()) return;
    offer();
    tell("screen", shelf());
  };

  window.__betaal = {
    shared(id, problem) {
      const { ok, no } = waiting.get(id) || {};
      waiting.delete(id);
      if (problem) no?.(new DOMException(problem, problem));
      else ok?.();
    },
    knock(at) {
      knock = at;
      if ($("#app-knock")) $("#app-knock").textContent = label();
    },
    /** One step back. Says "leave" when there is nowhere further back, and "ask" when it would lose the page. */
    back() {
      const close = $(".sheet button.link");
      if (close) return close.click(), "done";
      if (["read", "tell", "gap"].includes(screen())) return "ask";
      const home = $(".s .home");
      if (!home) return "leave";
      home.click();
      return "done";
    },
    /** Back to the cover, whatever is open. */
    home() {
      const home = $(".s .home");
      if (home) return home.click();
      history.replaceState(null, "", "/");
      location.reload();
    },
    /** Something shared from another app, on a page that's already open. */
    open(hash) {
      // The same thing shared twice should still count as new.
      history.replaceState(null, "", location.pathname + location.search);
      location.hash = hash;
    },
  };

  new MutationObserver(changed).observe($("#app"), { childList: true });
  // The splash screen stays up until the first page has been drawn.
  requestAnimationFrame(() => requestAnimationFrame(changed));
})();
