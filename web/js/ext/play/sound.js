// A few short tones made on the spot (no audio files). They only ever follow a click, so browsers allow them.
import { saved, save } from "./store.js";

let ac = null;
function tone(freq, at, len, { type = "triangle", to = freq, gain = 0.09 } = {}) {
  const t = ac.currentTime + at;
  const osc = ac.createOscillator(), g = ac.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  osc.frequency.exponentialRampToValueAtTime(to, t + len);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(gain, t + 0.012);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  osc.connect(g).connect(ac.destination);
  osc.start(t);
  osc.stop(t + len + 0.02);
}

const TUNES = {
  pin: () => tone(420, 0, 0.09, { to: 170, gain: 0.12 }),
  clue: () => { tone(520, 0, 0.1); tone(660, 0.08, 0.14); },
  great: () => [523, 659, 784, 1047].forEach((f, k) => tone(f, k * 0.075, 0.24)),
  good: () => [523, 659].forEach((f, k) => tone(f, k * 0.09, 0.2)),
  miss: () => { tone(220, 0, 0.2, { to: 150 }); tone(165, 0.14, 0.32, { to: 104 }); },
  finish: () => [392, 523, 659, 784, 1047, 1319].forEach((f, k) => tone(f, k * 0.09, 0.4, { gain: 0.07 })),
};

export function play(name) {
  if (!saved.sound) return;
  try {
    ac ??= new AudioContext();
    if (ac.state === "suspended") ac.resume();
    TUNES[name]();
  } catch { /* no audio here: the games do not need it */ }
}
export function toggleSound() {
  saved.sound = !saved.sound;
  save();
  if (saved.sound) play("good");
  return saved.sound;
}
