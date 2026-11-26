// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it.
import { esc, compact, int } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n) => (n == null || !Number.isFinite(n) ? "–" : compact(n));

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return `$${(n / 1e12).toFixed(2)}조`;
  if (a >= 1e8) return `$${(n / 1e8).toFixed(a >= 1e10 ? 0 : 1)}억`;
  if (a >= 1e4) return `$${(n / 1e4).toFixed(0)}만`;
  return `$${int(n)}`;
}
const COUNTRY = { KOR: "한국", PRK: "북한", CHN: "중국", JPN: "일본", RUS: "러시아", MNG: "몽골" };
const HUB_NAME = { L: "주요 국제공항", M: "중형 공항", S: "군 겸용 공항" };
const where = (o) => esc([o.state, COUNTRY[o.country]].filter(Boolean).join(", "));

export const tips = {
  port(p) {
    return [
      `<b>${esc(p.name)}</b> ${muted(`항구 · ${where(p)}`)}`,
      `Natural Earth 축척 등급 ${esc(p.scalerank ?? "–")} ${muted("(작을수록 중요)")}`,
      muted("Natural Earth 1:10m 항구. 물동량 자료는 없다."),
    ].join("<br>");
  },
  airport(a) {
    const lines = [`<b>${a.iata ? esc(a.iata) + " · " : ""}${esc(a.name)}</b> ${muted(where(a))}`];
    lines.push(esc(HUB_NAME[a.hub] || "공항") + (a.military ? " · 군용 시설 겸용" : ""));
    lines.push(muted("Natural Earth 1:10m 공항(주요·중형). 승객 수 자료는 없다."));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "군사 시설";
    const lines = [`<b>${esc(f.name)}</b> ${muted(where(f))}`, `${esc(name)}${f.operator ? ` · 운영: ${esc(f.operator)}` : ""}`];
    if (f.foreign) lines.push(`${esc(f.foreign)} 주둔 기지`);
    lines.push(muted("위키데이터의 군사 기지 항목. 병력·면적 자료는 없고 목록도 완전하지 않다."));
    return lines.join("<br>");
  },
  range(r, m) {
    return [`<b>${esc(r.name)}</b> ${muted(where(r))}`, muted("제한 구역")].join("<br>");
  },
  wonder(x, m) {
    const k = { natural: "자연유산", mixed: "복합유산", landmark: "문화유산" }[x.heritage] || WONDER_KINDS[x.kind]?.name || "불가사의";
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(where(x))}`];
    lines.push(`유네스코 세계유산 · ${esc(k)}${mt.inscribed ? ` · ${esc(mt.inscribed)}년 등재` : ""}`);
    if (x.name_en && x.name_en !== x.name) lines.push(muted(esc(x.name_en)));
    if (mt.criteria?.length) lines.push(muted(`등재 기준 ${esc(mt.criteria.join(" "))}${mt.components > 1 ? ` · 구성 지점 ${mt.components}곳` : ""}`));
    return lines.join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const t = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const com = (r.top_commodities || []).slice(0, 3).map(([hs, v]) => `${esc(t.commodities?.[hs] || "HS " + hs)} ${usd(v * 1e6)}`);
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`교역로 ${esc(r.rank)}위`)}`,
      `<b>${usd(r.value_musd * 1e6)}</b> 상품 교역 (${esc(t.year ?? "")}년, 수출 + 수입)`,
    ];
    if (com.length) lines.push(`주요 품목: ${com.join(" · ")}`);
    lines.push(muted(`${esc(MODE_STYLE[r.top_mode]?.label || "")}로 그림. UN Comtrade${r.reported_by ? ` (${esc(r.reported_by.replace("reported by ", ""))} 신고)` : ""}. 선은 두 나라의 가장 큰 도시를 잇는 그림일 뿐, 실제 경로가 아니다.`));
    return lines.join("<br>");
  },
};
