// The maps this site shows. Every eastciv region keeps its data in data/<id>/ (built by the pipeline with
// --region <id>); the US map is Andrej Karpathy's original usaciv, served unchanged from us/.
// Each region also has its own pages (<id>.html in English, <id>.ko.html in Korean, made by tools/region_pages.py from
// index.html with data-region and lang set), and switching goes to that page: some hosts (claude.ai artifacts) refuse to
// reload a page, but open another one fine. `r` in the URL (#r=europe or ?r=europe) still picks the region on index.html,
// for old links.

import { EN, tr, pageFor } from "./i18n.js";

const R = (id, emblem, ko, en, extra = {}) => ({ id, emblem, name: tr(ko[0], en[0]), short: tr(ko[1], en[1]), countries: tr(ko[2], en[2]), ...extra });
export const REGIONS = [
  R("world", "🌐", ["세계", "세계", "세계 전체 한 장: UN 회원국과 대만·코소보·팔레스타인·서사하라, 큰 해외 영토 (육각형 50 km)"],
    ["World", "World", "The whole world on one map: UN members, Taiwan, Kosovo, Palestine, Western Sahara and large overseas territories (50 km hexes)"]),
  R("neasia", "☯", ["동북아시아", "동북아", "한국 · 북한 · 중국 · 일본 · 러시아 · 몽골"],
    ["Northeast Asia", "NE Asia", "South Korea · North Korea · China · Japan · Russia · Mongolia"]),
  R("seasia", "✦", ["동남아시아", "동남아", "인도네시아 · 필리핀 · 베트남 · 태국 · 미얀마 · 말레이시아 · 캄보디아 · 라오스 · 싱가포르 · 동티모르 · 브루나이"],
    ["Southeast Asia", "SE Asia", "Indonesia · Philippines · Vietnam · Thailand · Myanmar · Malaysia · Cambodia · Laos · Singapore · Timor-Leste · Brunei"]),
  R("southasia", "✸", ["남아시아", "남아시아", "인도 · 파키스탄 · 방글라데시 · 아프가니스탄 · 네팔 · 스리랑카 · 부탄 · 몰디브"],
    ["South Asia", "South Asia", "India · Pakistan · Bangladesh · Afghanistan · Nepal · Sri Lanka · Bhutan · Maldives"]),
  R("europe", "✶", ["유럽", "유럽", "EU 27개국 · 영국 · 노르웨이 · 스위스 · 아이슬란드 · 우크라이나 · 벨라루스 · 몰도바 · 서발칸"],
    ["Europe", "Europe", "EU 27 · UK · Norway · Switzerland · Iceland · Ukraine · Belarus · Moldova · Western Balkans"]),
  R("mideast", "☾", ["중동", "중동", "튀르키예 · 이란 · 이라크 · 사우디아라비아 · 이집트 · 이스라엘 · 팔레스타인 · 걸프 6국 · 캅카스 3국 등 19개국"],
    ["Middle East", "Middle East", "Türkiye · Iran · Iraq · Saudi Arabia · Egypt · Israel · Palestine · the six Gulf states · the three Caucasus states: 19 in all"]),
  R("africa", "✺", ["아프리카", "아프리카", "나이지리아 · 에티오피아 · 이집트 · 민주콩고 · 남아공 · 케냐 등 54개국 + 서사하라"],
    ["Africa", "Africa", "Nigeria · Ethiopia · Egypt · DR Congo · South Africa · Kenya and the rest: 54 countries + Western Sahara"]),
  R("us", "★", ["미국", "미국", "Andrej Karpathy의 원작 usaciv (영어)"], ["United States", "USA", "Andrej Karpathy's original usaciv (English only)"],
    { href: "us/index.html", original: true }),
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

/** The page that shows a region (in this page's language). */
export function regionPage(id) {
  const r = REGIONS.find((x) => x.id === id);
  return r?.href || pageFor(id);
}

/** Open this map in the other language, keeping the view (the hash holds lens, selection and camera). */
export function switchLang() {
  location.href = pageFor(REGION, EN ? "ko" : "en") + location.hash;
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
      <span class="region-txt"><b>${r.name}${r.original ? ` <em class="region-tag">${tr("원작", "original")}</em>` : ""}</b><small>${r.countries}</small></span>
      ${r.href ? '<span class="region-ext" aria-hidden="true">↗</span>' : ""}
    </button>`).join("");
  popEl.innerHTML = `<div class="region-head">${tr("지도 고르기", "Choose a map")}</div><div class="region-list" role="menu">${items}</div>
    <p class="region-foot">${tr("미국 지도는 Andrej Karpathy가 만든 원작(usaciv)을 그대로 실었습니다. 나머지는 같은 코드를 세계 전체와 지역마다 다시 돌린 것입니다. 지역 지도가 더 촘촘합니다(육각형 20~30 km).",
      "The US map is Andrej Karpathy's original (usaciv), unchanged. The others run the same code again for the whole world and for each region. The regional maps are finer (20–30 km hexes).")}</p>`;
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
export const REGION_TEXT = { name: REGION_INFO.name, short: REGION_INFO.short, group: tr("여러 나라", "several countries") };
export function setRegionData(world, nation) {
  for (const c of nation?.countries || []) COUNTRY_SHORT[c.iso3] = c.short;
  const r = world?.region || {};
  Object.assign(REGION_TEXT, { name: r.name || REGION_INFO.name, short: r.short || REGION_INFO.short, group: r.group || REGION_TEXT.group });
}
