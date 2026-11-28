// The maps this site shows. Every eastciv region keeps its data in data/<id>/ (built by the pipeline with
// --region <id>); the US map is Andrej Karpathy's original usaciv, served unchanged from us/.
// Each region also has its own page (<id>.html, made by tools/region_pages.py: index.html with data-region set), and
// switching goes to that page: some hosts (claude.ai artifacts) refuse to reload a page, but open another one fine.
// `r` in the URL (#r=europe or ?r=europe) still picks the region on index.html, for old links.

export const REGIONS = [
  { id: "world", name: "세계", short: "세계", emblem: "🌐", countries: "세계 전체 한 장: UN 회원국과 대만·코소보·팔레스타인·서사하라, 큰 해외 영토 (육각형 50 km)" },
  { id: "neasia", name: "동북아시아", short: "동북아", emblem: "☯", countries: "한국 · 북한 · 중국 · 일본 · 러시아 · 몽골" },
  { id: "seasia", name: "동남아시아", short: "동남아", emblem: "✦", countries: "인도네시아 · 필리핀 · 베트남 · 태국 · 미얀마 · 말레이시아 · 캄보디아 · 라오스 · 싱가포르 · 동티모르 · 브루나이" },
  { id: "southasia", name: "남아시아", short: "남아시아", emblem: "✸", countries: "인도 · 파키스탄 · 방글라데시 · 아프가니스탄 · 네팔 · 스리랑카 · 부탄 · 몰디브" },
  { id: "europe", name: "유럽", short: "유럽", emblem: "✶", countries: "EU 27개국 · 영국 · 노르웨이 · 스위스 · 아이슬란드 · 우크라이나 · 벨라루스 · 몰도바 · 서발칸" },
  { id: "mideast", name: "중동", short: "중동", emblem: "☾", countries: "튀르키예 · 이란 · 이라크 · 사우디아라비아 · 이집트 · 이스라엘 · 팔레스타인 · 걸프 6국 · 캅카스 3국 등 19개국" },
  { id: "africa", name: "아프리카", short: "아프리카", emblem: "✺", countries: "나이지리아 · 에티오피아 · 이집트 · 민주콩고 · 남아공 · 케냐 등 54개국 + 서사하라" },
  { id: "us", name: "미국", short: "미국", emblem: "★", countries: "Andrej Karpathy의 원작 usaciv (영어)", href: "us/index.html", original: true },
];
export const DEFAULT_REGION = "world";

function readR(s) {
  return new URLSearchParams(String(s || "").replace(/^[#?]/, "")).get("r");
}

/** The eastciv region of this page (<html data-region>), else named in the URL (unknown or the US → the default). */
export function currentRegionId() {
  const id = document.documentElement.dataset.region || readR(location.hash) || readR(location.search) || DEFAULT_REGION;
  return REGIONS.some((r) => r.id === id && !r.href) ? id : DEFAULT_REGION;
}

/** The page that shows a region. */
export function regionPage(id) {
  const r = REGIONS.find((x) => x.id === id);
  return r?.href || `${id}.html`;
}

export const REGION = currentRegionId();
export const REGION_INFO = REGIONS.find((r) => r.id === REGION);

/** Go to another region's page (a plain navigation, never a reload). */
export function switchRegion(id) {
  if (!REGIONS.some((x) => x.id === id) || id === REGION) return;
  location.href = regionPage(id);
}

/** The region picker: a popover under the brand in the top bar. */
export function initRegionPicker(brandEl, popEl) {
  if (!brandEl || !popEl) return;
  const items = REGIONS.map((r) => `
    <button type="button" class="region-item${r.id === REGION ? " current" : ""}" data-region="${r.id}" role="menuitem"
      ${r.id === REGION ? 'aria-current="true"' : ""}>
      <span class="region-emblem" aria-hidden="true">${r.emblem}</span>
      <span class="region-txt"><b>${r.name}${r.original ? ' <em class="region-tag">원작</em>' : ""}</b><small>${r.countries}</small></span>
      ${r.href ? '<span class="region-ext" aria-hidden="true">↗</span>' : ""}
    </button>`).join("");
  popEl.innerHTML = `<div class="region-head">지도 고르기</div><div class="region-list" role="menu">${items}</div>
    <p class="region-foot">미국 지도는 Andrej Karpathy가 만든 원작(usaciv)을 그대로 실었습니다. 나머지는 같은 코드를 세계 전체와 지역마다 다시 돌린 것입니다. 지역 지도가 더 촘촘합니다(육각형 20~30 km).</p>`;
  const open = (on) => {
    popEl.hidden = !on;
    brandEl.setAttribute("aria-expanded", on ? "true" : "false");
    if (on) popEl.querySelector(".region-item.current, .region-item")?.focus();
  };
  brandEl.addEventListener("click", (e) => {
    e.stopPropagation();
    open(popEl.hidden);
  });
  popEl.addEventListener("click", (e) => {
    const b = e.target.closest("[data-region]");
    if (b) switchRegion(b.dataset.region);
  });
  document.addEventListener("click", (e) => {
    if (!popEl.hidden && !popEl.contains(e.target) && !brandEl.contains(e.target)) open(false);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !popEl.hidden) {
      open(false);
      brandEl.focus();
    }
  });
}

// Filled in once the region's data has loaded (main.js): country short names and the region's labels, for the
// panels and extensions that name countries.
export const COUNTRY_SHORT = {};
export const REGION_TEXT = { name: REGION_INFO.name, short: REGION_INFO.short, group: "여러 나라" };
export function setRegionData(world, nation) {
  for (const c of nation?.countries || []) COUNTRY_SHORT[c.iso3] = c.short;
  const r = world?.region || {};
  Object.assign(REGION_TEXT, { name: r.name || REGION_INFO.name, short: r.short || REGION_INFO.short, group: r.group || REGION_TEXT.group });
}
