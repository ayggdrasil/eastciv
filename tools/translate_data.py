"""Write web/data/<region>/en.json: every Korean string in that region's data, with its English text.

The pipeline writes its text in Korean. English pages (web/js/i18n.js) load en.json and swap each Korean string (values
and object keys alike) for its English one as the data loads, so the same Korean string must always mean the same
English, and names that are keys (province names and short names) must stay unique. Sources, in order:

1. Names from the data itself: provinces (name_en), countries (en), cities (name_en), wonders and military
   installations (name_en). tools/i18n/names_en.json fixes or fills names (Korean → English).
2. Patterns for the strings the pipeline builds from parts (PATTERNS below), whose parts are translated in turn.
3. tools/i18n/phrases_en.json: fixed sentences (rules, notes, descriptions, labels), Korean → English.
4. tools/i18n/context_en.json: {file: {"@<top-level key>": {korean: english}}} for the few words that read differently
   in one part of a file (나라 is "Country" as a lens name but Nara, the Japanese city and prefecture, elsewhere);
   en.json keeps them per file and web/js/i18n.js applies them under that key only.

Strings none of these cover are listed (--missing writes them to a JSON file for translation) and left Korean.

    uv run python tools/translate_data.py                  # every region
    uv run python tools/translate_data.py world europe     # some
    uv run python tools/translate_data.py --missing out.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web" / "data"
I18N = Path(__file__).resolve().parent / "i18n"
HANGUL = re.compile(r"[가-힣]")
REGIONS = ["world", "neasia", "seasia", "southasia", "europe", "mideast", "africa"]

# Words dropped from an English province name to make its short form (the map label when the full name does not fit,
# and the key other files use). Order matters: longer phrases first.
SHORT_DROP = [
    r"^Autonomous Republic of ", r"^Republic of ", r"^Federation of ", r"^Kingdom of ", r"^Province of ", r"^State of ",
    r"^Region of ", r"^Department of ", r"^Governorate of ", r"^Municipality of ", r"^City of ",
    r" Special Administrative Region$", r" Special Capital Region$", r" Special Region$", r" Metropolitan City$",
    r" Special Self-Governing (Province|City)$", r" Special City$", r" Autonomous Okrug$", r" Autonomous Oblast$",
    r" Autonomous Region$", r" Autonomous Province$", r" Autonomous Community$", r" Autonomous City$", r" Capital Territory$",
    r" Capital District$", r" Federal District$", r" Federal Territory$", r" Union Territory$", r" Economic Prefecture$",
    r" Voivodeship$", r" Governorate$", r" Prefecture$", r" Province$", r" Oblast$", r" Krai$", r" Kray$",
    r" Region$", r" Department$", r" District$", r" Republic$", r" State$", r" County$", r" Division$",
    r" Municipality$", r" Territory$", r" Emirate$", r" Canton$", r" Wilaya$", r" Vilayet$", r" Velayat$",
]

DISTRICT_LABEL = {
    "항만": "Harbor", "산업 지구": "Industrial zone", "유산 관광지": "Heritage site", "극장가": "Theater square",
    "학원 지구": "Campus", "상업 중심지": "Commercial hub", "댐·발전소": "Aqueduct & dam", "비행장": "Aerodrome",
    "주둔지": "Encampment", "요새": "Fortress", "정부 청사 지구": "Government plaza", "수도": "Capital",
}
SECTOR = {"1": "agriculture", "2": "industry", "3": "services"}


def has_ko(s: str) -> bool:
    return bool(HANGUL.search(s))


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


class Translator:
    def __init__(self, region: str, phrases: dict, names_fix: dict):
        self.region = region
        self.phrases = phrases
        self.names: dict[str, str] = {}
        self.data = {p.stem: json.loads(p.read_text()) for p in sorted((WEB / region).glob("*.json")) if p.stem != "en"}
        self._build_names(names_fix)
        self.missing: Counter = Counter()
        self._memo: dict[str, str | None] = {}

    # --- names ------------------------------------------------------------------------------------------------------
    def _build_names(self, fix: dict) -> None:
        d = self.data
        nation = d.get("nation", {})
        countries = nation.get("countries", []) or d.get("world", {}).get("countries", [])
        country_en = {c["iso3"]: (c.get("en") or c["iso3"]) for c in countries}
        cities = d.get("cities", [])
        city_en = {}
        for c in cities:
            if c.get("name") and c.get("name_en"):
                city_en.setdefault(c["name"], c["name_en"])
        towns = {(c.get("name"), c.get("country")) for c in cities}
        states = d.get("states") or d.get("world", {}).get("states", [])

        names: dict[str, str] = {}
        # Countries: full and short Korean names → English.
        for c in countries:
            en = c.get("en") or c["iso3"]
            for k in ("name", "short"):
                if c.get(k) and has_ko(c[k]):
                    names.setdefault(c[k], en)

        # Provinces: names and short names must stay unique in English.
        def short_of(en: str) -> str:
            s = en
            for pat in SHORT_DROP:
                t = re.sub(pat, "", s)
                if t and t != s:
                    s = t
                    break
            return s.strip() or en

        full, short = {}, {}
        for st in states:
            ko_name, ko_abbr = st.get("name"), st.get("abbr")
            en = fix.get(ko_name) or st.get("name_en") or country_en.get(st.get("fips"), "")
            if st.get("type") == "Country" or st.get("fips") == st.get("country"):
                en = country_en.get(st.get("country"), en)
            if not en:
                continue
            # A province named like its own city in Korean shares one string with it: "Kano" and "Madrid" suit both,
            # "Kano State" and "Community of Madrid" do not suit the city.
            town = city_en.get(ko_name) if (ko_name, st.get("country")) in towns else None
            if town and ko_name not in fix and town in en:
                en = town
            if ko_name:
                full[ko_name] = (en, st)
            if ko_abbr:
                short[ko_abbr] = (fix.get(ko_abbr) or (en if st.get("type") == "Country" else short_of(en)), st)

        def unique(table: dict, kind: str) -> dict:
            out = {k: v[0] for k, v in table.items()}
            by_en = defaultdict(list)
            for k, en in out.items():
                by_en[en].append(k)
            for en, kos in by_en.items():
                if len(kos) < 2:
                    continue
                cs = {table[k][1].get("country") for k in kos}
                for k in kos:
                    st = table[k][1]
                    if len(cs) > 1:
                        out[k] = f"{en} ({country_en.get(st.get('country'), st.get('country'))})"
                    else:
                        out[k] = f"{en} ({st.get('type') or st.get('fips')})"
            left = [en for en, n in Counter(out.values()).items() if n > 1]
            if left:
                raise SystemExit(f"{self.region}: province {kind} still repeat in English: {left[:10]}")
            return out

        full_en, short_en = unique(full, "names"), unique(short, "short names")
        # A Korean string that is both a province's name and another's short name would need two English texts.
        for k in set(full_en) & set(short_en):
            if full_en[k] != short_en[k] and full[k][1] is not short[k][1]:
                print(f"  note: {k!r} is a province name and another's short name; using the name", file=sys.stderr)
        names.update(short_en)
        names.update(full_en)

        # Cities, wonders, installations (never overriding a province or country).
        def add(ko, en):
            if ko and en and has_ko(ko) and not has_ko(en):
                names.setdefault(ko, en)

        for k, v in city_en.items():
            add(k, v)
        for c in countries:
            cap = c.get("capital")
            if cap and has_ko(cap) and cap in city_en:
                add(cap, city_en[cap])
        for wd in d.get("wonders", {}).get("wonders", []):
            add(wd.get("name"), wd.get("name_en"))
            if wd.get("short") and wd.get("name_en"):
                en = wd["name_en"]
                add(wd["short"], en if len(en) <= 26 or not wd["short"].endswith("…") else en[:24].rstrip(" ,:;-") + "…")
        for it in d.get("military", {}).get("installations", []):
            add(it.get("name"), it.get("name_en"))
        for k, v in fix.items():
            names[k] = v
        self.names = names

    # --- strings ----------------------------------------------------------------------------------------------------
    def t(self, s: str) -> str | None:
        """English for s, or None (memoised: list splitting asks for the same parts many times)."""
        if not has_ko(s):
            return s
        if s in self._memo:
            return self._memo[s]
        self._memo[s] = None  # a string never translates through itself
        out = self._t(s)
        self._memo[s] = out
        return out

    def _t(self, s: str) -> str | None:
        if s in self.names:
            return self.names[s]
        if s in self.phrases:
            return self.phrases[s]
        for pat, fn in PATTERNS:
            m = pat.match(s)
            if m:
                out = fn(self, m)
                if out is not None:
                    return out
        return self._split(s)

    def _split(self, s: str) -> str | None:
        """A list joined by ", " or " · " whose runs of parts each translate (names may hold the separator)."""
        for sep in (", ", " · ", "·"):
            parts = s.split(sep)
            if len(parts) < 2 or len(parts) > 60:
                continue
            n = len(parts)
            best: list[str | None] = [None] * (n + 1)
            best[0] = ""
            for i in range(1, n + 1):
                for j in range(i - 1, -1, -1):
                    if best[j] is None:
                        continue
                    seg = sep.join(parts[j:i])
                    if seg == s:
                        continue
                    en = self.t(seg) if seg.strip() else seg
                    if en is not None:
                        best[i] = en if j == 0 else best[j] + (", " if sep == ", " else " · ") + en
                        break
            if best[n] is not None:
                return best[n]
        return None

    def g(self, s: str | None) -> str | None:
        return None if s is None else self.t(s)

    def run(self, context: dict) -> tuple[dict, dict]:
        """({korean: english} for the whole region, {file: {korean: english}} where a file reads a word differently)."""
        by_file: dict[str, set[str]] = defaultdict(set)

        def walk(x, found):
            if isinstance(x, str):
                if has_ko(x):
                    found.add(x)
            elif isinstance(x, dict):
                for k, v in x.items():
                    if has_ko(k):
                        found.add(k)
                    walk(v, found)
            elif isinstance(x, list):
                if x and isinstance(x[0], (int, float)) and isinstance(x[-1], (int, float)):
                    return
                for v in x:
                    walk(v, found)

        for name, v in self.data.items():
            walk(v, by_file[name])
        found = set().union(*by_file.values())
        out = {}
        for s in sorted(found):
            en = self.t(s)
            if en is None or has_ko(en):
                self.missing[s] += 1
            else:
                out[s] = en
        files = {}
        for name, subs in context.items():
            own = {key: {k: v for k, v in table.items() if k in by_file.get(name, ()) and out.get(k) != v}
                   for key, table in subs.items()}
            own = {key: t for key, t in own.items() if t}
            if own:
                files[name] = own
        # Words that are both a name and a phrase: the name wins in the shared table; say so, so a file can differ.
        for s in sorted(found & set(self.names) & set(self.phrases)):
            if self.names[s] != self.phrases[s] and not any(s in t for subs in context.values() for t in subs.values()):
                print(f"  {self.region}: {s!r} is the name {self.names[s]!r} and the phrase {self.phrases[s]!r}", file=sys.stderr)
        return out, files


def P(regex: str):
    return re.compile(regex + r"\Z")


def _join(*xs):
    return None if any(x is None for x in xs) else "".join(xs)


def _since(tr, m):
    who = "operator unknown" if m[1] == "운영사 미상" else tr.g(m[1])
    return _join(who, f", in service since {m[2]}")


def _sector(tr, m):
    base = f"province's {SECTOR.get(m[1], m[1])} share is {m[2]}× the country's"
    return base if not m[3] else _join(base, " · ", tr.g(m[3]))


def _district(tr, m):
    return _join(DISTRICT_LABEL[m[1]], ": ", tr.g(m[2]))


def _metro(tr, m):
    return _join(tr.g(m[1]), " metro area · ", tr.g(m[2]), ", ", tr.g(m[3]))


def _more(tr, m):
    n = int(m[2])
    return _join(tr.g(m[1]), f" and {n} more")


PATTERNS = [
    (P(r"위키데이터 (Q\d+)"), lambda tr, m: f"Wikidata {m[1]}"),
    (P(r"(.+) · 위키데이터 (Q\d+)"), lambda tr, m: _join(tr.g(m[1]), f" · Wikidata {m[2]}")),
    (P(r"(.+?) 도시권 · (.+), ([^,]+)"), _metro),
    (P(r"(.+), (\d{4})년 가동"), _since),
    (P(r"(.+) 외 (\d+)곳"), _more),
    (P(r"(" + "|".join(map(re.escape, DISTRICT_LABEL)) + r"): (.+)"), _district),
    (P(r"성·도의 (\d)차 산업 비중이 나라의 ([\d.]+)배(?: · (.+))?"), _sector),
    (P(r"세계은행 (.+) 국가 비중 (\d{4})"), lambda tr, m: _join("World Bank national shares, ", tr.g(m[1]), f", {m[2]}")),
    (P(r"(.+)의 논"), lambda tr, m: _join("Paddy fields of ", tr.g(m[1]))),
    (P(r"박물관·미술관 (\d+)곳"), lambda tr, m: f"{m[1]} museums and galleries"),
    (P(r"대학 (\d+)곳"), lambda tr, m: f"{m[1]} universit{'y' if m[1] == '1' else 'ies'}"),
    (P(r"1인당 GDP가 나라 평균의 ([\d.]+)배"), lambda tr, m: f"GDP per person {m[1]}× the national average"),
    (P(r"관개 농지 (\d+)%"), lambda tr, m: f"{m[1]}% irrigated cropland"),
    (P(r"발전소 (\d+)곳 합계"), lambda tr, m: f"total of {m[1]} plants"),
    (P(r"(\d)차 산업 비중"), lambda tr, m: f"{SECTOR.get(m[1], m[1]).capitalize()} share"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("regions", nargs="*", default=REGIONS)
    ap.add_argument("--missing", type=Path, help="write the untranslated strings here (JSON: {korean: count})")
    args = ap.parse_args()
    phrases = load(I18N / "phrases_en.json")
    names_fix = load(I18N / "names_en.json")
    context = load(I18N / "context_en.json")
    missing: Counter = Counter()
    for r in args.regions:
        tr = Translator(r, phrases, names_fix)
        out, files = tr.run(context)
        doc = {"version": 1, "region": r, "strings": out, "files": files}
        text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
        # A few source names carry U+FFFD (broken bytes upstream, e.g. "K\ufffdthen" in WRI); keep it as an escape.
        (WEB / r / "en.json").write_text(text.replace("\ufffd", "\\ufffd"))
        size = (WEB / r / "en.json").stat().st_size
        print(f"web/data/{r}/en.json: {len(out):,} strings, {size / 1e6:.1f} MB; untranslated {len(tr.missing):,}")
        missing.update(tr.missing)
    if args.missing:
        args.missing.write_text(json.dumps(dict(missing.most_common()), ensure_ascii=False, indent=1))
        print(f"{args.missing}: {len(missing):,} untranslated strings")


if __name__ == "__main__":
    main()
