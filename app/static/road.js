// The night road. In the old tale King Vikram carries Betaal from his tree to a yogi's fire, and hears a story on every trip.
// Here the reader is the king: every page told is one more step.
export const TALES = 25;

/** The king walking with Betaal on his back: a painting, cut out so the country can slide past behind it. */
export const carrying = () => '<canvas class="duo" width="1040" height="995" aria-hidden="true"></canvas>';

/* The painting is bent a little on every frame. loose.png says how far each part may drift: the king is solid, Betaal is smoke.
   Behind him, more smoke peels off in the painting's own lines and print dots. */
const FLOW = `precision highp float;
varying vec2 at; uniform sampler2D art, loose; uniform float t;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float cloud(vec2 p) { return .55 * noise(p) + .3 * noise(p * 2.1 + 7.) + .15 * noise(p * 4.3 + 3.); }
vec4 paint(vec2 p) { vec2 q = vec2((p.x - 140.) / 900., p.y / 995.); return q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1. ? vec4(0) : texture2D(art, q); }
void main() {
  vec2 p = at * vec2(1040, 995);
  float w = texture2D(loose, at).r;
  vec2 bend = vec2(9. * sin(p.y / 74. - t * 2.1) + 5. * sin(p.y / 33. + p.x / 90. - t * 3.2),
                   21. * sin(p.x / 88. + t * 2.5) + 8. * sin(p.x / 37. + p.y / 120. + t * 4.1)) * w;
  bend += (vec2(cloud(p / 150. + vec2(t * .5, 0)), cloud(p / 150. + vec2(t * .5, 9))) - .5) * 58. * w * w;
  vec4 c = paint(p + bend);
  float thick = 0., line = 0.;
  for (int i = 0; i < 5; i++) {
    float k = float(i), u = clamp((470. - k * 22. - p.x) / (440. - k * 16.), 0., 1.);
    float y = 560. + k * 74. + (18. + 62. * u) * sin(p.x / (92. + k * 9.) + t * (1.5 + k * .13) + k * 1.9) * u + 22. * sin(p.x / 41. + t * 2.3 + k * 3.) * u * u;
    float wide = (12. + 26. * sin(3.14 * min(1., u * 1.15))) * (.75 + .25 * sin(p.x / 60. - t * 1.7 + k));
    float d = abs(p.y - y), fade = smoothstep(0., .16, u) * smoothstep(1., .62, u);
    thick = max(thick, (1. - smoothstep(0., wide, d)) * fade);
    line = max(line, smoothstep(2.6, .6, abs(d - wide * .82)) * fade * (.35 + .65 * noise(vec2(p.x / 45. + t * 1.4, k * 9.))));
  }
  vec2 cell = fract(mat2(.707, -.707, .707, .707) * p / 7.) - .5;
  float dots = smoothstep(.07, -.07, length(cell) - .66 * thick) * step(.03, thick);
  float a = max(dots * .55, line * .75);
  vec4 smoke = vec4(mix(vec3(.42, .64, .78), vec3(.76, .9, .97), line), 1) * a;
  gl_FragColor = c + smoke * (1. - c.a);
}`;
const load = async (src) => {
  const image = new Image();
  image.src = src;
  await image.decode();
  return image;
};
/** Puts the painting on its canvas and sets Betaal drifting. Returns a function that draws him at any second. */
export async function blow(canvas, play = true) {
  const [art, loose] = await Promise.all([load("/static/betaal/carried.webp"), load("/static/betaal/loose.png")]);
  const gl = canvas.getContext("webgl", { premultipliedAlpha: true, preserveDrawingBuffer: !play });
  if (!gl) return canvas.getContext("2d").drawImage(art, 140, 0);
  const program = gl.createProgram();
  for (const [kind, code] of [[gl.VERTEX_SHADER, "attribute vec2 p; varying vec2 at; void main() { at = vec2(p.x, -p.y) * .5 + .5; gl_Position = vec4(p, 0, 1); }"], [gl.FRAGMENT_SHADER, FLOW]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(gl.getAttribLocation(program, "p"), 2, gl.FLOAT, false, 0, 0);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  [art, loose].forEach((image, i) => {
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    for (const [name, value] of [["MIN_FILTER", "LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]]) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${name}`], gl[value]);
    gl.uniform1i(gl.getUniformLocation(program, i ? "loose" : "art"), i);
  });
  const clock = gl.getUniformLocation(program, "t");
  const draw = (seconds) => {
    gl.uniform1f(clock, seconds);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  draw(0);
  if (!play || matchMedia("(prefers-reduced-motion: reduce)").matches) return draw;
  const start = performance.now();
  const next = (now) => {
    if (!canvas.isConnected) return gl.getExtension("WEBGL_lose_context")?.loseContext();
    draw(((now - start) / 1000) % 600);
    requestAnimationFrame(next);
  };
  requestAnimationFrame(next);
  return draw;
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
