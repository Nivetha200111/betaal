// Moves the painted characters. Each one is a picture on a small WebGL canvas, bent a little on every frame, so ink can drift like smoke.
const pictures = new Map();
const load = (src) => {
  if (!pictures.has(src)) {
    const image = new Image();
    image.src = src;
    pictures.set(src, image.decode().then(() => image));
    pictures.get(src).catch(() => pictures.delete(src));
  }
  return pictures.get(src);
};
export const fetchEarly = (...names) => names.forEach((name) => load(name).catch(() => {}));
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Shared by both characters: soft noise, and one ribbon of smoke in the painting's own lines and print dots. */
export const INK = `precision highp float;
varying vec2 at; uniform float t;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float cloud(vec2 p) { return .55 * noise(p) + .3 * noise(p * 2.1 + 7.) + .15 * noise(p * 4.3 + 3.); }
vec4 smoke(vec2 p, float thick, float line) {
  vec2 cell = fract(mat2(.707, -.707, .707, .707) * p / 7.) - .5;
  float dots = smoothstep(.07, -.07, length(cell) - .66 * thick) * step(.03, thick);
  return vec4(mix(vec3(.42, .64, .78), vec3(.76, .9, .97), line), 1) * max(dots * .55, line * .75);
}
`;

/** Sets a canvas up with a shader and its pictures. Returns a function that draws it: seconds, then any other numbers the shader wants. */
export async function brush(canvas, shader, sources, keep = false) {
  const images = await Promise.all(sources.map(load));
  const gl = canvas.getContext("webgl", { premultipliedAlpha: true, preserveDrawingBuffer: keep });
  if (!gl) {
    // No WebGL: he still shows up, he just keeps still.
    const [art] = images;
    canvas.getContext("2d")?.drawImage(art, canvas.width - art.naturalWidth, 0);
    return () => {};
  }
  const program = gl.createProgram();
  for (const [kind, code] of [[gl.VERTEX_SHADER, "attribute vec2 p; varying vec2 at; void main() { at = vec2(p.x, -p.y) * .5 + .5; gl_Position = vec4(p, 0, 1); }"], [gl.FRAGMENT_SHADER, INK + shader]]) {
    const part = gl.createShader(kind);
    gl.shaderSource(part, code);
    gl.compileShader(part);
    if (!gl.getShaderParameter(part, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(part));
    gl.attachShader(program, part);
  }
  gl.linkProgram(program);
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(gl.getAttribLocation(program, "p"), 2, gl.FLOAT, false, 0, 0);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  images.forEach((image, i) => {
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    for (const [name, value] of [["MIN_FILTER", "LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]]) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${name}`], gl[value]);
    gl.uniform1i(gl.getUniformLocation(program, `art${i}`), i);
  });
  const spots = {};
  return (seconds, more = {}) => {
    for (const [name, value] of Object.entries({ t: seconds, ...more })) gl.uniform1f((spots[name] ??= gl.getUniformLocation(program, name)), value);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
}
