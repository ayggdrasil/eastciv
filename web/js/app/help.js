// Keyboard & mouse cheat-sheet.
import { icon } from "../ui/icon.js";
import { tr, EN } from "../i18n.js";

const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
const MOD = isMac ? "⌘" : "Ctrl";

const ROWS = [
  [tr("이동", "Move"), [
    [[tr("끌기", "Drag"), "←↑→↓", "WASD"], tr("지도 이동", "Pan the map")],
    [[tr("휠", "Scroll"), "+", "–"], tr("확대·축소", "Zoom in and out")],
    [[tr("더블클릭", "Double-click")], tr("그곳을 확대", "Zoom in on a spot")],
    [[tr("두 손가락", "Two fingers")], tr("오므려 확대, 끌어서 이동 (터치)", "Pinch to zoom, drag to pan (touch)")],
    [[tr("미니맵", "Minimap")], tr("누르거나 끌어서 이동", "Click or drag to jump")],
  ]],
  [tr("탐색", "Explore"), [
    [[tr("도시 클릭", "Click city")], tr("도시 화면 열기", "Open the city screen")],
    [[tr("땅 클릭", "Click land")], tr("그 성·도 열기", "Open that province")],
    [[tr("지역 이름", "Region name")], tr("왼쪽 위: 다른 지도 (세계·동북아·동남아·남아시아·유럽·중동·아프리카·미국 원작)", "Top left: switch maps (World, Northeast Asia, Southeast Asia, South Asia, Europe, Middle East, Africa, the original U.S.)")],
    [["/", `${MOD} K`], tr("도시와 지역 검색", "Search cities and regions")],
    [["L", "Shift L"], tr("다음 / 이전 렌즈", "Next / previous lens")],
    [[tr("범례", "Legend")], tr("눈금 위에 올리거나 끌어 그 구간만 보기", "Hover or drag the scale to show only that range")],
    [["R"], tr("자원 보이기/숨기기", "Show or hide resources")],
    [["P"], tr("게임: 오늘의 도전, 어디일까?, 수수께끼 도시, 맞대결", "Play: Daily challenge, Where is it?, Mystery city, Head to head")],
  ]],
  [tr("패널", "Panels"), [
    [["?"], tr("이 도움말", "This help")],
    [["Esc"], tr("도움말, 검색, 연감, 패널 차례로 닫기", "Close help, search, Almanac, then the panel")],
  ]],
];

export function initHelp() {
  const modal = document.getElementById("help");
  if (!modal) return { open() {}, close() {}, get isOpen() { return false; } };
  const card = modal.querySelector(".help-card");
  let restore = null;
  card.innerHTML = `
    <button class="icon-btn help-close" data-close aria-label="${tr("도움말 닫기", "Close help")}">${icon("close", "✕", { size: 13 })}</button>
    <h2 id="help-title">${icon("help", "?", { size: 22 })}<span>${tr("조작법", "Controls")}</span></h2>
    <div class="help-cols">${ROWS.map(([title, rows]) => `
      <section><h3>${title}</h3>${rows.map(([keys, what]) => `
        <div class="help-row"><span class="keys">${keys.map((k) => `<kbd>${k}</kbd>`).join("")}</span><span>${what}</span></div>`).join("")}
      </section>`).join("")}</div>
    <p class="help-foot">${EN
      ? `Every number traces back to public data: open the <b>Almanac</b> for sources.
      The link in the address bar always reopens this exact view (map, lens, selection, camera).
      The screen code is based on Andrej Karpathy's <a href="https://karpathy.ai/usaciv" target="_blank" rel="noopener">usaciv</a> and follows its MIT license (Copyright © 2026 Andrej Karpathy). Source: <a href="https://github.com/ayggdrasil/eastciv" target="_blank" rel="noopener">github.com/ayggdrasil/eastciv</a>.`
      : `모든 숫자는 공개 데이터로 거슬러 올라갑니다: 출처는 <b>연감</b>에 있습니다.
      주소창의 링크는 언제나 지금 이 화면(지도, 렌즈, 선택, 시점)을 다시 엽니다.
      화면 코드는 Andrej Karpathy의 <a href="https://karpathy.ai/usaciv" target="_blank" rel="noopener">usaciv</a>를 바탕으로 하며, MIT 라이선스(Copyright © 2026 Andrej Karpathy)를 따릅니다. 소스: <a href="https://github.com/ayggdrasil/eastciv" target="_blank" rel="noopener">github.com/ayggdrasil/eastciv</a>.`}</p>`;

  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restore && document.contains(restore)) restore.focus();
    restore = null;
  };
  modal.addEventListener("click", (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  });
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    e.preventDefault(); // the only focusable control is the close button
    card.querySelector("[data-close]").focus();
  });

  return {
    open() {
      if (!modal.hidden) return;
      restore = document.activeElement;
      modal.hidden = false;
      card.querySelector("[data-close]").focus();
    },
    close,
    toggle() { modal.hidden ? this.open() : close(); },
    get isOpen() { return !modal.hidden; },
  };
}
