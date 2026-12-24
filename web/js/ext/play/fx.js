// What the games draw over the map: the player's pin, the flight line to the answer, flags, A/B markers, confetti.
// One screen-space overlay; it asks for frames only while something moves, so a waiting map stays idle.

const SERIF = '"Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif';
const GOLD = "#ecd08e", INK = "#120d06";
const CONFETTI = ["#ecd08e", "#e06a4e", "#5fb0d8", "#8fd06a", "#c792e0"];
const LINE_MS = 850;
const calm = matchMedia("(prefers-reduced-motion: reduce)");

const clamp01 = (t) => Math.max(0, Math.min(1, t));
const easeOut = (t) => 1 - (1 - t) ** 3;
const easeInOut = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
const backOut = (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;
function bounce(t) {
  if (t < 0.5) return (t / 0.5) ** 2;
  if (t < 0.8) return 1 - 0.16 * (1 - ((t - 0.65) / 0.15) ** 2);
  return 1 - 0.04 * (1 - ((t - 0.9) / 0.1) ** 2);
}

function plate(ctx, x, y, text, sub = "") {
  ctx.font = `600 14px ${SERIF}`;
  const tw = ctx.measureText(text).width;
  ctx.font = `11px ${SERIF}`;
  const w = Math.max(tw, sub ? ctx.measureText(sub).width : 0) + 20, h = sub ? 38 : 24;
  const left = Math.max(6, Math.min(innerWidth - w - 6, x - w / 2)), top = y - h;
  ctx.beginPath();
  ctx.roundRect(left, top, w, h, 5);
  ctx.fillStyle = "rgba(16,25,35,.94)";
  ctx.fill();
  ctx.strokeStyle = GOLD;
  ctx.lineWidth = 1.2;
  ctx.stroke();
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = "#f8f0d8";
  ctx.font = `600 14px ${SERIF}`;
  ctx.fillText(text, left + w / 2, top + 12.5);
  if (sub) {
    ctx.fillStyle = "#b9ab88";
    ctx.font = `11px ${SERIF}`;
    ctx.fillText(sub, left + w / 2, top + 28);
  }
}

function pin(ctx, x, y, color, lift = 0) {
  ctx.fillStyle = `rgba(0,0,0,${0.35 * (1 - clamp01(lift / 90))})`;
  ctx.beginPath();
  ctx.ellipse(x, y, 7, 2.6, 0, 0, Math.PI * 2);
  ctx.fill();
  const py = y - lift;
  ctx.beginPath();
  ctx.moveTo(x, py);
  ctx.bezierCurveTo(x - 3, py - 9, x - 11, py - 14, x - 11, py - 23);
  ctx.arc(x, py - 23, 11, Math.PI, 0);
  ctx.bezierCurveTo(x + 11, py - 14, x + 3, py - 9, x, py);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x, py - 23, 4.2, 0, Math.PI * 2);
  ctx.fillStyle = "#f8f0d8";
  ctx.fill();
}

function flag(ctx, x, y, k = 1, size = 1) {
  const h = 30 * size * k;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 4 * size;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x, y - h);
  ctx.stroke();
  ctx.strokeStyle = "#f8f0d8";
  ctx.lineWidth = 2 * size;
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x + size, y - h);
  ctx.lineTo(x + 19 * size * k, y - h + 6.5 * size);
  ctx.lineTo(x + size, y - h + 13 * size);
  ctx.closePath();
  ctx.fillStyle = "#d8a63c";
  ctx.fill();
  ctx.lineWidth = 1.2 * size;
  ctx.strokeStyle = INK;
  ctx.stroke();
}

export function makeFx(app) {
  let scene = { guess: null, answer: null, marks: [], flags: [] };
  let bits = []; // confetti

  function draw(ctx, cam) {
    const now = performance.now();
    const still = calm.matches;
    const at = (p) => cam.toScreen(p.x, p.y);
    let moving = false;
    const phase = (t0, ms) => {
      const t = still ? 1 : clamp01((now - t0) / ms);
      if (t < 1) moving = true;
      return t;
    };

    for (const f of scene.flags) {
      const [x, y] = at(f);
      if (x > -20 && x < cam.w + 20 && y > 0 && y < cam.h + 40) flag(ctx, x, y, 1, 0.62);
    }

    const { guess, answer } = scene;
    if (guess && answer) {
      const [x0, y0] = at(guess), [x1, y1] = at(answer);
      const t = easeInOut(phase(answer.t0, LINE_MS));
      const d = Math.hypot(x1 - x0, y1 - y0);
      if (d > 14 && answer.line !== false) {
        // A shallow arc, drawn as far as the flight has come.
        const cx = (x0 + x1) / 2 - ((y1 - y0) / d) * d * 0.14 * (x1 >= x0 ? -1 : 1), cy = (y0 + y1) / 2 - Math.abs(x1 - x0) * 0.14;
        ctx.beginPath();
        for (let k = 0; k <= 48; k++) {
          const u = (k / 48) * t, v = 1 - u;
          const x = v * v * x0 + 2 * v * u * cx + u * u * x1, y = v * v * y0 + 2 * v * u * cy + u * u * y1;
          if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y);
        }
        ctx.lineCap = "round";
        ctx.strokeStyle = "rgba(18,13,6,.75)";
        ctx.lineWidth = 5;
        ctx.stroke();
        ctx.setLineDash([9, 7]);
        ctx.strokeStyle = GOLD;
        ctx.lineWidth = 2.4;
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
    if (guess) {
      const [x, y] = at(guess);
      const t = phase(guess.t0, 460);
      if (t > 0.45 && t < 1) {
        const r = easeOut((t - 0.45) / 0.55);
        ctx.beginPath();
        ctx.ellipse(x, y, 5 + 26 * r, 2 + 11 * r, 0, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(236,208,142,${0.9 * (1 - r)})`;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      pin(ctx, x, y, "#d2482f", 90 * (1 - bounce(t)));
    }
    if (answer) {
      const [x, y] = at(answer);
      const t = still ? 1 : clamp01((now - answer.t0 - (guess ? LINE_MS : 0)) / 320);
      if (t < 1) moving = true;
      if (t > 0) {
        const k = backOut(t);
        flag(ctx, x, y, k, 1.1);
        if (t > 0.6) plate(ctx, x, y - 40, answer.label, answer.sub);
      }
    }
    for (const m of scene.marks) {
      const [x, y] = at(m);
      const k = backOut(phase(m.t0, 340));
      ctx.beginPath();
      ctx.arc(x, y, Math.max(0, 13 * k), 0, Math.PI * 2);
      ctx.fillStyle = m.color;
      ctx.fill();
      ctx.strokeStyle = m.won ? "#fff3c8" : INK;
      ctx.lineWidth = m.won ? 3 : 2;
      ctx.stroke();
      ctx.fillStyle = "#fff";
      ctx.font = `700 ${Math.max(1, Math.round(14 * k))}px ${SERIF}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(m.letter, x, y + 0.5);
      if (k > 0.8) plate(ctx, x, y - 19, m.label, m.sub);
    }

    if (bits.length) {
      bits = bits.filter((b) => now - b.t0 < b.life);
      for (const b of bits) {
        const t = (now - b.t0) / 1000;
        const drag = (1 - Math.exp(-2.2 * t)) / 2.2;
        const x = b.x + b.vx * drag, y = b.y + b.vy * drag + 190 * t * t;
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(b.spin * t);
        ctx.globalAlpha = clamp01((b.life - (now - b.t0)) / 400);
        ctx.fillStyle = b.color;
        ctx.fillRect(-b.s / 2, (-b.s / 4) * Math.abs(Math.cos(b.spin * t * 1.7)) - 1, b.s, b.s / 2);
        ctx.restore();
      }
      if (bits.length) moving = true;
    }
    if (moving) app.requestDraw();
  }
  app.registerOverlay({ id: "play", z: 120, space: "screen", draw });

  const now = () => performance.now();
  return {
    clear(flags = []) { scene = { guess: null, answer: null, marks: [], flags }; bits = []; app.requestDraw(); },
    guess(p) { scene.guess = { ...p, t0: now() }; app.requestDraw(); },
    /** Fly to the answer and plant its flag. Returns the ms until it stands. */
    answer(p) { scene.answer = { ...p, t0: now() }; app.requestDraw(); return calm.matches || !scene.guess ? 0 : LINE_MS; },
    marks(list) { scene.marks = list.map((m, k) => ({ ...m, t0: now() + k * 110 })); app.requestDraw(); },
    confetti(p, n = 70) {
      if (calm.matches) return;
      const [x, y] = app.cam.toScreen(p.x, p.y);
      for (let k = 0; k < n; k++) {
        const a = -Math.PI / 2 + (Math.random() - 0.5) * 2.4, v = 240 + Math.random() * 520;
        bits.push({ x, y: y - 24, vx: Math.cos(a) * v, vy: Math.sin(a) * v, s: 6 + Math.random() * 6, spin: (Math.random() - 0.5) * 16,
          color: CONFETTI[k % CONFETTI.length], t0: now(), life: 1100 + Math.random() * 800 });
      }
      app.requestDraw();
    },
  };
}
