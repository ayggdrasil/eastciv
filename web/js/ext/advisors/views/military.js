// Military advisor: national armed forces and defence spending (World Bank), and the bases Wikidata lists.
import { tr } from "../../../i18n.js";
import { esc, fin } from "../core/util.js";
import { int, count3, money, pct } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, sourcesHtml } from "../core/view.js";
import { focusPoint } from "../core/frame.js";
import { extendData, COUNTRY_SHORT } from "../core/data.js";
import { countryBars, wbv } from "./_common.js";

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const files = await extendData(data, ["military"]);
  const mil = files.military;
  const inst = mil?.installations || [];
  const cs = data.countries || [];
  const personnel = cs.reduce((a, c) => a + (wbv(c, "MS.MIL.TOTL.P1") || 0), 0);
  const spend = cs.reduce((a, c) => a + (wbv(c, "MS.MIL.XPND.CD") || 0), 0);
  el.insertAdjacentHTML("beforeend", tiles([
    { label: tr("병력", "Personnel"), value: count3(personnel), sub: tr("세계은행 (IISS)", "World Bank (IISS)") },
    { label: tr("국방비", "Defense spending"), value: money(spend), sub: tr("세계은행 (SIPRI), 북한 제외", "World Bank (SIPRI), excluding North Korea") },
    { label: tr("지도의 기지", "Bases on the map"), value: int(inst.length), sub: tr("위키데이터", "Wikidata") },
  ]));

  const cBody = section(el, { title: tr("나라별", "By country"), note: tr("군 병력(현역)과 국방비. 북한의 국방비는 공개되지 않는다.", "Armed forces personnel (active) and defense spending. North Korea's defense spending is not published.") });
  let m = "troops";
  const host = document.createElement("div");
  segmented(cBody, {
    label: tr("지표", "Measure"), value: m,
    options: [{ value: "troops", label: tr("병력", "Personnel") }, { value: "spend", label: tr("국방비", "Spending") }, { value: "pct", label: tr("GDP 대비", "% of GDP") }, { value: "per", label: tr("인구 1천 명당 병력", "Personnel per 1,000 people") }],
    onChange: (v) => { m = v; draw(); },
  });
  cBody.appendChild(host);
  function draw() {
    host.innerHTML = "";
    countryBars(host, ctx, {
      rank: true, ariaLabel: tr("나라별 군사", "Military by country"),
      value: (c) => (m === "troops" ? wbv(c, "MS.MIL.TOTL.P1") : m === "spend" ? wbv(c, "MS.MIL.XPND.CD") : m === "pct" ? wbv(c, "MS.MIL.XPND.GD.ZS")
        : (wbv(c, "MS.MIL.TOTL.P1") && c.population_wb ? (wbv(c, "MS.MIL.TOTL.P1") / c.population_wb) * 1000 : null)),
      text: (c, v) => (m === "troops" ? count3(v) : m === "spend" ? money(v) : m === "pct" ? `${v.toFixed(1)}%` : v.toFixed(1)),
      sub: (c) => {
        const code = m === "troops" || m === "per" ? "MS.MIL.TOTL.P1" : m === "spend" ? "MS.MIL.XPND.CD" : "MS.MIL.XPND.GD.ZS";
        return c.wb?.[code]?.year ? `${c.wb[code].year}` : "";
      },
    });
  }
  draw();

  const bBody = section(el, { title: tr("기지", "Bases"), note: tr("위키데이터에 '군사 기지'나 '해군 기지'로 실린 항목. 병력이나 면적 자료는 없고 목록도 완전하지 않다. 지도의 '군사 기지' 층을 켜면 요새로 보인다.", "Entries listed on Wikidata as military bases or naval bases. There are no troop or area figures, and the list is not complete. Turn on the map's Military bases layer to see them as fortresses.") });
  app.ui.setMapToggle?.("military", true);
  if (!inst.length) {
    bBody.insertAdjacentHTML("beforeend", `<p class="adv-empty">${tr("위키데이터 기지 목록을 아직 받지 못했다.", "The Wikidata base list has not been loaded yet.")}</p>`);
  } else {
    const comps = new Map((mil.components || []).map((c) => [c.id, c.name]));
    const byComp = {};
    for (const i of inst) byComp[i.component] = (byComp[i.component] || 0) + 1;
    barList(bBody, {
      ariaLabel: tr("기지 유형", "Base types"),
      rows: Object.entries(byComp).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ key: k, label: comps.get(k) || k, value: v, text: int(v) })),
      onHover: (r) => link.hover(r ? { cells: new Set(inst.filter((i) => i.component === r.key).map((i) => i.cell)), dimOthers: true, label: r.label } : null),
    });
    const table = createTable(bBody, {
      caption: tr("군사 기지", "Military bases"), search: tr("기지 검색", "Search bases"), maxHeight: 320, rows: inst.map((i) => ({ key: i.id, name: i.name, i })),
      searchText: (r) => `${r.name} ${r.i.name_en || ""} ${r.i.operator || ""} ${r.i.state || ""}`,
      columns: [
        { key: "name", label: tr("기지", "Base"), align: "l", width: "minmax(0,1.8fr)", value: (r) => r.name, text: (r) => r.name },
        { key: "c", label: tr("나라", "Country"), align: "l", width: "52px", value: (r) => r.i.country, text: (r) => COUNTRY_SHORT[r.i.country] || "" },
        { key: "comp", label: tr("유형", "Type"), align: "l", width: "72px", value: (r) => r.i.component, text: (r) => comps.get(r.i.component) || "" },
        { key: "op", label: tr("운영", "Operator"), align: "l", width: "minmax(0,1fr)", value: (r) => r.i.foreign || r.i.operator, text: (r) => r.i.foreign || r.i.operator || "–", hideBelow: 400 },
      ],
      sort: { key: "c", dir: "asc" },
      onHover: (r) => link.hover(r ? { cells: new Set([r.i.cell]), label: r.name } : null),
      onClick: (r) => focusPoint(app, r.i.x, r.i.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 4)),
    });
    const foreign = inst.filter((i) => i.foreign);
    if (foreign.length) bBody.insertAdjacentHTML("beforeend", `<p class="adv-note">${tr(`다른 나라 군대가 운영하는 기지 ${foreign.length}곳 (대부분 주일·주한 미군).`, `${foreign.length} base${foreign.length === 1 ? "" : "s"} run by another country's forces (mostly US forces in Japan and Korea).`)}</p>`);
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["worldbank", "wikidata"], [
    tr("병력은 세계은행이 IISS 자료로 낸 '군 병력'(현역과 준군사)이고, 국방비는 SIPRI 추정이다.", "Personnel is the World Bank's armed forces figure from IISS data (active and paramilitary); defense spending is a SIPRI estimate."),
    tr("기지는 위키데이터 항목일 뿐이다: 나라마다 실린 정도가 다르고, 크기나 병력은 알 수 없다.", "Bases are just Wikidata entries: coverage differs from country to country, and size or troop numbers are unknown."),
  ]));
  return {};
}
