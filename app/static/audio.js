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

/** Plays a clip, stopping whatever was playing. Resolves when it ends. */
/** Plays a clip. A pitch above 1 makes the voice higher and a little quicker. */
export async function play(bytes, pitch = 1) {
  const buffer = await context.decodeAudioData(bytes);
  hush();
  const source = context.createBufferSource();
  source.buffer = buffer;
  source.playbackRate.value = pitch;
  source.connect(context.destination);
  playing = source;
  source.start();
  await new Promise((done) => (source.onended = done));
}

export function hush() {
  try {
    playing?.stop();
  } catch {
    // It had already ended.
  }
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
