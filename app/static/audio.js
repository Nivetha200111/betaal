// Listens in short clips, cut where the reader pauses, so panels appear while they talk.

const RATE = 16000;
const LONGEST_MS = 26000;
const PAUSE_MS = 750;

let context;
const playing = [];

/** Must run inside a tap, or phones refuse to play sound. */
export async function unlock() {
  context ??= new (window.AudioContext || window.webkitAudioContext)();
  await context.resume();
}

const PITCH = 1.15;
let room;
/** A small hollow room for Betaal to haunt. */
function haunt() {
  if (room) return room;
  const length = Math.round(context.sampleRate * 1.1);
  const echo = context.createBuffer(1, length, context.sampleRate);
  const samples = echo.getChannelData(0);
  for (let i = 0; i < length; i++) samples[i] = (Math.random() * 2 - 1) * Math.exp((-4.6 * i) / length);
  room = context.createConvolver();
  room.buffer = echo;
  const wet = context.createGain();
  wet.gain.value = 0.22;
  room.connect(wet).connect(context.destination);
  return room;
}

/** Plays a clip, stopping whatever was playing. Resolves when it ends.
 *  Betaal is a ghost: he's played higher, with an echo and a second, slightly flat voice just behind him. */
export async function play(bytes, ghost = false) {
  const buffer = await context.decodeAudioData(bytes);
  hush();
  const voice = (rate, loud, wait) => {
    const source = context.createBufferSource();
    const gain = context.createGain();
    source.buffer = buffer;
    source.playbackRate.value = rate;
    gain.gain.value = loud;
    source.connect(gain).connect(context.destination);
    if (ghost) gain.connect(haunt());
    source.start(context.currentTime + wait);
    playing.push(source);
    return source;
  };
  const main = voice(ghost ? PITCH : 1, 1, 0);
  if (ghost) voice(PITCH * 0.982, 0.24, 0.026);
  await new Promise((done) => (main.onended = done));
}

let laugh;
/** "Eeehheeehhheeee!" His giggle, made ahead of time from his own voice. */
export async function giggle() {
  laugh ??= fetch("/static/betaal/giggle.mp3").then((file) => file.arrayBuffer());
  await unlock();
  const buffer = await context.decodeAudioData((await laugh).slice(0));
  hush();
  const source = context.createBufferSource();
  source.buffer = buffer;
  source.connect(context.destination);
  source.start();
  playing.push(source);
  await new Promise((done) => (source.onended = done));
}

export function hush() {
  for (const source of playing.splice(0)) source.stop();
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
