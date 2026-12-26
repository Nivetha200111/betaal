// The cast: Betaal, who hangs upside down and gets your story wrong, and King Vikram, who can't stay quiet.
// Both are cut out of the same painting. Betaal's hair, smoke, eyes and jaw move; see ink.js.
import { brush, calm, fetchEarly } from "./ink.js";

const HANG = "/static/betaal/hang.webp", LIDS = "/static/betaal/lids.webp", KING = "/static/betaal/king.webp";
/* p is a spot on his canvas, o the same spot on the painting it was cut from. His face is a plain flip, so they convert both ways. */
const GHOST = `uniform sampler2D art0, art1; uniform float jaw, lids, shake;
void main() {
  vec2 p = at * vec2(748, 1004);
  float lean = .035 * sin(t * 1.35) + shake * .03 * sin(t * 21.), c = cos(lean), s = sin(lean);
  p = mat2(c, -s, s, c) * (p - vec2(400, -60)) + vec2(400, -60);
  p.y += 7. * sin(t * 1.9) + shake * 7. * abs(sin(t * 10.5));
  float free = smoothstep(150., 470., length((p - vec2(560, 500)) * vec2(1, .92)));
  vec2 bend = vec2(17. * sin(p.y / 78. - t * 2.2) + 8. * sin(p.y / 36. + p.x / 80. - t * 3.4),
                   13. * sin(p.x / 82. + t * 2.4) + 6. * sin(p.x / 35. + p.y / 110. + t * 3.7)) * free;
  bend += (vec2(cloud(p / 150. + vec2(t * .45, 0)), cloud(p / 150. + vec2(t * .45, 9))) - .5) * 52. * free * free;
  vec2 q = p + bend, o = vec2(560. + (q.x - 500.) / 1.2, 560. - (q.y - 545.) / 1.2);
  float drop = exp(-pow((o.x - 632.) / 52., 2.)) * smoothstep(650., 688., o.y) * (1. - smoothstep(735., 820., o.y));
  q.y += jaw * 21. * drop;
  vec4 ink = q.x < 0. || q.x > 748. || q.y < 0. || q.y > 1004. ? vec4(0) : texture2D(art0, q / vec2(748, 1004));
  vec2 e = (q - vec2(504, 478)) / vec2(160, 93);
  if (lids > .01 && e.x > 0. && e.x < 1. && e.y > 0. && e.y < 1.) {
    vec4 lid = texture2D(art1, e);
    float edge = o.x < 648. ? mix(569., 611., lids) + 3. * cos((o.x - 606.) / 22.) : mix(547., 585., lids);
    ink = mix(ink, lid + ink * (1. - lid.a), smoothstep(1., -1., o.y - edge));
    float lash = smoothstep(2.6, 1.2, abs(o.y - edge)) * step(lids, .92) * smoothstep(.75, .95, lid.a) * step(.5, ink.a);
    ink.rgb = mix(ink.rgb, vec3(.05, .04, .06), lash);
  }
  float thick = 0., line = 0.;
  for (int i = 0; i < 5; i++) {
    float k = float(i), u = clamp((430. - k * 14. - p.y) / (400. - k * 10.), 0., 1.);
    float x = 190. + k * 66. + (16. + 66. * u) * sin(p.y / (84. + k * 8.) + t * (1.4 + k * .12) + k * 1.9) * u + 18. * sin(p.y / 39. + t * 2.2 + k * 3.) * u * u;
    float wide = (13. + 27. * sin(3.14 * min(1., u * 1.15))) * (.75 + .25 * sin(p.y / 57. - t * 1.6 + k)), d = abs(p.x - x), fade = smoothstep(0., .2, u) * smoothstep(1., .55, u);
    thick = max(thick, (1. - smoothstep(0., wide, d)) * fade);
    line = max(line, smoothstep(2.8, .7, abs(d - wide * .82)) * fade * (.35 + .65 * noise(vec2(p.y / 44. + t * 1.3, k * 9.))));
  }
  gl_FragColor = (ink + smoke(p, thick, line) * (1. - ink.a)) * smoothstep(2., 90., at.x * 748.);
}`;

/** How his face moves in each mood, second by second. */
const blink = (t) => Math.max(0, 1 - Math.abs((t % 4.3) - 3.9) / 0.11);
const chatter = (t) => Math.max(0, 0.55 * Math.sin(t * 13) + 0.45 * Math.sin(t * 7.7 + 1)) * (0.6 + 0.4 * Math.sin(t * 2.1));
const FACES = {
  look: (t) => ({ jaw: 0, lids: blink(t), shake: 0 }),
  shout: (t) => ({ jaw: 0.25 + 0.75 * chatter(t), lids: 0, shake: 0.35 }),
  sly: (t) => ({ jaw: 0.3 * chatter(t * 0.6), lids: 0.46 + 0.54 * blink(t), shake: 0 }),
  glee: (t) => ({ jaw: 0.35 + 0.65 * Math.abs(Math.sin(t * 10.5)), lids: 1, shake: 1 }),
};

/* One canvas is reused as he moves from screen to screen, so he never flickers and phones never run out of WebGL. */
const spare = [];
class Ghost extends HTMLElement {
  connectedCallback() {
    this.setAttribute("aria-hidden", "true");
    this.start = performance.now();
    this.kit = spare.pop();
    if (!this.kit) {
      const canvas = Object.assign(document.createElement("canvas"), { width: 748, height: 1004 });
      this.kit = { canvas, ready: brush(canvas, GHOST, [HANG, LIDS], true) };
      // Phones take WebGL away from a sleeping app. When that happens he starts again on a new canvas.
      canvas.addEventListener("webglcontextlost", () => {
        const at = spare.findIndex((kit) => kit.canvas === canvas);
        if (at >= 0) spare.splice(at, 1);
        const ghost = canvas.closest("betaal-ghost");
        if (ghost?.kit?.canvas !== canvas) return;
        cancelAnimationFrame(ghost.next);
        ghost.kit = ghost.at = null;
        ghost.connectedCallback();
      });
    }
    const { canvas, ready } = this.kit;
    this.replaceChildren(canvas);
    ready.then(
      (draw) => {
        if (this.kit?.canvas !== canvas) return;
        this.at = (t) => draw(t, (FACES[this.getAttribute("mood")] || FACES.look)(t));
        this.at(0);
        if (!calm()) this.next = requestAnimationFrame((now) => this.play(now));
      },
      (error) => console.warn("Betaal can't move here:", error),
    );
  }
  play(now) {
    if (this.held) return;
    this.at(((now - this.start) / 1000) % 600);
    this.next = requestAnimationFrame((later) => this.play(later));
  }
  /** Stops the clock, so a film can draw him at any second with at(). */
  hold() {
    this.held = true;
  }
  disconnectedCallback() {
    cancelAnimationFrame(this.next);
    if (this.kit) spare.push(this.kit);
    this.kit = this.at = null;
  }
}
customElements.define("betaal-ghost", Ghost);

export const betaal = (mood = "look") => `<betaal-ghost class="betaal" mood="${mood}"></betaal-ghost>`;
/** Fetches the paintings early, so nobody pops in late. */
export const wake = () => fetchEarly(HANG, LIDS, KING, "/static/betaal/carried.webp", "/static/betaal/loose.png");
export const king = (mood) => `<img class="king${mood === "shout" ? " loud" : ""}" src="${KING}" width="462" height="640" alt="" draggable="false">`;

const K="#231a1c";
export const KING_DEFS=`<pattern id="hat" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-48)"><rect width="1.9" height="5" fill="${K}"/></pattern><filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="2" seed="7" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="2.6"/></filter>`;
export const NIGHT_DEFS = `<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#12173a"/><stop offset=".55" stop-color="#1f2c5c"/><stop offset="1" stop-color="#2b6474"/></linearGradient><linearGradient id="up" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient><mask id="rise" maskUnits="userSpaceOnUse" x="0" y="330" width="390" height="514"><rect y="330" width="390" height="514" fill="url(#up)"/></mask><pattern id="mist" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><circle cx="4" cy="4" r="1.5" fill="#6db3b3" opacity=".5"/></pattern>`;
