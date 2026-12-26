// The night road. In the old tale King Vikram carries Betaal from his tree to a yogi's fire, and hears a story on every trip.
// Here the reader is the king: every page told is one more step.
export const TALES = 25;

/** The king walking with Betaal on his back: a painting, cut out so the country can slide past behind it. */
export const carrying = () => '<canvas class="duo" width="900" height="995" aria-hidden="true"></canvas>';

const FREE = 306; // Left of here is only hair and smoke, so only that part blows in the wind.
/** Puts the painting on its canvas, then ripples the loose ends column by column, more towards the tips. */
export async function blow(canvas) {
  const art = new Image();
  art.src = "/static/betaal/carried.webp";
  await art.decode();
  const pen = canvas.getContext("2d");
  pen.drawImage(art, 0, 0);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const draw = (now) => {
    if (!canvas.isConnected) return;
    pen.clearRect(0, 0, FREE, 995);
    for (let x = 0; x < FREE; x += 3) {
      const loose = (1 - x / FREE) ** 1.3;
      const lift = loose * (15 * Math.sin(x / 48 + now / 420) + 7 * Math.sin(x / 21 + now / 260));
      pen.drawImage(art, x, 0, 3, 995, x, lift, 3, 995);
    }
    requestAnimationFrame(draw);
  };
  requestAnimationFrame(draw);
}

/* Each strip repeats every 390, so it can slide by for ever. */
const WIDE = 1170;
const ridge = (base, waves, color) => {
  const y = (x) => base + waves.reduce((sum, [times, size, shift]) => sum + size * Math.sin((x / 390) * times * 2 * Math.PI + shift), 0);
  const top = Array.from({ length: WIDE / 15 + 1 }, (_, i) => `${i * 15} ${y(i * 15).toFixed(1)}`).join("L");
  return `<path d="M${top}V460H0Z" fill="${color}"/>`;
};
const thrice = (art) => [0, 390, 780].map((x) => `<g transform="translate(${x} 0)">${art}</g>`).join("");
const strip = (how, art, look = "ink") => `<svg class="pass ${how}" viewBox="0 0 ${WIDE} 440" aria-hidden="true"><g filter="url(#${look})">${art}</g></svg>`;
const puffs = (list) => thrice(list.map(([x, y, rx, ry, o]) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" opacity="${o}"/>`).join(""));
/** Low mist: one bank behind them, one across the front. */
export const mist = (how) =>
  strip(`fog ${how}`, `<defs><filter id="soft-${how}" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="11"/></filter></defs><g fill="#a9cfe2" filter="url(#soft-${how})">${puffs(how === "behind" ? [[60, 300, 90, 15, 0.6], [215, 322, 120, 13, 0.5], [330, 286, 70, 11, 0.45]] : [[40, 408, 110, 20, 0.75], [190, 428, 120, 24, 0.8], [330, 412, 90, 17, 0.65]])}</g>`, "none");
const TREE = '<path d="M-10 0Q0 -70 -12 -128Q-70 -118 -76 -164Q-70 -212 -20 -208Q12 -246 56 -214Q104 -214 104 -170Q96 -132 36 -134Q20 -70 34 0Z"/><path d="M-48 -138Q-44 -90 -50 -56Q-56 -96 -58 -138ZM74 -144Q80 -90 72 -44Q64 -96 64 -144Z"/>';

/** The country he walks through. It slides past him, and the yogi's fire on the horizon grows with every page. */
export function country(step) {
  const fire = 0.45 + (step / TALES) * 0.9;
  return `<svg class="scene" viewBox="0 0 390 440" preserveAspectRatio="xMidYMin slice" aria-hidden="true"><rect width="390" height="440" fill="#1a2750"/><rect y="110" width="390" height="330" fill="url(#mist)"/>
  <g fill="#f7edd2">${[[30, 40], [96, 24], [168, 64], [204, 130], [356, 30], [24, 150], [372, 190]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="${1.4 + (i % 3) * 0.5}"/>`).join("")}</g></svg>
  <svg class="moon" viewBox="0 0 200 200" aria-hidden="true"><g filter="url(#ink)"><circle cx="100" cy="100" r="88" fill="#f0c95a"/></g><circle cx="100" cy="100" r="88" fill="url(#d1)" opacity=".28"/></svg>
  ${strip("far", ridge(262, [[1, 16, 0.4], [2, 9, 2]], "#1d6f78"))}
  <svg class="fire" viewBox="-60 -90 120 110" aria-hidden="true"><g transform="scale(${fire.toFixed(3)})"><circle cy="-16" r="46" fill="#eab13a" opacity=".3"/><g filter="url(#ink)"><path d="M-20 0Q-28 -22 -8 -38Q-8 -24 2 -20Q0 -44 12 -54Q12 -34 22 -24Q28 -8 18 0Z" fill="#cf4527" stroke="#231a1c" stroke-width="3"/><path d="M-8 0Q-12 -14 2 -24Q4 -12 10 -10Q12 -4 8 0Z" fill="#f0c95a"/></g></g></svg>
  ${strip("mid", `<g fill="#10193a">${thrice(`<g transform="translate(96 338) scale(1.05)">${TREE}</g><g transform="translate(282 336) scale(.62)">${TREE}</g>`)}</g>${ridge(326, [[1, 9, 1.2], [3, 4, 0]], "#14233f")}`)}
  ${strip("near", `${ridge(384, [[1, 5, 0], [2, 3, 1]], "#c9a86a")}<g stroke="#231a1c" stroke-width="3" stroke-linecap="round" opacity=".55">${thrice('<path d="M30 408l12-1M118 420l15 1M206 404l12 2M300 416l15 0M356 406l9-1"/>')}</g>${ridge(430, [[2, 5, 2]], "#14233f")}`)}`;
}

/** Twenty-five milestones, from his tree to the fire, and where the king is now. */
export function milestones(step, away) {
  const x = (i) => 36 + (i / TALES) * 158, y = (i) => 27 + Math.sin(i * 0.62) * 4;
  const stone = (i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(i).toFixed(1)}" r="${i % 5 ? 2.3 : 3.8}" fill="${i <= step ? "#eab13a" : "#1a2750"}" stroke="${i <= step ? "#231a1c" : "#8fa3c9"}" stroke-width="1.5"/>`;
  const all = Array.from({ length: TALES }, (_, i) => stone(i + 1)).join("");
  const mark = `<g transform="translate(${x(step).toFixed(1)} ${(y(step) - 6).toFixed(1)})"><path d="M4 -13Q16 -20 15 -30Q24 -18 9 -9Z" fill="#cf4527" stroke="#231a1c" stroke-width="1.6"/><path d="M-10 -2Q-13 -15 0 -16Q13 -15 10 -2Q0 -5 -10 -2Z" fill="#cf4527" stroke="#231a1c" stroke-width="2"/><path d="M-10 -2Q0 -6 10 -2L9 3Q0 -1 -9 3Z" fill="#eab13a" stroke="#231a1c" stroke-width="1.6"/></g>`;
  const ghost = away ? '<g transform="translate(30 13)"><path d="M-6 -5Q-6 9 0 9Q6 9 6 -5L3 -2L0 -6L-3 -2Z" fill="#cfe6f2" stroke="#231a1c" stroke-width="1.5"/><circle cx="-2" cy="4" r="1" fill="#231a1c"/><circle cx="2.2" cy="4" r="1" fill="#231a1c"/></g>' : "";
  return `<svg viewBox="0 0 230 42" aria-hidden="true"><path d="M12 37Q15 24 11 16Q-1 16 2 7Q8 -1 18 3Q30 0 32 9Q31 17 20 16Q17 25 21 37Z" fill="#0d1430" stroke="#8fa3c9" stroke-width="1.3"/>${all}<g transform="translate(212 38)"><path d="M-11 0Q-15 -12 -4 -21Q-4 -13 1 -11Q0 -24 7 -30Q7 -19 12 -13Q15 -4 10 0Z" fill="#cf4527" stroke="#231a1c" stroke-width="1.8"/><path d="M-4 0Q-6 -8 1 -13Q2 -7 5 -5Q7 -2 4 0Z" fill="#f0c95a"/></g>${mark}${ghost}</svg>`;
}
