/* Diagrams in the same inks as the comic. Each box is one part of the telling, blank until it's told. */
import { banner, esc, sfx } from "./kit.js";

const K = "#231a1c", Y = "#eab13a", R = "#cf4527", T = "#1d6f78", C = "#fff8e6", N = "#f7edd2";
const W = 390;
const FILLS = ["#f6cf6a", "#9fd0c6", "#f3a183", "#fdf0c4", "#a9c3e6"];

/** Lettering that fits its box: as big as it can be, on as few lines as it needs. */
function letters(text, x, y, w, h, most = 22, fill = K) {
  const words = String(text).trim().split(/\s+/);
  let rows, font = most;
  for (; font > 9; font -= 0.5) {
    const room = w / (font * 0.47);
    rows = [];
    for (const word of words) {
      if (rows.length && `${rows.at(-1)} ${word}`.length <= room) rows[rows.length - 1] += ` ${word}`;
      else rows.push(word);
    }
    if (rows.length * font * 1.06 <= h && Math.max(...rows.map((row) => row.length)) <= room) break;
  }
  const top = y - ((rows.length - 1) * font * 1.06) / 2 + font * 0.36;
  return `<g font-family="Bangers" font-size="${font}" letter-spacing=".4" text-anchor="middle" fill="${fill}">${rows.map((row, i) => `<text x="${x}" y="${top + i * font * 1.06}">${esc(row)}</text>`).join("")}</g>`;
}
const box = (x, y, w, h, fill, blank) =>
  `<rect x="${x + 4}" y="${y + 4}" width="${w}" height="${h}" rx="4" fill="${K}" opacity="${blank ? 0 : 1}"/><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="${blank ? C : fill}" stroke="${K}" stroke-width="4" ${blank ? 'stroke-dasharray="9 7"' : ""}/>`;
/** The flowchart's question: a box with pointed ends. */
const ask = (x, y, w, h, fill, blank) => {
  const at = (d) => `${x + d},${y + d + h / 2} ${x + d + 24},${y + d} ${x + d + w - 24},${y + d} ${x + d + w},${y + d + h / 2} ${x + d + w - 24},${y + d + h} ${x + d + 24},${y + d + h}`;
  return `${blank ? "" : `<polygon points="${at(4)}" fill="${K}"/>`}<polygon points="${at(0)}" fill="${blank ? C : fill}" stroke="${K}" stroke-width="4" stroke-linejoin="round" ${blank ? 'stroke-dasharray="9 7"' : ""}/>`;
};
const what = (x, y, size = 40) => `<text x="${x}" y="${y + size * 0.35}" font-family="Bangers" font-size="${size}" text-anchor="middle" fill="none" stroke="#6fb0ae" stroke-width="3">?</text>`;
const icon = (emoji, x, y, size) => `<text x="${x}" y="${y + size * 0.36}" font-size="${size}" text-anchor="middle" filter="url(#inkB)">${esc(emoji)}</text>`;
const arrow = (x1, y1, x2, y2) => {
  const a = Math.atan2(y2 - y1, x2 - x1), tip = (turn) => `${x2 - 13 * Math.cos(a + turn)} ${y2 - 13 * Math.sin(a + turn)}`;
  return `<path d="M${x1} ${y1}L${x2 - 7 * Math.cos(a)} ${y2 - 7 * Math.sin(a)}" stroke="${K}" stroke-width="5" fill="none"/><path d="M${x2} ${y2}L${tip(0.5)}L${tip(-0.5)}z" fill="${K}" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>`;
};
const tag = (text, x, y, fill) => `<g transform="translate(${x} ${y}) rotate(-5)"><rect x="-17" y="-10" width="34" height="20" fill="${fill}" stroke="${K}" stroke-width="2.5"/>${letters(text, 0, 0, 30, 18, 15, C)}</g>`;

/** Where each box goes. Round charts share one ring of places. */
function places(chart, top, bottom) {
  const n = chart.kinds.length, tall = bottom - top;
  if (chart.type === "loop" || chart.type === "parts") {
    const w = n > 4 ? 122 : 132, h = Math.min(96, tall / (n > 4 ? 5.6 : 4)), cy = top + tall / 2, ry = tall / 2 - h / 2 - 4;
    return chart.kinds.map((_, i) => {
      const a = -Math.PI / 2 + (i / n) * 2 * Math.PI;
      return { x: W / 2 + 121 * Math.cos(a) - w / 2, y: cy + ry * Math.sin(a) - h / 2, w, h, a };
    });
  }
  const row = tall / n;
  if (chart.type === "steps") {
    const side = chart.kinds.includes("choice"), w = side ? 226 : 300, x = side ? 16 : 45;
    const each = Math.min(row, 132), from = top + (tall - each * n) / 2;
    return chart.kinds.map((_, i) => ({ x, y: from + i * each, w, h: each - 32 }));
  }
  const head = chart.type === "versus" ? 6 : 0;
  return chart.kinds.map((_, i) => ({ x: 14, y: top + head + i * row, w: 362, h: row - 12 }));
}

const DRAW = {
  steps(chart, spots, nodes) {
    return spots.map((p, i) => {
      const node = nodes[i], choice = chart.kinds[i] === "choice", next = spots[i + 1], mid = p.x + p.w / 2, y = p.y + p.h / 2;
      const down = next ? arrow(mid, p.y + p.h + 4, mid, next.y - 3) : "";
      let out = (choice ? ask : box)(p.x, p.y, p.w, p.h, FILLS[i % 5], !node);
      if (!node) return [down, out + what(mid, y)];
      const size = Math.min(38, p.h * 0.62), pad = choice ? 34 : 14;
      out += icon(node.icon, p.x + pad + size / 2, y, size) + letters(node.label, p.x + pad + size + (p.w - pad * 1.6 - size) / 2, y, p.w - pad * 1.9 - size, p.h - 12);
      if (choice && node.exit) {
        const yes = node.when === "yes", ex = 274, w = 104, h = Math.min(66, p.h + 8);
        out += arrow(p.x + p.w + 2, y, ex - 2, y) + box(ex, y - h / 2, w, h, N) + letters(node.exit, ex + w / 2, y, w - 12, h - 10, 18) + tag(yes ? "yes" : "no", p.x + p.w + 14, y - 17, yes ? T : R);
        if (next) out += tag(yes ? "no" : "yes", mid + 26, p.y + p.h + 15, yes ? R : T);
      }
      return [down, out];
    });
  },
  loop(chart, spots, nodes) {
    const cy = (spots[0].y + spots[0].h / 2 + Math.max(...spots.map((p) => p.y + p.h / 2))) / 2;
    return spots.map((p, i) => {
      const q = spots[(i + 1) % spots.length], a = [p.x + p.w / 2, p.y + p.h / 2], b = [q.x + q.w / 2, q.y + q.h / 2];
      // From the edge of this box to the edge of the next, so the head is never hidden.
      const edge = (from, to, r) => {
        const dx = to[0] - from[0], dy = to[1] - from[1], t = Math.min((r.w / 2 + 7) / Math.abs(dx || 1e-6), (r.h / 2 + 8) / Math.abs(dy || 1e-6));
        return [from[0] + dx * t, from[1] + dy * t];
      };
      return [arrow(...edge(a, b, p), ...edge(b, a, q)), round(p, nodes[i], i) + (i ? "" : icon("🔄", W / 2, cy + 6, 44))];
    });
  },
  parts(chart, spots, nodes, top, bottom) {
    const cy = top + (bottom - top) / 2;
    return spots.map((p, i) => [
      `<path d="M${W / 2} ${cy}L${p.x + p.w / 2} ${p.y + p.h / 2}" stroke="${K}" stroke-width="5"/>`,
      round(p, nodes[i], i) + (i < spots.length - 1 ? "" : `<circle cx="${W / 2 + 3}" cy="${cy + 4}" r="43" fill="${K}"/><circle cx="${W / 2}" cy="${cy}" r="43" fill="${R}" stroke="${K}" stroke-width="4"/>${letters(chart.whole, W / 2, cy, 74, 54, 24, C)}`),
    ]);
  },
  versus(chart, spots, nodes) {
    return spots.map((p, i) => {
      const node = nodes[i], half = p.w / 2 - 5, y = p.y + 24, h = p.h - 24;
      const side = (x, text, fill) => box(x, y, half, h, fill, !node) + (node ? letters(text, x + half / 2, y + h / 2 + 4, half - 16, h - 15, 21) : what(x + half / 2, y + h / 2 + 3, 34));
      const name = node ? node.label : "...", wide = Math.min(190, name.length * 9.5 + 30);
      return ["", side(p.x, node?.left, "#f3b49b") + side(p.x + half + 10, node?.right, "#a8d3cb") + `<rect x="${W / 2 - wide / 2}" y="${y - 15}" width="${wide}" height="27" fill="${Y}" stroke="${K}" stroke-width="3.5"/>${letters(name, W / 2, y - 1, wide - 12, 24, 19)}`];
    });
  },
  bars(chart, spots, nodes) {
    const most = Math.max(...nodes.map((node) => node?.value || 0), 1e-9);
    return spots.map((p, i) => {
      const node = nodes[i], y = p.y + 27, h = Math.min(64, p.h - 32), long = node ? Math.max(10, (node.value / most) * 268) : 190;
      const name = node ? `<text x="${p.x + 2}" y="${p.y + 19}" font-family="Bangers" font-size="${Math.min(21, 700 / node.label.length)}" letter-spacing=".4" fill="${K}">${esc(node.label)}</text>` : "";
      return ["", name + box(p.x, y, long, h, [R, T, Y, "#5f7fb8", "#8a5a83"][i % 5], !node) + (node ? letters(node.shown, p.x + long + 46, y + h / 2, 80, h, 23) : what(p.x + long / 2, y + h / 2, 32))];
    });
  },
};
function round(p, node, i) {
  const x = p.x + p.w / 2, y = p.y + p.h / 2, blank = box(p.x, p.y, p.w, p.h, FILLS[i % 5], !node);
  return node ? `${blank}${icon(node.icon, x, p.y + p.h * 0.25, Math.min(34, p.h * 0.36))}${letters(node.label, x, p.y + p.h * 0.72, p.w - 14, p.h * 0.46, 20)}` : blank + what(x, y, 36);
}

const TOP = 66;
/** A told argument takes the bottom of the page. */
const floor = (chart, panels) => (panels.length > chart.kinds.length ? 446 : 590);

/** The page as a diagram. `panels` are the told parts, or null, and then how the argument ended. */
export function diagram(chart, panels, fresh = [], at = 'width="100%"') {
  const count = chart.kinds.length, bottom = floor(chart, panels), nodes = panels.slice(0, count).map((panel) => panel?.node);
  const top = chart.type === "versus" ? 108 : TOP, spots = places(chart, top, bottom);
  const drawn = DRAW[chart.type](chart, spots, nodes, top, bottom);
  const heads = chart.type === "versus" ? [chart.a, chart.b].map((name, i) => `<rect x="${14 + i * 186}" y="60" width="176" height="42" fill="${[R, T][i]}" stroke="${K}" stroke-width="4"/>${letters(name, 102 + i * 186, 82, 160, 34, 26, C)}`).join("") + sfx("VS", 195, 92, 30) : "";
  const verdict = panels[count] ? `<svg x="12" y="452" width="366" height="144" viewBox="0 0 380 150">${banner(panels[count])}</svg>` : "";
  return `<svg class="page" viewBox="0 0 390 602" ${at} role="img" aria-label="${esc(chart.title)}: ${nodes.filter(Boolean).length} of ${count} parts drawn"><rect width="390" height="602" fill="${N}"/><rect width="390" height="602" fill="url(#db)" opacity=".13"/><g transform="rotate(-1 195 30)"><rect x="16" y="12" width="358" height="38" fill="${K}"/>${letters(chart.title, 195, 31, 334, 30, 27, Y)}</g>${heads}<g filter="url(#ink)">${drawn.map(([under]) => under).join("")}</g>${drawn.map(([, over], i) => `<g class="${fresh.includes(i) ? "slam" : ""}">${over}</g>`).join("")}${verdict}</svg>`;
}

/** Where the first blank box is, so the reader's voice can scribble in it. */
export function gapIn(chart, panels) {
  const i = panels.findIndex((panel) => !panel);
  if (i < 0) return null;
  const p = places(chart, chart.type === "versus" ? 108 : TOP, floor(chart, panels))[i];
  return { i, x: p.x + 14, y: p.y + 6, w: p.w - 28, h: p.h - 12 };
}
