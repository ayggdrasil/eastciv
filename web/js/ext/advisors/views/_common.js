// Shared bits of the eastciv advisor views: the six countries as bar rows that light up their provinces on the map.
import { fin } from "../core/util.js";
import { barList } from "../core/charts.js";

/** Highlight for one country: its provinces outlined, everything else dimmed. */
export function countryHighlight(c) {
  return c ? { states: new Set(c.states || []), dimOthers: true, label: c.name } : null;
}

/**
 * The countries as a bar list. value(c) → number; text(c, v) → string; sub(c, v) → string.
 * Hover lights the country's provinces; click frames it.
 */
export function countryBars(host, ctx, { value, text, sub = () => "", ariaLabel = "", rank = false, max } = {}) {
  const { app, data, link } = ctx;
  const rows = (data.countries || [])
    .map((c) => ({ c, v: value(c) }))
    .filter((x) => fin(x.v))
    .sort((a, b) => b.v - a.v)
    .map(({ c, v }) => ({ key: c.iso3, label: `${c.emblem || ""} ${c.short}`, full: c.name, sub: sub(c, v), value: v, text: text(c, v), color: c.color, c }));
  return barList(host, {
    rows, rank, max, ariaLabel,
    onHover: (r) => link.hover(r ? countryHighlight(r.c) : null),
    onClick: (r) => {
      const b = app.highlightBounds?.(countryHighlight(r.c));
      if (b) app.flyToBox?.(b);
      link.base(countryHighlight(r.c), { frame: true });
    },
  });
}

export const wbv = (c, code) => c?.wb?.[code]?.value ?? null;
export const wby = (c, code) => c?.wb?.[code]?.year ?? null;
