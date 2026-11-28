// Keyboard & mouse cheat-sheet.
import { icon } from "../ui/icon.js";

const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
const MOD = isMac ? "⌘" : "Ctrl";

const ROWS = [
  ["이동", [
    [["끌기", "←↑→↓", "WASD"], "지도 이동"],
    [["휠", "+", "–"], "확대·축소"],
    [["더블클릭"], "그곳을 확대"],
    [["두 손가락"], "오므려 확대, 끌어서 이동 (터치)"],
    [["미니맵"], "누르거나 끌어서 이동"],
  ]],
  ["탐색", [
    [["도시 클릭"], "도시 화면 열기"],
    [["땅 클릭"], "그 성·도 열기"],
    [["지역 이름"], "왼쪽 위: 다른 지도 (세계·동북아·동남아·남아시아·유럽·중동·아프리카·미국 원작)"],
    [["/", `${MOD} K`], "도시와 지역 검색"],
    [["L", "Shift L"], "다음 / 이전 렌즈"],
    [["범례"], "눈금 위에 올리거나 끌어 그 구간만 보기"],
    [["R"], "자원 보이기/숨기기"],
  ]],
  ["패널", [
    [["?"], "이 도움말"],
    [["Esc"], "도움말, 검색, 연감, 패널 차례로 닫기"],
  ]],
];

export function initHelp() {
  const modal = document.getElementById("help");
  if (!modal) return { open() {}, close() {}, get isOpen() { return false; } };
  const card = modal.querySelector(".help-card");
  let restore = null;
  card.innerHTML = `
    <button class="icon-btn help-close" data-close aria-label="도움말 닫기">${icon("close", "✕", { size: 13 })}</button>
    <h2 id="help-title">${icon("help", "?", { size: 22 })}<span>조작법</span></h2>
    <div class="help-cols">${ROWS.map(([title, rows]) => `
      <section><h3>${title}</h3>${rows.map(([keys, what]) => `
        <div class="help-row"><span class="keys">${keys.map((k) => `<kbd>${k}</kbd>`).join("")}</span><span>${what}</span></div>`).join("")}
      </section>`).join("")}</div>
    <p class="help-foot">모든 숫자는 공개 데이터로 거슬러 올라갑니다: 출처는 <b>연감</b>에 있습니다.
      주소창의 링크는 언제나 지금 이 화면(지도, 렌즈, 선택, 시점)을 다시 엽니다.
      화면 코드는 Andrej Karpathy의 <a href="https://karpathy.ai/usaciv" target="_blank" rel="noopener">usaciv</a>를 바탕으로 하며, MIT 라이선스(Copyright © 2026 Andrej Karpathy)를 따릅니다. 소스: <a href="https://github.com/ayggdrasil/eastciv" target="_blank" rel="noopener">github.com/ayggdrasil/eastciv</a>.</p>`;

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
