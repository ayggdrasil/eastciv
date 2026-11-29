// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { esc } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";
import { tr, EN } from "../i18n.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = tr({ energy: "에너지", mineral: "광물", agri: "농업" }, { energy: "Energy", mineral: "Minerals", agri: "Agriculture" });
// 을/를 after a word: 을 when its last Hangul syllable ends in a consonant ("나라와 지역을", "여섯 나라를").
const objParticle = (w) => {
  const c = String(w || "").trim().slice(-1).charCodeAt(0) - 0xac00;
  return c >= 0 && c < 11172 && c % 28 ? "을" : "를";
};

// First letter upper-case (English text that starts with a data phrase such as "the six countries").
const capFirst = (s) => s.charAt(0).toUpperCase() + s.slice(1);

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;
  const countries = data.nation.countries || [];
  const g = data.world.grid;
  const rg = data.world.region || {};
  const names = countries.map((c) => c.short);
  const countryList = names.length > 8
    ? tr(`${names.slice(0, 6).join("·")} 등 ${names.length}개 나라`, `${names.slice(0, 6).join(", ")} and ${names.length - 6} more countries`)
    : names.join(tr("·", ", "));
  const regionNotes = (rg.notes || []).map((t) => `<p>${esc(t)}</p>`).join("");
  const TITLE = tr(
    { "About this map": "이 지도에 대하여", Yields: "산출량", States: "나라와 성·도", Terrain: "지형", Lenses: "렌즈", Resources: "자원", Sources: "출처" },
    { "About this map": "About this map", Yields: "Yields", States: "Countries and provinces", Terrain: "Terrain", Lenses: "Lenses", Resources: "Resources", Sources: "Sources" },
  );

  const pages = {
    "About this map": () => EN ? `
      ${h2("pedia", "📖", "About this map")}
      <p>This is the real ${esc(rg.name || "")} (${esc(countryList)}), drawn like a strategy game. Nothing is invented: every tile, city and
      number comes from public data, listed file by file under <i>Sources</i>. The screen code is based on Andrej Karpathy's
      <a href="https://karpathy.ai/usaciv" target="_blank" rel="noopener">usaciv</a> (MIT license), which draws the United States
      the same way. The data pipeline was rebuilt on open data from around the world to draw a map of the whole world and six regional
      maps: Northeast Asia, Southeast Asia, South Asia, Europe, the Middle East and Africa. Click the name at the top left to
      switch to another map; the United States map is Karpathy's original, included as it is. The code follows Andrej Karpathy's MIT license
      (Copyright © 2026 Andrej Karpathy), and the source is at <a href="https://github.com/ayggdrasil/eastciv" target="_blank" rel="noopener">github.com/ayggdrasil/eastciv</a>.</p>
      <h4>How it was made</h4>
      <p>${esc(capFirst(rg.group || ""))} are laid flat with a map projection (${esc(rg.projection || "Albers equal-area conic")}) and cut into ${g.cols}×${g.rows}
      hexes. Each hex is ${g.radius * 2} km corner to corner (about ${Math.round(1.5 * Math.sqrt(3) * g.radius * g.radius).toLocaleString()} km²).
      Each hex belongs to the province that holds the majority of its 7 sample points, and its terrain comes from the elevation and land-cover samples inside it.</p>
      <p><b>Cities</b>: places with a 2025 population of ${(data.nation.notes?.city_min_pop || 200000).toLocaleString()} or more, plus the largest city of any province that has none. ${esc(data.nation.notes?.cities || "")}</p>
      <p><b>Borders</b> follow Natural Earth's default (de facto) boundaries. This map is a data visualization, not a position on disputed territory.</p>
      ${regionNotes}
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click a city or an area to open it ·
      / or ⌘K to search · L to cycle lenses · R to show or hide resources · ? for all shortcuts · Esc to close.</p>
      <p>The address bar always holds a link to what you're looking at (lens, selection and view); use <i>Share</i> to copy it
      or to save a picture.</p>` : `
      ${h2("pedia", "📖", "이 지도에 대하여")}
      <p>${esc(rg.name || "")}(${esc(countryList)})를 전략 게임처럼 그린 실제 지도입니다. 지어낸 것은 없습니다: 모든 타일과 도시와 숫자는
      공개 데이터에서 왔고, <i>출처</i>에 파일 단위로 적혀 있습니다. 미국을 같은 방식으로 그린 Andrej Karpathy의
      <a href="https://karpathy.ai/usaciv" target="_blank" rel="noopener">usaciv</a>(MIT 라이선스)의 화면 코드를 바탕으로,
      데이터 파이프라인을 세계 공개 데이터로 새로 만들어 세계 전체 지도와 동북아·동남아·남아시아·유럽·중동·아프리카 여섯 지역 지도를 그렸습니다. 왼쪽 위 이름을 누르면
      다른 지도로 갈 수 있고, 미국 지도는 Karpathy의 원작을 그대로 실었습니다. 코드는 Andrej Karpathy의 MIT 라이선스(Copyright © 2026 Andrej Karpathy)를
      따르고, 소스는 <a href="https://github.com/ayggdrasil/eastciv" target="_blank" rel="noopener">github.com/ayggdrasil/eastciv</a>에 있습니다.</p>
      <h4>만든 방법</h4>
      <p>${esc(rg.group || "")}${objParticle(rg.group)} ${esc(rg.projection_ko || "알베르스 정적 원추 도법")}으로 펼치고 ${g.cols}×${g.rows}개의
      육각형으로 잘랐습니다. 육각형 하나는 모서리에서 모서리까지 ${g.radius * 2} km(약 ${Math.round(1.5 * Math.sqrt(3) * g.radius * g.radius).toLocaleString()} km²)입니다.
      각 육각형은 7개 표본점의 다수결로 성·도에 속하고, 지형은 그 안의 고도 표본과 토지피복 표본으로 정합니다.</p>
      <p><b>도시</b>: 2025년 인구 ${((data.nation.notes?.city_min_pop || 200000) / 10000).toLocaleString()}만 이상인 곳과, 그런 도시가 없는 성·도의 가장 큰 도시. ${esc(data.nation.notes?.cities || "")}</p>
      <p><b>국경</b>은 Natural Earth의 기본(실효 지배) 경계를 따릅니다. 이 지도는 데이터 시각화이며 분쟁 지역에 대한 입장이 아닙니다.</p>
      ${regionNotes}
      <h4>조작</h4>
      <p>끌기나 화살표 / WASD로 이동 · 휠, +/–, 더블클릭으로 확대 · 도시나 지역을 누르면 열림 · / 또는 ⌘K로 검색 ·
      L로 렌즈 순환 · R로 자원 보이기/숨기기 · ?로 모든 단축키 · Esc로 닫기.</p>
      <p>주소창에는 지금 보는 화면(렌즈, 선택, 시점)의 링크가 늘 담겨 있습니다. <i>공유</i>로 복사하거나 그림으로 저장하세요.</p>`,
    Yields: () => EN ? `
      ${h2("y-production", "⚙️", "Yields")}
      <p>Civilization's yields mapped onto real measures. <b>Gold is GDP</b> (purchasing power parity, 2024), and Food and Production are
      that GDP split by the agriculture and industry shares. Science and Culture are the numbers of universities and museums listed on Wikidata.</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      <h4>Reading it honestly</h4>
      <ul>${Object.values(data.nation.notes || {}).filter(Boolean).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : `
      ${h2("y-production", "⚙️", "산출량")}
      <p>문명 게임의 산출량을 실제 지표에 대응시켰습니다. <b>금은 GDP</b>(구매력평가, 2024년)이고, 식량과 생산은 그 GDP를
      1차·2차 산업 비중으로 나눈 몫입니다. 과학과 문화는 위키데이터에 실린 대학과 박물관의 수입니다.</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      <h4>정직하게 읽기</h4>
      <ul>${Object.values(data.nation.notes || {}).filter(Boolean).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`,
    States: () => EN ? `
      ${h2("terrain", "🗺️", "Countries and provinces")}
      <table>${countries.map((c) => `<tr><td class="nm"><span class="swatch" style="background:${esc(c.color)}"></span><b>${esc(c.emblem)} ${esc(c.name)}</b></td>
        <td>${(c.states?.length || 0) === 1 ? "1 province" : `${esc(String(c.states?.length || 0))} provinces`} · population ${(c.population / 1e6).toFixed(1)}M · GDP (PPP) $${(c.gdp / 1e12).toFixed(2)}T
        ${c.gdp_nominal_usd ? ` · nominal $${(c.gdp_nominal_usd / 1e12).toFixed(2)}T` : ""} · ${c.cities === 1 ? "1 city" : `${c.cities} cities`}</td></tr>`).join("")}</table>
      <p>Click any land hex without a city to open its province. A province's numbers are the sum of all the hexes inside it, so rural areas count too
      (population: GHS-POP 2025, GDP: Kummu et al. 2025). <b>Ranks</b> are among the ${data.world.states.length} provinces on the map.</p>
      <p>An area smaller than a hex (a capital or a small island) gets the one hex that holds most of its pixels.</p>
      ${data.states ? "" : `<p class="muted">This data build has no states.json, so province panels show names and cities only.</p>`}` : `
      ${h2("terrain", "🗺️", "나라와 성·도")}
      <table>${countries.map((c) => `<tr><td class="nm"><span class="swatch" style="background:${esc(c.color)}"></span><b>${esc(c.emblem)} ${esc(c.name)}</b></td>
        <td>${esc(String(c.states?.length || 0))}개 성·도 · 인구 ${(c.population / 1e6).toFixed(1)}백만 · GDP(PPP) $${(c.gdp / 1e12).toFixed(2)}조
        ${c.gdp_nominal_usd ? ` · 명목 $${(c.gdp_nominal_usd / 1e12).toFixed(2)}조` : ""} · 도시 ${c.cities}곳</td></tr>`).join("")}</table>
      <p>도시가 없는 육지를 누르면 그 성·도가 열립니다. 성·도의 숫자는 그 안의 육각형을 모두 더한 값이라 농촌도 들어갑니다
      (인구: GHS-POP 2025, GDP: Kummu 외 2025). <b>순위</b>는 지도의 ${data.world.states.length}개 성·도 가운데의 순위입니다.</p>
      <p>육각형보다 작은 지역(수도나 작은 섬)은 그 지역 픽셀을 가장 많이 담은 육각형 하나를 받습니다.</p>
      ${data.states ? "" : `<p class="muted">이 빌드에는 states.json이 없어 지역 패널에 이름과 도시만 나옵니다.</p>`}`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      const notes = data.world.tables?.notes || {};
      return `
      ${h2("terrain", "🗺️", tr("지형", "Terrain"))}
      <p>${tr(`각 육각형은 그 안의 ETOPO1 고도 표본을 평균합니다. 기복은 표본의 평균 고도와 거칠기(표준편차)로, 음영은 이웃 육각형과의
      고도 차이로 정하고 북서쪽에서 빛을 비춥니다.`, `Each hex averages the ETOPO1 elevation samples inside it. Relief comes from the mean elevation and roughness
      (standard deviation) of those samples; shading comes from elevation differences with neighboring hexes, lit from the northwest.`)} ${esc(notes.relief || "")}</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} ${tr("토지피복", "Land cover")}</h4>
      ${hasCover ? `<p>${tr("육각형의 바탕색은 그 안에서 가장 큰 토지피복 무리입니다.", "The base color of a hex is the biggest land-cover group inside it.")} ${esc(notes.cover || "")}</p>
           <table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>` : ""}
      <h4>${tr("기복", "Relief")}</h4>
      <table>${t.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} ${tr("물", "Water")}</h4>
      <p>${esc(notes.water || "")}</p>
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>${tr("국경 너머", "Beyond the borders")}</h4>
      <p class="muted">${tr(`${esc(rg.foreign || "지도 밖의 땅")}은 맥락을 위해
      옅은 안개 아래 그려 두었고 자세히 다루지 않습니다.`, `${esc(rg.foreign || "Land outside the map")} is drawn under a light fog for context
      and is not covered in detail.`)}</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", tr("렌즈", "Lenses"))}
      <p>${tr(`렌즈는 지도를 한 가지 지표로 다시 칠합니다. 격자 자료(인구, GDP, 토지피복, 고도, 지진)는 육각형마다 직접 계산하고,
      성·도 단위 자료(산업 비중, 대학·박물관 밀도)는 그 성·도의 모든 육각형에 같은 값을 줍니다.`, `A lens repaints the map with one measure. Gridded data (population, GDP, land cover, elevation, earthquakes) is computed
      hex by hex; province-level data (industry shares, university and museum density) gives every hex of a province the same value.`)}</p>
      <p>${tr("범례에는 각 값에 해당하는 육각형 수가 히스토그램으로 나옵니다. 그 위에 올리거나 끌면 그 구간만 지도에 보입니다.", "The legend shows how many hexes fall at each value. Hover or drag on it to show only that range on the map.")}</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((gr) => {
        const ls = data.lenses.lenses.filter((l) => !gr.id || l.group === gr.id);
        if (!ls.length) return "";
        return `${gr.name ? `<h3 class="grp">${icon(`g-${gr.id}`, "", { size: 16 })} ${esc(gr.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}${l.note ? `<br><span class="muted">${esc(l.note)}</span>` : ""}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">${tr("눈금", "Scale")}: ${l.scale === "log" ? tr("로그", "log") : tr("선형", "linear")}, ${l.domain[0].toLocaleString()}–${l.domain[1].toLocaleString()} ${esc(l.unit)}${
            l.higher_is === "good" ? tr(" · 높을수록 좋음", " · higher is better") : l.higher_is === "bad" ? tr(" · 높을수록 나쁨", " · higher is worse") : ""}${l.source ? " · " + esc(srcName(l.source)) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", tr("자원", "Resources"))}<p class="muted">${tr("이 빌드에는 자원 층이 없습니다.", "This data build has no resources layer.")}</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⛏️", tr("자원", "Resources"))}
      <p>${tr(`자원은 큰 발전소, 광산, 유전·가스전, 논을 그것이 있는 타일에 표시합니다. 의미 있는 곳만 보이며 유형마다 기준이 설명에
      있습니다. 축소하면 육각형마다 가장 순위가 높은 자원 하나만, 확대하면 더 많이 보입니다. <b>R</b>로 보이기/숨기기.`, `Resources mark big power plants, mines, oil and gas fields and rice paddies on the tiles where they are. Only meaningful sites are shown:
      each type's threshold is in its description. When zoomed out, a hex shows only its highest-ranked resource; zoom in to see more. Press <b>R</b> to show or hide them.`)}</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>${tr("유형", "Type")}</th><th>${tr("기준", "What counts")}</th><th>${tr("곳", "Sites")}</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit && t.unit !== "site" ? `<br><span class="muted">${tr("값", "value in")}: ${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">${tr("출처", "Source")}: ${esc(srcName(t.source))}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", tr("출처", "Sources"))}
      <p>${tr("모든 원본 파일의 주소, 내려받은 날짜, 크기가 아래에 있습니다. 화면 코드는 usaciv(Andrej Karpathy, MIT)를 바탕으로 합니다.", "The address, download date and size of every source file are listed below. The screen code is based on usaciv (Andrej Karpathy, MIT).")}</p>
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">${tr("홈페이지", "homepage")}</a></span></p>
        <table>${(s.files || []).slice(0, 12).map((f) => `<tr><td><code>${esc(f.url.length > 140 ? f.url.slice(0, 137) + "…" : f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(1)} MB</td></tr>`).join("")}
        ${(s.files || []).length > 12 ? `<tr><td class="muted">${tr(`외 파일 ${(s.files.length - 12)}개`, `+${s.files.length - 12} more files`)}</td><td></td></tr>` : ""}</table>`).join("")}`,
  };

  const show = (name) => {
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">${tr("연감", "Almanac")}</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(TITLE[p] || p)}</button>`).join("");
  nav.onclick = (e) => {
    const b = e.target.closest("button[data-page]");
    if (b) show(b.dataset.page);
  };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  };
  // Keep Tab inside the dialog.
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About this map") {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() {
      return !modal.hidden;
    },
  };
}
