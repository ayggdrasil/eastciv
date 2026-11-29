// The language of this page: English (the default) or Korean.
// Each map has an English page (<id>.html) and a Korean one (<id>.ko.html), both made by tools/region_pages.py from
// index.html; <html lang> says which. ?lang=ko or ?lang=en in the URL overrides it (for the dev server and old links).
//
// UI text: tr("한국어", "English") returns the string for this page's language (both are written next to each other in
// the code, so a change to one is seen beside the other).
// Data text: the pipeline writes Korean; tools/translate_data.py writes data/<region>/en.json, a table from every Korean
// string in that region's data to its English text, and translateData() swaps them in as each file loads (main.js).

function readLang() {
  const q = new URLSearchParams(location.search).get("lang");
  const v = q || document.documentElement.lang || "en";
  return /^ko/i.test(v) ? "ko" : "en";
}

export const LANG = readLang();
export const EN = LANG === "en";
document.documentElement.lang = LANG;

/** The UI string for this page's language. */
export const tr = (ko, en) => (EN ? en : ko);

const HANGUL = /[가-힣]/;

/**
 * A copy of `data` with every Korean string (values and object keys) replaced from `table` ({korean: english}).
 * `own` is optional, for this one file: {"@<top-level key>": {korean: english}} is read first under that key (a few
 * Korean words mean different things in different places, such as 나라 "country" as a lens name and Nara the Japanese
 * prefecture). Strings neither has stay as they are. Arrays of numbers are passed through untouched.
 */
export function translateData(data, table, own = null) {
  if (!table) return data;
  if (own && data && typeof data === "object" && !Array.isArray(data)) {
    const out = {};
    for (const k of Object.keys(data)) {
      const sub = own[`@${k}`];
      out[k] = sub ? translateData(data[k], { ...table, ...sub }) : translateData(data[k], table);
    }
    return out;
  }
  const swap = (s) => (HANGUL.test(s) ? table[s] ?? s : s);
  const walk = (x) => {
    if (typeof x === "string") return swap(x);
    if (x === null || typeof x !== "object") return x;
    if (Array.isArray(x)) {
      if (x.length && typeof x[0] === "number" && typeof x[x.length - 1] === "number") return x;
      for (let i = 0; i < x.length; i++) {
        const v = x[i];
        if (v !== null && typeof v === "object") x[i] = walk(v);
        else if (typeof v === "string") x[i] = swap(v);
      }
      return x;
    }
    const out = {};
    for (const k of Object.keys(x)) out[swap(k)] = walk(x[k]);
    return out;
  };
  return walk(data);
}

/** The page that shows region `id` in language `lang` (see the top of this file). */
export function pageFor(id, lang = LANG) {
  return `${id}${lang === "ko" ? ".ko" : ""}.html`;
}
