// Knowledge & culture advisor: universities, museums and the UNESCO World Heritage sites.
import { REGION_TEXT } from "../../../region.js";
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
    { label: "대학", value: int(nat.yields?.science), sub: "위키데이터" },
    { label: "박물관·미술관", value: int(nat.yields?.culture), sub: "위키데이터" },
    { label: "세계유산", value: int(wonders.length), sub: "유네스코" },
  ]));

  const cBody = section(el, { title: "나라별", note: "위키데이터에 실린 대학·박물관 수와 인구 100만 명당 수, 그리고 세계은행의 연구개발 지표. 위키데이터의 충실도는 나라마다 크게 다르다." });
  let m = "uni";
  const host = document.createElement("div");
  segmented(cBody, {
    label: "지표", value: m,
    options: [{ value: "uni", label: "대학" }, { value: "mus", label: "박물관" }, { value: "rd", label: "R&D % GDP" }, { value: "res", label: "연구자" }],
    onChange: (v) => { m = v; draw(); },
  });
  cBody.appendChild(host);
  function draw() {
    host.innerHTML = "";
    const pm = (c, k) => (c.population ? (c.yields?.[k] / c.population) * 1e6 : null);
    countryBars(host, ctx, {
      rank: true, ariaLabel: "나라별 지식·문화",
      value: (c) => (m === "uni" ? c.yields?.science : m === "mus" ? c.yields?.culture : m === "rd" ? wbv(c, "GB.XPD.RSDV.GD.ZS") : wbv(c, "SP.POP.SCIE.RD.P6")),
      text: (c, v) => (m === "rd" ? `${v.toFixed(2)}%` : int(v)),
      sub: (c) => (m === "uni" ? `100만 명당 ${pm(c, "science")?.toFixed(1)}` : m === "mus" ? `100만 명당 ${pm(c, "culture")?.toFixed(1)}`
        : m === "rd" ? `${c.wb?.["GB.XPD.RSDV.GD.ZS"]?.year || ""}` : `100만 명당 · ${c.wb?.["SP.POP.SCIE.RD.P6"]?.year || ""}`),
    });
  }
  draw();

  // --- cities ---------------------------------------------------------------------------------------------------
  const mBody = section(el, { title: "학문과 문화의 도시", note: "도시 반경 안의 대학·박물관 수(위키데이터)." });
  let km = "science";
  const mHost = document.createElement("div");
  segmented(mBody, { label: "지표", value: km, options: [{ value: "science", label: "대학" }, { value: "culture", label: "박물관" }], onChange: (v) => { km = v; drawM(); } });
  mBody.appendChild(mHost);
  function drawM() {
    mHost.innerHTML = "";
    const list = topBy(metros.rows, (r) => r.v[`y_${km}`], { n: 12 });
    barList(mHost, {
      rank: true, ariaLabel: "도시 순위",
      rows: list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, text: int(x.v), row: x.r })),
      onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null),
      onClick: (r) => metros.focus(r.row),
    });
  }
  drawM();
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["universities", "대학 렌즈"], ["museums", "박물관 렌즈"]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  mBody.appendChild(lensRow);

  // --- wonders ----------------------------------------------------------------------------------------------------
  const wBody = section(el, { title: "세계유산", note: REGION_TEXT.group + "의 유네스코 세계유산(위키데이터). 올리면 지도에서, 누르면 그곳으로 날아간다. 지도의 '불가사의' 층에 그려져 있다." });
  const KIND = { natural: "자연", mixed: "복합", landmark: "문화" };
  const wrows = wonders.map((x, i) => ({ key: x.id, name: x.name, x }));
  const table = createTable(wBody, {
    caption: "세계유산", search: "유산 검색 (한글·영어)", rank: false, maxHeight: 340, rows: wrows,
    searchText: (r) => `${r.name} ${r.x.name_en || ""} ${r.x.state || ""}`,
    columns: [
      { key: "name", label: "유산", align: "l", width: "minmax(0,2fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: "나라", align: "l", width: "52px", value: (r) => r.x.country, text: (r) => COUNTRY_SHORT[r.x.country] || "" },
      { key: "kind", label: "종류", align: "l", width: "44px", value: (r) => r.x.heritage, text: (r) => KIND[r.x.heritage] || "" },
      { key: "year", label: "등재", width: "52px", value: (r) => r.x.metrics?.inscribed, text: (r) => String(r.x.metrics?.inscribed || "–") },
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
    "대학과 박물관은 위키데이터에 좌표와 함께 실린 항목만 센다. " + (REGION_TEXT.short === "동북아" ? "일본과 러시아는 촘촘하고 중국과 북한은 성기다" : "나라마다 실린 정도가 크게 다르다") + ": 나라 사이 비교는 위키데이터 편집의 밀도도 함께 보여 준다.",
    "세계유산은 위키데이터의 지정 정보로 모았고, 여러 지점으로 된 유산은 대표 지점 하나에 둔다.",
  ]));
  return {};
}
