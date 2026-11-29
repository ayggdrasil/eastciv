// Knowledge & culture advisor: universities, museums and the UNESCO World Heritage sites.
import { REGION_TEXT, REGION } from "../../../region.js";
import { tr, EN } from "../../../i18n.js";
import { esc, fin } from "../core/util.js";
import { int, count3 } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy } from "../core/view.js";
import { focusPoint } from "../core/frame.js";
import { rowsHighlight, COUNTRY_SHORT } from "../core/data.js";
import { countryBars, wbv } from "./_common.js";

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const { states, metros } = data.levels;
  const nat = data.nat;
  const wonders = app.data.wonders?.wonders || [];

  el.insertAdjacentHTML("beforeend", tiles([
    { label: tr("대학", "Universities"), value: int(nat.yields?.science), sub: tr("위키데이터", "Wikidata") },
    { label: tr("박물관·미술관", "Museums & galleries"), value: int(nat.yields?.culture), sub: tr("위키데이터", "Wikidata") },
    { label: tr("세계유산", "World Heritage"), value: int(wonders.length), sub: tr("유네스코", "UNESCO") },
  ]));

  const cBody = section(el, { title: tr("나라별", "By country"), note: tr("위키데이터에 실린 대학·박물관 수와 인구 100만 명당 수, 그리고 세계은행의 연구개발 지표. 위키데이터의 충실도는 나라마다 크게 다르다.", "Universities and museums listed on Wikidata, and per million people, plus the World Bank's research and development indicators. How complete Wikidata is varies widely from country to country.") });
  let m = "uni";
  const host = document.createElement("div");
  segmented(cBody, {
    label: tr("지표", "Measure"), value: m,
    options: [{ value: "uni", label: tr("대학", "Universities") }, { value: "mus", label: tr("박물관", "Museums") }, { value: "rd", label: "R&D % GDP" }, { value: "res", label: tr("연구자", "Researchers") }],
    onChange: (v) => { m = v; draw(); },
  });
  cBody.appendChild(host);
  function draw() {
    host.innerHTML = "";
    const pm = (c, k) => (c.population ? (c.yields?.[k] / c.population) * 1e6 : null);
    countryBars(host, ctx, {
      rank: true, ariaLabel: tr("나라별 지식·문화", "Knowledge and culture by country"),
      value: (c) => (m === "uni" ? c.yields?.science : m === "mus" ? c.yields?.culture : m === "rd" ? wbv(c, "GB.XPD.RSDV.GD.ZS") : wbv(c, "SP.POP.SCIE.RD.P6")),
      text: (c, v) => (m === "rd" ? `${v.toFixed(2)}%` : int(v)),
      sub: (c) => (m === "uni" ? tr(`100만 명당 ${pm(c, "science")?.toFixed(1)}`, `${pm(c, "science")?.toFixed(1)} per million people`) : m === "mus" ? tr(`100만 명당 ${pm(c, "culture")?.toFixed(1)}`, `${pm(c, "culture")?.toFixed(1)} per million people`)
        : m === "rd" ? `${c.wb?.["GB.XPD.RSDV.GD.ZS"]?.year || ""}` : tr(`100만 명당 · ${c.wb?.["SP.POP.SCIE.RD.P6"]?.year || ""}`, `per million people · ${c.wb?.["SP.POP.SCIE.RD.P6"]?.year || ""}`)),
    });
  }
  draw();

  // --- cities ---------------------------------------------------------------------------------------------------
  const mBody = section(el, { title: tr("학문과 문화의 도시", "Cities of learning and culture"), note: tr("도시 반경 안의 대학·박물관 수(위키데이터).", "Universities and museums within each city's radius (Wikidata).") });
  let km = "science";
  const mHost = document.createElement("div");
  segmented(mBody, { label: tr("지표", "Measure"), value: km, options: [{ value: "science", label: tr("대학", "Universities") }, { value: "culture", label: tr("박물관", "Museums") }], onChange: (v) => { km = v; drawM(); } });
  mBody.appendChild(mHost);
  function drawM() {
    mHost.innerHTML = "";
    const list = topBy(metros.rows, (r) => r.v[`y_${km}`], { n: 12 });
    barList(mHost, {
      rank: true, ariaLabel: tr("도시 순위", "City ranking"),
      rows: list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, text: int(x.v), row: x.r })),
      onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null),
      onClick: (r) => metros.focus(r.row),
    });
  }
  drawM();
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["universities", tr("대학 렌즈", "Universities lens")], ["museums", tr("박물관 렌즈", "Museums lens")]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  mBody.appendChild(lensRow);

  // --- wonders ----------------------------------------------------------------------------------------------------
  const wBody = section(el, { title: tr("세계유산", "World Heritage"), note: tr(REGION_TEXT.group + "의 유네스코 세계유산(위키데이터). 올리면 지도에서, 누르면 그곳으로 날아간다. 지도의 '불가사의' 층에 그려져 있다.", `UNESCO World Heritage sites in ${REGION_TEXT.group} (Wikidata). Hover to find one on the map; click to fly there. They are drawn on the map's Wonders layer.`) });
  const KIND = { natural: tr("자연", "Natural"), mixed: tr("복합", "Mixed"), landmark: tr("문화", "Cultural") };
  const wrows = wonders.map((x, i) => ({ key: x.id, name: x.name, x }));
  const table = createTable(wBody, {
    caption: tr("세계유산", "World Heritage"), search: tr("유산 검색 (한글·영어)", "Search sites"), rank: false, maxHeight: 340, rows: wrows,
    searchText: (r) => `${r.name} ${r.x.name_en || ""} ${r.x.state || ""}`,
    columns: [
      { key: "name", label: tr("유산", "Site"), align: "l", width: "minmax(0,2fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: tr("나라", "Country"), align: "l", width: "52px", value: (r) => r.x.country, text: (r) => COUNTRY_SHORT[r.x.country] || "" },
      { key: "kind", label: tr("종류", "Type"), align: "l", width: EN ? "62px" : "44px", value: (r) => r.x.heritage, text: (r) => KIND[r.x.heritage] || "" },
      { key: "year", label: tr("등재", "Listed"), width: "52px", value: (r) => r.x.metrics?.inscribed, text: (r) => String(r.x.metrics?.inscribed || "–") },
    ],
    sort: { key: "year", dir: "asc" },
    onHover: (r) => link.hover(r ? { cells: new Set([r.x.cell]), label: r.name } : null),
    onClick: (r) => focusPoint(app, r.x.x, r.x.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 4)),
  });
  const byC = {};
  for (const x of wonders) byC[x.country] = (byC[x.country] || 0) + 1;
  wBody.insertAdjacentHTML("beforeend", `<p class="adv-note">${Object.entries(byC).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${esc(COUNTRY_SHORT[k] || k)} ${v}`).join(" · ")}</p>`);
  app.ui.setMapToggle?.("wonders", true);

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["wikidata", "worldbank"], [
    tr("대학과 박물관은 위키데이터에 좌표와 함께 실린 항목만 센다. " + (REGION === "neasia" ? "일본과 러시아는 촘촘하고 중국과 북한은 성기다" : "나라마다 실린 정도가 크게 다르다") + ": 나라 사이 비교는 위키데이터 편집의 밀도도 함께 보여 준다.", "Universities and museums are counted only if Wikidata lists them with coordinates. " + (REGION === "neasia" ? "Japan and Russia are densely covered; China and North Korea sparsely" : "Coverage varies widely from country to country") + ", so a comparison between countries also reflects how densely Wikidata is edited."),
    tr("세계유산은 위키데이터의 지정 정보로 모았고, 여러 지점으로 된 유산은 대표 지점 하나에 둔다.", "World Heritage sites are gathered from Wikidata's designations; a site made of several parts is placed at one representative point."),
  ]));
  return {};
}
