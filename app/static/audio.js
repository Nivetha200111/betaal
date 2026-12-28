// Listens in short clips, cut where the reader pauses, so panels appear while they talk.

const RATE = 16000;
const LONGEST_MS = 26000;
const PAUSE_MS = 750;

let context, playing;

/** Must run inside a tap, or phones refuse to play sound. */
export async function unlock() {
  context ??= new (window.AudioContext || window.webkitAudioContext)();
  await context.resume();
}

const DEEPER = 0.88;

/** Turns a voice into Betaal's: lower, a little rough, with an even lower one underneath. No echo, so every word is clear. */
function possess(buffer) {
  const { sampleRate } = buffer;
  const said = buffer.getChannelData(0);
  const length = Math.floor((said.length - 2) / DEEPER);
  const at = (samples, i) => {
    const k = Math.floor(i);
    return (samples[k] || 0) + ((samples[k + 1] || 0) - (samples[k] || 0)) * (i - k);
  };
  const voice = new Float32Array(length);
  for (let i = 0; i < length; i++) {
    const t = i / sampleRate;
    const rattle = 0.5 + 0.5 * Math.sin(2 * Math.PI * (33 * t + 1.2 * Math.sin(5.3 * t) + 0.7 * Math.sin(8.9 * t)));
    voice[i] = Math.tanh(1.5 * at(said, i * DEEPER) * (1 - 0.3 * rattle * rattle));
  }
  // An octave down at the same speed: half-speed slices laid over each other.
  const slice = Math.round(0.06 * sampleRate);
  const out = context.createBuffer(1, length + slice, sampleRate);
  const samples = out.getChannelData(0);
  samples.set(voice);
  for (let from = 0; from + 2 * slice < length; from += slice) {
    for (let i = 0; i < 2 * slice; i++) {
      const fade = 0.5 - 0.5 * Math.cos((Math.PI * i) / slice);
      samples[from + i] += 0.35 * fade * at(voice, from + i / 2);
    }
  }
  return out;
}

/** The same voice for a live call, where the sound comes in small pieces. His call voice is set deep already, and arrives
 * a little muffled, so this brightens it and adds the roughness and the lower one underneath. It joins the pieces without a click and never slows him down. */
export function haunting(rate) {
  const turn = 2 * Math.round(0.06 * rate);
  let past = new Float32Array(turn + 2); // The last bit of sound, for the lower voice to be read back from.
  const drift = 1 - Math.exp((-2 * Math.PI * 1100) / rate);
  let dull = 0; // Everything below about 1100 Hz. What's left over is the brightness, and gets turned up.
  let n = 0;
  return (samples) => {
    const heard = new Float32Array(past.length + samples.length);
    heard.set(past);
    heard.set(samples, past.length);
    const out = new Float32Array(samples.length);
    for (let i = 0; i < samples.length; i++, n++) {
      const t = n / rate;
      const rattle = 0.5 + 0.5 * Math.sin(2 * Math.PI * (33 * t + 1.2 * Math.sin(5.3 * t) + 0.7 * Math.sin(8.9 * t)));
      let under = 0; // An octave down: two readers at half speed, taking turns so the words keep time.
      for (const half of [0, 0.5]) {
        const gone = (n / 2 / turn + half) % 1;
        const from = past.length + i - gone * turn;
        const k = Math.floor(from);
        const next = Math.min(k + 1, heard.length - 1);
        under += (0.5 - 0.5 * Math.cos(2 * Math.PI * gone)) * (heard[k] + (heard[next] - heard[k]) * (from - k));
      }
      dull += drift * (samples[i] - dull);
      const clear = samples[i] + 1.7 * (samples[i] - dull);
      const voice = Math.tanh(1.5 * clear * (1 - 0.3 * rattle * rattle)) + 0.35 * Math.tanh(1.5 * under);
      out[i] = Math.max(-1, Math.min(1, 0.85 * voice));
    }
    past = heard.slice(-past.length);
    return out;
  };
}

/** Plays a clip, stopping whatever was playing. Resolves when it ends. */
export async function play(bytes, ghost = false) {
  const decoded = await context.decodeAudioData(bytes);
  hush();
  playing = context.createBufferSource();
  playing.buffer = ghost ? possess(decoded) : decoded;
  playing.connect(context.destination);
  const source = playing;
  source.start();
  await new Promise((done) => (source.onended = done));
}

export function hush() {
  playing?.stop();
  playing = null;
}

async function toWav(blob) {
  const decoded = await context.decodeAudioData(await blob.arrayBuffer());
  const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(decoded.duration * RATE)), RATE);
  const source = offline.createBufferSource();
  source.buffer = decoded;
  source.connect(offline.destination);
  source.start();
  const samples = (await offline.startRendering()).getChannelData(0);
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const text = (at, value) => [...value].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  text(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true);
  view.setUint32(28, RATE * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, i) => {
    const s = Math.max(-1, Math.min(1, sample));
    view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  });
  return new Blob([view], { type: "audio/wav" });
}

/** One take of the reader's voice, up to `seconds` long. Resolves to a WAV when it ends. It only ever lives in this page. */
export async function record(seconds, onTick = () => {}) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  const recorder = new MediaRecorder(stream);
  const parts = [];
  recorder.ondataavailable = (event) => parts.push(event.data);
  const began = performance.now();
  const stop = () => recorder.state !== "inactive" && recorder.stop();
  const timer = setInterval(() => {
    const left = seconds - (performance.now() - began) / 1000;
    onTick(Math.max(0, Math.ceil(left)));
    if (left <= 0) stop();
  }, 200);
  const wav = new Promise((done, fail) => {
    recorder.onstop = () => {
      clearInterval(timer);
      stream.getTracks().forEach((track) => track.stop());
      toWav(new Blob(parts, { type: recorder.mimeType })).then(done, fail);
    };
  });
  recorder.start();
  return { wav, stop };
}

export class Listener {
  /** `onClip` gets a promise of a WAV for each stretch of speech. `onLevel` gets how loud it is, 0 to 1. */
  constructor(onClip, onLevel = () => {}) {
    this.onClip = onClip;
    this.onLevel = onLevel;
  }

  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    const meter = context.createAnalyser();
    meter.fftSize = 1024;
    context.createMediaStreamSource(this.stream).connect(meter);
    const wave = new Float32Array(meter.fftSize);
    let floor = 0.01;
    let last = performance.now();
    this.#record();
    this.timer = setInterval(() => {
      meter.getFloatTimeDomainData(wave);
      const level = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length);
      const now = performance.now();
      floor = Math.min(floor * 1.01, Math.max(level, 0.001));
      const clip = this.clip;
      if (level > Math.max(0.012, floor * 3)) {
        clip.spoke += now - last;
        clip.voice = now;
      }
      last = now;
      this.onLevel(Math.min(1, level * 8));
      const paused = clip.spoke > 250 && now - clip.voice > PAUSE_MS;
      const silent = clip.spoke <= 250 && now - clip.began > 8000;
      if (paused || silent || now - clip.began > LONGEST_MS) {
        this.#cut();
        this.#record();
      }
    }, 60);
  }

  #record() {
    const recorder = new MediaRecorder(this.stream);
    const parts = [];
    recorder.ondataavailable = (event) => parts.push(event.data);
    const now = performance.now();
    this.clip = { recorder, parts, began: now, voice: now, spoke: 0 };
    recorder.start();
  }

  #cut() {
    const { recorder, parts, spoke } = this.clip;
    const blob = new Promise((done) => {
      recorder.onstop = () => done(new Blob(parts, { type: recorder.mimeType }));
    });
    recorder.stop();
    if (spoke > 150) this.onClip(blob.then(toWav));
  }

  stop() {
    if (!this.stream) return;
    clearInterval(this.timer);
    this.#cut();
    this.stream.getTracks().forEach((track) => track.stop());
    this.stream = null;
    this.onLevel(0);
  }
}
