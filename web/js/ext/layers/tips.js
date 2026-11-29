// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it.
import { tr, EN } from "../../i18n.js";
import { COUNTRY_SHORT } from "../../region.js";
import { esc, compact, int } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n) => (n == null || !Number.isFinite(n) ? "–" : compact(n));

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (EN) {
    if (a >= 1e12) return `$${(n / 1e12).toFixed(2)}T`;
    if (a >= 1e9) return `$${(n / 1e9).toFixed(a >= 1e10 ? 0 : 1)}B`;
    if (a >= 1e6) return `$${(n / 1e6).toFixed(a >= 1e8 ? 0 : 1)}M`;
    if (a >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
    return `$${int(n)}`;
  }
  if (a >= 1e12) return `$${(n / 1e12).toFixed(2)}조`;
  if (a >= 1e8) return `$${(n / 1e8).toFixed(a >= 1e10 ? 0 : 1)}억`;
  if (a >= 1e4) return `$${(n / 1e4).toFixed(0)}만`;
  return `$${int(n)}`;
}
const COUNTRY = COUNTRY_SHORT;
const HUB_NAME = { L: tr("주요 국제공항", "Major international airport"), M: tr("중형 공항", "Mid-size airport"), S: tr("군 겸용 공항", "Joint civil-military airport") };
const where = (o) => esc([o.state, COUNTRY[o.country]].filter(Boolean).join(", "));

export const tips = {
  port(p) {
    return [
      `<b>${esc(p.name)}</b> ${muted(tr(`항구 · ${where(p)}`, `Port · ${where(p)}`))}`,
      tr(`Natural Earth 축척 등급 ${esc(p.scalerank ?? "–")} ${muted("(작을수록 중요)")}`, `Natural Earth scale rank ${esc(p.scalerank ?? "–")} ${muted("(lower is bigger)")}`),
      muted(tr("Natural Earth 1:10m 항구. 물동량 자료는 없다.", "Natural Earth 1:10m ports. No cargo-volume data.")),
    ].join("<br>");
  },
  airport(a) {
    const lines = [`<b>${a.iata ? esc(a.iata) + " · " : ""}${esc(a.name)}</b> ${muted(where(a))}`];
    lines.push(esc(HUB_NAME[a.hub] || tr("공항", "Airport")) + (a.military ? tr(" · 군용 시설 겸용", " · also a military facility") : ""));
    lines.push(muted(tr("Natural Earth 1:10m 공항(주요·중형). 승객 수 자료는 없다.", "Natural Earth 1:10m airports (major and mid-size). No passenger data.")));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || tr("군사 시설", "Military site");
    const lines = [`<b>${esc(f.name)}</b> ${muted(where(f))}`, `${esc(name)}${f.operator ? tr(` · 운영: ${esc(f.operator)}`, ` · Operator: ${esc(f.operator)}`) : ""}`];
    if (f.foreign) lines.push(tr(`${esc(f.foreign)} 주둔 기지`, `${esc(f.foreign)} base`));
    lines.push(muted(tr("위키데이터의 군사 기지 항목. 병력·면적 자료는 없고 목록도 완전하지 않다.", "From Wikidata military-base entries. No troop or area data, and the list is incomplete.")));
    return lines.join("<br>");
  },
  range(r, m) {
    return [`<b>${esc(r.name)}</b> ${muted(where(r))}`, muted(tr("제한 구역", "Restricted area"))].join("<br>");
  },
  wonder(x, m) {
    const k = { natural: tr("자연유산", "Natural heritage"), mixed: tr("복합유산", "Mixed heritage"), landmark: tr("문화유산", "Cultural heritage") }[x.heritage] || WONDER_KINDS[x.kind]?.name || tr("불가사의", "Wonder");
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(where(x))}`];
    lines.push(tr(`유네스코 세계유산 · ${esc(k)}${mt.inscribed ? ` · ${esc(mt.inscribed)}년 등재` : ""}`, `UNESCO World Heritage Site · ${esc(k)}${mt.inscribed ? ` · inscribed ${esc(mt.inscribed)}` : ""}`));
    if (x.name_en && x.name_en !== x.name) lines.push(muted(esc(x.name_en)));
    if (mt.criteria?.length) lines.push(muted(tr(`등재 기준 ${esc(mt.criteria.join(" "))}${mt.components > 1 ? ` · 구성 지점 ${mt.components}곳` : ""}`, `Criteria ${esc(mt.criteria.join(" "))}${mt.components > 1 ? ` · ${mt.components} component sites` : ""}`)));
    return lines.join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const t = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const com = (r.top_commodities || []).slice(0, 3).map(([hs, v]) => `${esc(t.commodities?.[hs] || "HS " + hs)} ${usd(v * 1e6)}`);
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(tr(`교역로 ${esc(r.rank)}위`, `Trade route #${esc(r.rank)}`))}`,
      tr(`<b>${usd(r.value_musd * 1e6)}</b> 상품 교역 (${esc(t.year ?? "")}년, 수출 + 수입)`, `<b>${usd(r.value_musd * 1e6)}</b> in goods trade (${esc(t.year ?? "")}, exports + imports)`),
    ];
    if (com.length) lines.push(tr(`주요 품목: ${com.join(" · ")}`, `Top goods: ${com.join(" · ")}`));
    lines.push(muted(tr(`${esc(MODE_STYLE[r.top_mode]?.label || "")}로 그림. UN Comtrade${r.reported_by ? ` (${esc(r.reported_by.replace("reported by ", ""))} 신고)` : ""}. 선은 두 나라의 가장 큰 도시를 잇는 그림일 뿐, 실제 경로가 아니다.`, `Drawn as ${esc(MODE_STYLE[r.top_mode]?.label || "")}. UN Comtrade${r.reported_by ? ` (reported by ${esc(r.reported_by.replace("reported by ", ""))})` : ""}. The line joins the two countries' biggest cities; it is not an actual route.`)));
    return lines.join("<br>");
  },
};
