// Military advisor: national armed forces and defence spending (World Bank), and the bases Wikidata lists.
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
    { label: "병력", value: count3(personnel), sub: "세계은행 (IISS)" },
    { label: "국방비", value: money(spend), sub: "세계은행 (SIPRI), 북한 제외" },
    { label: "지도의 기지", value: int(inst.length), sub: "위키데이터" },
  ]));

  const cBody = section(el, { title: "나라별", note: "군 병력(현역)과 국방비. 북한의 국방비는 공개되지 않는다." });
  let m = "troops";
  const host = document.createElement("div");
  segmented(cBody, {
    label: "지표", value: m,
    options: [{ value: "troops", label: "병력" }, { value: "spend", label: "국방비" }, { value: "pct", label: "GDP 대비" }, { value: "per", label: "인구 1천 명당 병력" }],
    onChange: (v) => { m = v; draw(); },
  });
  cBody.appendChild(host);
  function draw() {
    host.innerHTML = "";
    countryBars(host, ctx, {
      rank: true, ariaLabel: "나라별 군사",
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

  const bBody = section(el, { title: "기지", note: "위키데이터에 '군사 기지'나 '해군 기지'로 실린 항목. 병력이나 면적 자료는 없고 목록도 완전하지 않다. 지도의 '군사 기지' 층을 켜면 요새로 보인다." });
  app.ui.setMapToggle?.("military", true);
  if (!inst.length) {
    bBody.insertAdjacentHTML("beforeend", `<p class="adv-empty">위키데이터 기지 목록을 아직 받지 못했다.</p>`);
  } else {
    const comps = new Map((mil.components || []).map((c) => [c.id, c.name]));
    const byComp = {};
    for (const i of inst) byComp[i.component] = (byComp[i.component] || 0) + 1;
    barList(bBody, {
      ariaLabel: "기지 유형",
      rows: Object.entries(byComp).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ key: k, label: comps.get(k) || k, value: v, text: int(v) })),
      onHover: (r) => link.hover(r ? { cells: new Set(inst.filter((i) => i.component === r.key).map((i) => i.cell)), dimOthers: true, label: r.label } : null),
    });
    const table = createTable(bBody, {
      caption: "군사 기지", search: "기지 검색", maxHeight: 320, rows: inst.map((i) => ({ key: i.id, name: i.name, i })),
      searchText: (r) => `${r.name} ${r.i.name_en || ""} ${r.i.operator || ""} ${r.i.state || ""}`,
      columns: [
        { key: "name", label: "기지", align: "l", width: "minmax(0,1.8fr)", value: (r) => r.name, text: (r) => r.name },
        { key: "c", label: "나라", align: "l", width: "52px", value: (r) => r.i.country, text: (r) => COUNTRY_SHORT[r.i.country] || "" },
        { key: "comp", label: "유형", align: "l", width: "72px", value: (r) => r.i.component, text: (r) => comps.get(r.i.component) || "" },
        { key: "op", label: "운영", align: "l", width: "minmax(0,1fr)", value: (r) => r.i.foreign || r.i.operator, text: (r) => r.i.foreign || r.i.operator || "–", hideBelow: 400 },
      ],
      sort: { key: "c", dir: "asc" },
      onHover: (r) => link.hover(r ? { cells: new Set([r.i.cell]), label: r.name } : null),
      onClick: (r) => focusPoint(app, r.i.x, r.i.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 4)),
    });
    const foreign = inst.filter((i) => i.foreign);
    if (foreign.length) bBody.insertAdjacentHTML("beforeend", `<p class="adv-note">다른 나라 군대가 운영하는 기지 ${foreign.length}곳 (대부분 주일·주한 미군).</p>`);
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["worldbank", "wikidata"], [
    "병력은 세계은행이 IISS 자료로 낸 '군 병력'(현역과 준군사)이고, 국방비는 SIPRI 추정이다.",
    "기지는 위키데이터 항목일 뿐이다: 나라마다 실린 정도가 다르고, 크기나 병력은 알 수 없다.",
  ]));
  return {};
}
