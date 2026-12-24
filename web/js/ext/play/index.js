// Games on the map: a daily challenge that is the same for everyone, Where is it? (pin a place on a map without names),
// Mystery city (pin the city its real numbers describe) and Head to head (which city is bigger, richer, farther north;
// one miss ends it). They run as the app mode "play": names, layers and tooltips go (state.namesOff) and map clicks
// drop the player's pin. The rules are in questions.js, what is remembered in store.js, the drawing on the map in fx.js.
import { tr } from "../../i18n.js";
import { esc, compact, money } from "../../format.js";
import { icon } from "../../ui/icon.js";
import { REGION, REGION_TEXT } from "../../region.js";
import { copyText } from "../../app/share.js";
import { makeDeck, METRICS, mark } from "./questions.js";
import { saved, save, today, dailyDone, dayStreak, recordDaily, best, recordBest, atlas, collect, rankOf } from "./store.js";
import { play as sound, toggleSound } from "./sound.js";
import { makeFx } from "./fx.js";

const MODE = "play";
const SIDES = [{ letter: "A", color: "#3f7fc4" }, { letter: "B", color: "#c2553d" }];
const GAMES = {
  daily: { icon: "play", name: tr("오늘의 도전", "Daily challenge"), about: tr("다섯 문제. 오늘은 모두가 같은 문제를 풉니다.", "Five rounds, the same for everyone today.") },
  pin: { icon: "w-landmark", name: tr("어디일까?", "Where is it?"), about: tr("이름이 사라진 지도에서 도시와 땅을 찾으세요.", "Find cities and lands on a map without names.") },
  mystery: { icon: "help", name: tr("수수께끼 도시", "Mystery city"), about: tr("실제 숫자로 된 단서만 보고 도시를 찾으세요.", "Find the city from its real numbers alone.") },
  duel: { icon: "d-encampment", name: tr("맞대결", "Head to head"), about: tr("두 도시 중 어느 쪽? 한 번 틀리면 끝.", "Which of two cities? One miss ends it.") },
};
const STREAK_POINTS = 500;
const KIND_EMOJI = { city: "📍", area: "🗺️", mystery: "🕵️", duel: "⚔️" };
const num = (n) => Math.round(n).toLocaleString("en-US");
const points = (n) => tr(`${num(n)}점`, `${num(n)} pts`);

function loadCss() {
  if (document.getElementById("play-css")) return;
  const l = document.createElement("link");
  l.id = "play-css";
  l.rel = "stylesheet";
  l.href = new URL("../../../css/play.css", import.meta.url).href;
  document.head.appendChild(l);
}

export function install(app) {
  loadCss();
  const { w, state, cam } = app;
  const fx = makeFx(app);
  const root = document.createElement("div");
  root.id = "play";
  root.hidden = true;
  document.body.appendChild(root);

  let deck = null;
  const getDeck = () => (deck ??= makeDeck(app.data, w, () => app.data.wonders?.wonders));
  const seen = new Set(); // places asked since the page opened, so another game brings new ones
  let recent = []; // the last duellists, for the same reason
  // The game being played: {game, rounds, i, score, log: [{kind, points, max}], phase: "ask" | "shown", pin, replay}; null in the menu.
  let S = null;
  let before = null; // the lens and resource switch to put back afterwards
  let timer = 0;

  const btn = app.ui.addTopButton({
    id: "btn-play", icon: "play", label: tr("게임", "Play"), title: tr("게임: 지도에서 겨루기 (P)", "Play: games on the map (P)"),
    onClick: () => app.setMode(app.mode === MODE ? null : MODE),
  });
  const refreshButton = () => {
    btn?.classList.toggle("todo", !dailyDone(REGION));
    btn?.classList.toggle("active", app.mode === MODE);
  };
  refreshButton();

  // --- camera -----------------------------------------------------------------------------------------------------
  const land = (() => {
    const b = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
    w.raw.owner.forEach((s, i) => { if (s >= 0) grow(b, w.grid.cx(i), w.grid.cy(i)); });
    return b;
  })();
  function grow(b, x, y) {
    b.x0 = Math.min(b.x0, x); b.y0 = Math.min(b.y0, y); b.x1 = Math.max(b.x1, x); b.y1 = Math.max(b.y1, y);
  }
  /** Show a box of the map in the part of the screen the card leaves free, never closer than 4 × the whole-map view:
   *  the coastline around an answer is what tells the player where it was. */
  function frame(b, pad = 0) {
    const below = Math.min(innerHeight * 0.55, root.firstElementChild?.getBoundingClientRect().bottom ?? 0) + 16;
    const whole = Math.min(innerWidth / (land.x1 - land.x0), (innerHeight - below) / (land.y1 - land.y0));
    const { y0 } = app.visibleArea(), side = app.isMobile() ? 8 : 40;
    app.fitBounds(b.x0 - pad, b.y0 - pad, b.x1 + pad, b.y1 + pad, { padTop: Math.max(24, below - y0), padLeft: side, padRight: side, maxScale: whole * 4 });
  }
  let landView = null; // where frameLand() sent the camera
  function frameLand() {
    frame(land, w.grid.R);
    const f = cam.flight;
    landView = f ? { x: f.x1, y: f.y1, s: f.s1 } : { x: cam.x, y: cam.y, s: cam.scale };
  }
  const atLandView = () => {
    const x = cam.flight?.x1 ?? cam.x, y = cam.flight?.y1 ?? cam.y, s = cam.flight?.s1 ?? cam.scale;
    return landView && Math.abs(s / landView.s - 1) < 0.01 && Math.hypot(x - landView.x, y - landView.y) * s < 4;
  };
  function framePoints(list) {
    const b = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
    for (const p of list) grow(b, p.x, p.y);
    frame(b, Math.max(w.grid.R * 4, (b.x1 - b.x0 + b.y1 - b.y0) * 0.12));
  }

  // --- pieces of the cards ------------------------------------------------------------------------------------------
  function show(html, cls = "", enter = true) {
    root.innerHTML = `<div class="pl-card panel ${cls}${enter ? " enter" : ""}">${html}</div>`;
  }
  const focusMain = () => root.querySelector(".pl-main:not([disabled])")?.focus({ preventScroll: true });
  function countUp(el, to) {
    if (!el) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = num(to); return; }
    const t0 = performance.now();
    const step = (now) => {
      const t = Math.min(1, (now - t0) / 650);
      el.textContent = num(to * (1 - (1 - t) ** 3));
      if (t < 1 && el.isConnected) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  const closeBtn = (label) => `<button type="button" class="icon-btn pl-close" data-do="back" aria-label="${label}" title="${label} (Esc)">${icon("close", "✕", { size: 12 })}</button>`;
  function rankRow() {
    const r = rankOf(saved.xp), days = dayStreak(), found = atlas(REGION).length;
    return `<div class="pl-rank"><span class="pl-medal" aria-hidden="true">${r.level}</span>
      <div class="pl-rank-txt"><b>${esc(r.name)}</b><span class="pl-bar"><i style="width:${(r.share * 100).toFixed(1)}%"></i></span>
        <small>${points(saved.xp)}${r.next ? tr(` · ${esc(r.next)}까지 ${num(r.to - saved.xp)}점`, ` · ${num(r.to - saved.xp)} to ${esc(r.next)}`) : ""}</small></div>
      <div class="pl-tally"><span title="${tr("정확히 찾은 곳. 지도에 깃발로 서 있습니다.", "Places you have pinned exactly. They stand on the map as flags.")}"><b>${found}</b>${tr("찾은 곳", found === 1 ? "place found" : "places found")}</span>
        <span title="${tr("오늘의 도전을 이어 온 날", "Days in a row with a daily challenge")}"><b>${days}</b>${tr("일 연속", days === 1 ? "day in a row" : "days in a row")}</span></div></div>`;
  }

  function foundFlags() {
    const areaById = new Map(getDeck().areas.map((a) => [a.id, a]));
    return atlas(REGION).map((id) => app.cityById.get(id) || areaById.get(id)).filter(Boolean);
  }

  // --- menu ---------------------------------------------------------------------------------------------------------
  function menu() {
    clearTimeout(timer);
    S = null;
    app.setHighlight(null);
    const done = dailyDone(REGION);
    const card = (id, extra) => `<button type="button" class="pl-game${id === "daily" ? " pl-daily pl-main" : ""}" data-game="${id}">
      <span class="pl-ic">${icon(GAMES[id].icon, "•", { size: id === "daily" ? 26 : 22 })}</span>
      <span class="pl-gt"><b>${GAMES[id].name}</b><small>${GAMES[id].about}</small>${extra ? `<em>${extra}</em>` : ""}</span></button>`;
    const bestLine = (id) => (best(REGION, id) ? tr(`최고 ${id === "duel" ? `${best(REGION, id)}연승` : points(best(REGION, id))}`, `Best: ${id === "duel" ? `${best(REGION, id)} in a row` : points(best(REGION, id))}`) : "");
    show(`${closeBtn(tr("게임 닫기", "Close the games"))}
      <div class="pl-kicker">${esc(REGION_TEXT.name)}</div><h2>${tr("지도에서 겨루기", "Play the map")}</h2>
      ${rankRow()}
      ${card("daily", done ? tr(`오늘 기록 ${num(done.score)} / ${num(done.max)} ${done.marks}`, `Today: ${num(done.score)} / ${num(done.max)} ${done.marks}`) : "")}
      <div class="pl-grid">${["pin", "mystery", "duel"].map((id) => card(id, bestLine(id))).join("")}</div>
      <div class="pl-foot"><button type="button" class="pl-link" data-do="sound">${soundLabel()}</button>
        <span>${tr("문제와 숫자는 모두 이 지도의 실제 데이터입니다.", "Every question comes from this map's real data.")}</span></div>`, "pl-menu");
    root.firstElementChild.setAttribute("role", "dialog");
    root.firstElementChild.setAttribute("aria-label", tr("게임 고르기", "Choose a game"));
    fx.clear(foundFlags());
    focusMain();
    app.home();
    app.hash.soon();
  }
  const soundLabel = () => (saved.sound ? tr("소리 켜짐", "Sound on") : tr("소리 꺼짐", "Sound off"));

  // --- a game ---------------------------------------------------------------------------------------------------------
  const duelLevel = (n) => (n < 3 ? 0 : n < 8 ? 1 : 2);
  function nextDuel(n) {
    const used = new Set(recent);
    const q = getDeck().duelRound(duelLevel(n), Math.random, used);
    recent = [...recent, ...q.pair.map((c) => c.id)].slice(-16);
    return { ...q, max: STREAK_POINTS }; // a streak goes fast: each win is worth less than a round elsewhere
  }
  async function start(game) {
    clearTimeout(timer);
    const mine = (S = { game, rounds: [], i: 0, score: 0, log: [], phase: "load", pin: null, date: today(), replay: game === "daily" && !!dailyDone(REGION) });
    await app.loadData("wonders"); // for the heritage clues
    if (S !== mine || app.mode !== MODE) return;
    const d = getDeck();
    S.rounds = game === "daily" ? d.daily(REGION, S.date) : game === "pin" ? d.pinGame(Math.random, seen) : game === "mystery" ? d.mysteryGame(Math.random, seen) : [nextDuel(0)];
    app.hash.soon();
    ask();
  }

  function head() {
    const last = S.game === "duel";
    const dots = last ? tr(`${S.i}연승`, `${S.i} in a row`)
      : S.rounds.map((_, k) => `<i class="${k < S.i ? "past" : k === S.i ? "now" : ""}"></i>`).join("");
    return `<div class="pl-top"><span class="pl-kicker">${GAMES[S.game].name}</span>
      <span class="pl-dots"${last ? "" : ` role="img" aria-label="${tr(`${S.rounds.length}문제 중 ${S.i + 1}번째`, `Round ${S.i + 1} of ${S.rounds.length}`)}"`}>${dots}</span>
      ${last ? "" : `<span class="pl-score">${points(S.score)}</span>`}${closeBtn(tr("그만두기", "Quit this game"))}</div>`;
  }

  function ask() {
    const q = S.rounds[S.i];
    S.phase = "ask";
    S.pin = null;
    fx.clear();
    app.setHighlight(null);
    if (q.kind === "duel") {
      const m = METRICS[q.metric];
      show(`${head()}<div class="pl-ask"><h2 class="pl-q">${m.ask}</h2></div>
        <div class="pl-duel">${q.pair.map((c, k) => `<button type="button" class="pl-side" data-pick="${k}" style="--side:${SIDES[k].color}">
          <span class="pl-letter">${SIDES[k].letter}</span><span><b>${esc(c.name)}</b><small>${esc(q.subs[k])}</small></span><kbd>${k + 1}</kbd></button>`).join("")}</div>`, "pl-round");
      if (m.hidden) frameLand();
      else {
        framePoints(q.pair);
        fx.marks(q.pair.map((c, k) => ({ x: c.x, y: c.y, ...SIDES[k], label: c.name })));
      }
      return;
    }
    renderPin(q);
    frameLand();
  }
  function renderPin(q, fresh = false) {
    const mystery = q.kind === "mystery";
    const more = mystery && q.shown < q.clues.length;
    const worth = getDeck().worthNow(q);
    show(`${head()}
      ${mystery ? `<div class="pl-ask"><small>${tr("어느 도시일까요?", "Which city is this?")}</small></div>
        <ul class="pl-clues">${q.clues.slice(0, q.shown).map((c, k) => `<li${fresh && k === q.shown - 1 ? ' class="new"' : ""}>${esc(c)}</li>`).join("")}</ul>`
        : `<div class="pl-ask"><small>${tr("지도에서 찾으세요", "Find it on the map")}</small><h2>${esc(q.name)}</h2>${q.sub ? `<small>${esc(q.sub)}</small>` : ""}</div>`}
      <div class="pl-act"><button type="button" class="pl-link" data-do="skip">${tr("모르겠어요", "Show me")}</button>
        ${more ? `<button type="button" class="pl-link" data-do="clue">${tr("단서 더 보기", "Another clue")}</button>` : ""}
        ${mystery ? `<span class="pl-worth">${tr(`지금 맞히면 ${points(worth)}`, `Worth ${points(worth)} now`)}</span>` : ""}
        <button type="button" class="btn pl-main" data-do="lock"${S.pin ? "" : " disabled"}>${S.pin ? tr("여기로 결정", "Lock it in") : tr("지도를 누르세요", "Click the map")}</button></div>`, "pl-round", !fresh);
  }

  function placePin(x, y, cell) {
    S.pin = { x, y, cell };
    fx.guess(S.pin);
    sound("pin");
    const b = root.querySelector('[data-do="lock"]');
    b.disabled = false;
    b.textContent = tr("여기로 결정", "Lock it in");
    focusMain();
  }

  function score(q, got) {
    S.log.push({ kind: q.kind, points: got.points, max: q.max });
    S.score += got.points;
    if (S.replay) return;
    saved.xp += got.points;
    if (got.exact && q.kind !== "duel" && S.pin) got.isNew = collect(REGION, q.target.id);
    save();
  }
  const cheer = (share) => sound(share >= 0.8 ? "great" : share >= 0.4 ? "good" : "miss");

  function lock() {
    if (S.phase !== "ask") return;
    const q = S.rounds[S.i], t = q.target, area = q.kind === "area";
    const got = S.pin ? getDeck().judgePin(q, S.pin) : { points: 0, km: null, exact: false, near: { x: t.x, y: t.y } };
    S.phase = "shown";
    score(q, got);
    const at = area && got.exact ? t : got.near;
    if (area) app.setHighlight({ cells: new Set(t.cells) });
    framePoints([at, ...(S.pin ? [S.pin] : []), ...(area ? t.cells.map((i) => ({ x: w.grid.cx(i), y: w.grid.cy(i) })) : [])]);
    const wait = fx.answer({ x: at.x, y: at.y, label: q.name, sub: q.sub, line: !(area && got.exact) });
    const mine = S;
    root.querySelectorAll("button:not(.pl-close)").forEach((b) => { b.disabled = true; });
    timer = setTimeout(() => {
      if (S !== mine) return;
      cheer(got.points / q.max);
      if (got.points >= 0.8 * q.max) fx.confetti(at);
      renderShown(q, got);
    }, wait);
  }

  function renderShown(q, got) {
    const t = q.target, share = got.points / q.max;
    const far = !S.pin ? tr("다음에는 맞힐 수 있을 거예요", "Now you know")
      : got.exact ? tr("정확합니다!", "Bullseye!")
        : q.kind === "area" ? tr(`경계에서 ${num(got.km)} km`, `${num(got.km)} km from its border`)
          : tr(`${num(got.km)} km 떨어졌습니다`, `${num(got.km)} km away`);
    const word = got.exact || !S.pin ? "" : share >= 0.8 ? tr("아주 가까워요.", "So close.") : share >= 0.4 ? tr("방향은 맞았어요.", "The right part of the map.") : tr("꽤 멀어요.", "A long way off.");
    const facts = q.kind === "area" ? "" : tr(`인구 ${compact(t.population)} · GDP ${money(t.gdp)}`, `${compact(t.population)} people · GDP ${money(t.gdp)}`);
    show(`${head()}<div class="pl-ask" role="status"><small>${esc(q.name)}${q.sub ? `, ${esc(q.sub)}` : ""}${facts ? ` · ${facts}` : ""}</small>
        <h2>${far}</h2>${word ? `<small>${word}</small>` : ""}${got.isNew ? `<small class="pl-new">${tr("새로 찾은 곳: 지도에 깃발을 세웠습니다.", "New place found: its flag now stands on your map.")}</small>` : ""}</div>
      <div class="pl-act"><span class="pl-got ${share >= 0.8 ? "great" : share >= 0.4 ? "good" : "low"}">+<b>0</b></span>${nextBtn()}</div>`, "pl-round");
    countUp(root.querySelector(".pl-got b"), got.points);
    focusMain();
  }
  const isLast = () => S.game !== "duel" && S.i >= S.rounds.length - 1;
  const nextBtn = (over = isLast()) => `<button type="button" class="btn pl-main" data-do="next">${over ? tr("결과 보기", "See your result") : tr("다음", "Next")}</button>`;

  function choose(k) {
    if (!S || S.phase !== "ask" || S.rounds[S.i].kind !== "duel") return;
    const q = S.rounds[S.i], m = METRICS[q.metric], got = getDeck().judgeDuel(q, k);
    S.phase = "shown";
    score(q, got);
    const v = q.pair.map(m.value);
    // Bars compare amounts; a latitude has no length to compare.
    const top = Math.max(...v);
    const over = S.game === "duel" ? !got.exact : isLast();
    show(`${head()}<div class="pl-ask" role="status"><small>${m.ask}</small><h2>${got.exact ? tr("맞았습니다!", "Right!") : tr("아쉬워요", "Not this time")}</h2></div>
      <div class="pl-duel shown">${q.pair.map((c, i) => `<div class="pl-side${i === q.answer ? " won" : ""}${i === k ? " mine" : ""}" style="--side:${SIDES[i].color}">
        <span class="pl-letter">${SIDES[i].letter}</span><span><b>${esc(c.name)}</b><small>${esc(q.subs[i])}</small>
        ${m.diff ? "" : `<span class="pl-bar"><i style="width:${((100 * v[i]) / top).toFixed(1)}%"></i></span>`}</span><strong>${m.show(v[i])}</strong></div>`).join("")}</div>
      <div class="pl-act"><span class="pl-src">${m.source}</span>${S.game === "duel" ? "" : `<span class="pl-got ${got.exact ? "great" : "low"}">+<b>0</b></span>`}${nextBtn(over)}</div>`, "pl-round");
    countUp(root.querySelector(".pl-got b"), got.points);
    framePoints(q.pair);
    fx.marks(q.pair.map((c, i) => ({ x: c.x, y: c.y, ...SIDES[i], label: c.name, sub: m.show(v[i]), won: i === q.answer })));
    sound(got.exact ? "great" : "miss");
    if (got.exact) fx.confetti(q.pair[q.answer], 36);
    S.over = over;
    focusMain();
  }

  function next() {
    if (S.phase !== "shown") return;
    if (S.game === "duel" ? S.over : isLast()) return finish();
    S.i++;
    if (S.game === "duel") S.rounds.push(nextDuel(S.i));
    ask();
  }

  // --- the end of a game ------------------------------------------------------------------------------------------------
  function finish() {
    const duel = S.game === "duel";
    const max = S.log.reduce((s, r) => s + r.max, 0);
    const marks = S.log.map((r) => mark(r.points, r.max)).join("");
    S.phase = "done";
    const result = duel ? S.i : S.score;
    const before = rankOf(saved.xp - (S.replay ? 0 : S.score)), after = rankOf(saved.xp);
    const first = S.game === "daily" && recordDaily(REGION, { score: S.score, max, marks });
    const record = S.game !== "daily" && result > 0 && recordBest(REGION, S.game, result);
    const notes = [
      first && dayStreak() > 1 ? tr(`${dayStreak()}일 연속으로 도전했습니다.`, `${dayStreak()} days in a row.`) : "",
      S.replay ? tr("연습이었습니다: 오늘 기록은 처음 푼 점수로 남습니다.", "That was practice: today's score stays the one from your first try.") : "",
      record ? tr("새 최고 기록!", "A new best!") : "",
      after.level > before.level ? tr(`계급이 올랐습니다: ${after.name}`, `You are now a ${after.name}`) : "",
    ].filter(Boolean);
    S.share = [
      `eastciv · ${GAMES[S.game].name} · ${REGION_TEXT.name}${S.game === "daily" ? ` · ${S.date}` : ""}`,
      duel ? tr(`${S.i}연승`, `${S.i} in a row`) : `${S.log.map((r) => KIND_EMOJI[r.kind] + mark(r.points, r.max)).join(" ")}\n${num(S.score)} / ${num(max)}`,
      link(),
    ].filter(Boolean).join("\n");
    fx.clear(foundFlags());
    app.setHighlight(null);
    show(`${closeBtn(tr("게임 목록으로", "Back to the games"))}<div class="pl-kicker">${GAMES[S.game].name}${S.game === "daily" ? ` · ${S.date}` : ""}</div>
      <div class="pl-total" role="status"><b>${num(result)}</b><span>${duel ? tr("연승", "in a row") : `/ ${num(max)}`}</span></div>
      ${duel ? "" : `<div class="pl-marks">${S.log.map((r) => `<span title="${points(r.points)}">${KIND_EMOJI[r.kind]}<i>${mark(r.points, r.max)}</i><small>${num(r.points)}</small></span>`).join("")}</div>`}
      ${notes.map((n) => `<p class="pl-note">${esc(n)}</p>`).join("")}
      ${rankRow()}
      <div class="pl-act"><button type="button" class="pl-link" data-do="back">${tr("다른 게임", "Other games")}</button>
        <button type="button" class="btn" data-do="share">${icon("share", "🔗", { size: 14 })}${tr("결과 복사", "Copy result")}</button>
        <button type="button" class="btn pl-main" data-do="again">${tr("한 판 더", "Play again")}</button></div>`, "pl-menu pl-done");
    countUp(root.querySelector(".pl-total b"), result);
    sound(result > 0 ? "finish" : "miss");
    refreshButton();
    focusMain();
    app.home();
  }
  // The address goes with a shared result only where it opens this page for someone else (not a local server, nor the
  // frame a host shows the page in).
  function link() {
    if (window.top !== window || location.protocol !== "https:") return "";
    return `${location.origin}${location.pathname}#play=${S.game}`;
  }

  // --- input ------------------------------------------------------------------------------------------------------------
  const actions = {
    back: () => (S ? menu() : app.setMode(null)),
    lock,
    skip: () => { S.pin = null; fx.clear(); lock(); },
    clue() {
      const q = S.rounds[S.i];
      if (S.phase !== "ask" || q.kind !== "mystery" || q.shown >= q.clues.length) return;
      q.shown++;
      sound("clue");
      renderPin(q, true);
      if (atLandView()) frameLand(); // the card grew: slide the map clear of it, unless the player has moved in somewhere
      (root.querySelector('[data-do="clue"]') || root.querySelector(".pl-main")).focus({ preventScroll: true });
    },
    next,
    again: () => start(S.game),
    sound(b) { toggleSound(); b.textContent = soundLabel(); },
    async share(b) {
      const ok = await copyText(S.share);
      app.ui.toast(ok ? tr("결과를 복사했습니다. 친구에게 붙여 넣어 보세요.", "Result copied. Paste it to a friend.") : tr("복사하지 못했습니다", "Could not copy"));
      b.focus({ preventScroll: true });
    },
  };
  root.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.game) start(b.dataset.game);
    else if (b.dataset.pick) choose(+b.dataset.pick);
    else actions[b.dataset.do]?.(b);
  });
  app.on("mapclick", (ev) => {
    if (app.mode !== MODE) return false;
    if (S?.phase === "ask" && S.rounds[S.i].kind !== "duel" && ev.cell >= 0) placePin(...cam.toWorld(ev.x, ev.y), ev.cell);
    return true;
  });
  window.addEventListener("keydown", (e) => {
    if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || app.help.isOpen || app.pedia.isOpen) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName)) return;
    const k = e.key.toLowerCase();
    if (k === "p") app.setMode(app.mode === MODE ? null : MODE);
    else if (app.mode === MODE && (k === "1" || k === "2")) choose(+k - 1);
    else if (app.mode === MODE && k === "c" && S?.phase === "ask") actions.clue();
  });

  // --- mode and link ------------------------------------------------------------------------------------------------------
  app.registerMode(MODE, {
    enter({ game } = {}) {
      app.clearSelection();
      before = { lens: state.lens, resources: state.showResources };
      app.setLens(null);
      state.showResources = false;
      state.namesOff = true;
      state.hoverCell = -1;
      document.body.classList.add("playing");
      root.hidden = false;
      refreshButton();
      if (GAMES[game]) start(game);
      else menu();
    },
    exit() {
      clearTimeout(timer);
      S = null;
      state.namesOff = false;
      document.body.classList.remove("playing");
      root.hidden = true;
      root.innerHTML = "";
      fx.clear();
      app.setHighlight(null);
      state.showResources = before.resources;
      app.setLens(before.lens);
      btn?.classList.remove("active");
    },
    onEscape() {
      if (!S) return false;
      menu();
      return true;
    },
  });
  app.on("mode", ({ name, prev }) => { if (prev === MODE && !name) app.home(); });
  // #play=menu, #play=daily …: Back leaves a game for the menu, and a shared link opens the same game.
  app.hash.register("play", {
    get: () => (app.mode === MODE ? S?.game || "menu" : null),
    set(v) {
      if (v == null) { if (app.mode === MODE) app.setMode(null); return; }
      const game = GAMES[v] ? v : null;
      if (app.mode !== MODE) app.setMode(MODE, { game });
      else if ((S?.game || null) !== game) game ? start(game) : menu();
    },
  });
}
