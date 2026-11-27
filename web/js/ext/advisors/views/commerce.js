// Commerce advisor: goods trade between the six countries and Hong Kong (UN Comtrade), ports and airports.
import { REGION_TEXT } from "../../../region.js";
import { esc, fin } from "../core/util.js";
import { int, count3, money, pct } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, selectBox, sourcesHtml } from "../core/view.js";
import { focusPoint } from "../core/frame.js";
import { COUNTRY_SHORT } from "../core/data.js";
import { countryBars, wbv } from "./_common.js";

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const trade = app.data.trade || (await app.loadData("trade"));
  const infra = app.data.infrastructure || (await app.loadData("infrastructure"));
  const routes = trade?.routes || [];
  const zone = new Map((trade?.zones || []).map((z) => [z.id, z]));
  const com = trade?.commodities || {};
  const total = routes.reduce((a, r) => a + r.value_musd * 1e6, 0);
  app.ui.setMapToggle?.("trade", true);

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "지도의 교역로", value: int(routes.length), sub: `${trade?.year || ""}년` },
    { label: "교역 합계", value: money(total), sub: "그려진 쌍의 수출 + 수입" },
    { label: "가장 큰 쌍", value: routes[0] ? `${zone.get(routes[0].a)?.short}–${zone.get(routes[0].b)?.short}` : "–", sub: routes[0] ? money(routes[0].value_musd * 1e6) : "" },
  ]));

  const rBody = section(el, { title: "교역로", note: `${esc(trade?.rule || "")} 올리면 지도에서 길이 밝아지고, 누르면 그 길을 본다.` });
  const pathCells = (r) => new Set(r.path || []);
  barList(rBody, {
    rank: true, ariaLabel: "교역로",
    rows: routes.map((r) => ({
      key: `${r.a}-${r.b}`, label: `${zone.get(r.a)?.short || r.a} ⇄ ${zone.get(r.b)?.short || r.b}`, value: r.value_musd * 1e6, text: money(r.value_musd * 1e6),
      sub: (r.top_commodities || []).slice(0, 2).map(([hs]) => com[hs] || `HS ${hs}`).join(", "), r,
    })),
    onHover: (x) => link.hover(x ? { cells: pathCells(x.r), dimOthers: true, label: x.label } : null),
    onClick: (x) => link.base({ cells: pathCells(x.r), dimOthers: true, label: x.label }, { frame: true }),
  });

  const pBody = section(el, { title: "나라별 교역 상대", note: "나라를 고르면 가장 큰 상대와 주요 품목을 보여 준다." });
  const ids = (trade?.zones || []).map((z) => z.id);
  let sel = ids[0];
  const pHost = document.createElement("div");
  const pick = ids.length > 8 ? selectBox : segmented;
  pick(pBody, { label: "나라", value: sel, options: ids.map((id) => ({ value: id, label: zone.get(id)?.short || id })), onChange: (v) => { sel = v; drawP(); } });
  pBody.appendChild(pHost);
  function drawP() {
    pHost.innerHTML = "";
    const rs = routes.filter((r) => r.a === sel || r.b === sel);
    barList(pHost, {
      rank: true, ariaLabel: "교역 상대",
      rows: rs.map((r) => {
        const other = r.a === sel ? r.b : r.a;
        return { key: other, label: zone.get(other)?.short || other, value: r.value_musd * 1e6, text: money(r.value_musd * 1e6),
          sub: (r.top_commodities || []).slice(0, 3).map(([hs, v]) => `${com[hs] || hs} ${money(v * 1e6)}`).join(" · "), r };
      }),
      onHover: (x) => link.hover(x ? { cells: pathCells(x.r), dimOthers: true, label: x.label } : null),
    });
    if (!rs.length) pHost.innerHTML = `<p class="adv-empty">이 나라의 교역로가 없다.</p>`;
  }
  drawP();

  const oBody = section(el, { title: "세계와의 교역", note: "상품·서비스 수출입의 GDP 대비 비율 (세계은행)." });
  countryBars(oBody, ctx, {
    rank: true, ariaLabel: "무역 의존도",
    value: (c) => {
      const x = wbv(c, "NE.EXP.GNFS.CD"), m = wbv(c, "NE.IMP.GNFS.CD"), g = wbv(c, "NY.GDP.MKTP.CD");
      return x && m && g ? (x + m) / g : null;
    },
    text: (c, v) => pct(v, 0), sub: (c) => `수출 ${money(wbv(c, "NE.EXP.GNFS.CD"))} · 수입 ${money(wbv(c, "NE.IMP.GNFS.CD"))}`,
  });

  const hBody = section(el, { title: "항구와 공항", note: "Natural Earth의 주요 항구와 공항(물동량·승객 수 자료는 없다). 누르면 그곳으로." });
  const sites = [...(infra?.ports || []).map((p) => ({ key: p.id, name: p.name, kind: "항구", s: p })), ...(infra?.airports || []).filter((a) => a.hub === "L").map((a) => ({ key: a.id, name: `${a.iata ? a.iata + " · " : ""}${a.name}`, kind: "국제공항", s: a }))];
  createTable(hBody, {
    caption: "항구와 공항", search: "항구·공항 검색", maxHeight: 300, rows: sites,
    columns: [
      { key: "name", label: "이름", align: "l", width: "minmax(0,2fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "kind", label: "종류", align: "l", width: "64px", value: (r) => r.kind, text: (r) => r.kind },
      { key: "c", label: "나라", align: "l", width: "52px", value: (r) => r.s.country, text: (r) => COUNTRY_SHORT[r.s.country] || "" },
    ],
    sort: { key: "c", dir: "asc" },
    onHover: (r) => link.hover(r ? { cells: new Set([r.s.cell]), label: r.name } : null),
    onClick: (r) => focusPoint(app, r.s.x, r.s.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 4)),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["comtrade", "worldbank", "natural_earth_roads"], [
    "교역은 상품만이고(서비스 제외), 두 나라 가운데 큰 쪽의 신고값을 썼다. " + (REGION_TEXT.short === "동북아" ? "러시아(2022년 이후)와 북한은" : "자료를 내지 않은 나라는") + " 상대국 신고값이다.",
    REGION_TEXT.short === "동북아" ? "홍콩은 별도 관세 지역이라 중국 본토와의 교역도 국제 교역으로 잡힌다(중계 무역 포함)." : "",
    trade?.path_note || "",
  ].filter(Boolean)));
  return {};
}
