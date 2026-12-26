"""Write two pages per region next to web/index.html, so a map can be opened (and switched to) by a plain link instead
of a reload: <id>.html (English, the default) and <id>.ko.html (Korean). Both are index.html with
<html data-region="<id>"> and the region's title; the Korean page also has the page's static text in Korean (KO below:
every English string must be found in index.html, or this script stops). The JS reads <html lang> (web/js/i18n.js).

Every page, index.html included, also gets a list of the files the first frame waits for: the start-up modules (found by
following main.js's imports) and the region's start file (tools/pack_start.py). The browser then asks for all of them at
once instead of finding them one import level at a time, so rerun this after adding or removing a start-up module.

    uv run python tools/region_pages.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.core.regions import ALL  # noqa: E402

NAMES = {
    "world": ("World", "세계"), "neasia": ("Northeast Asia", "동북아시아"), "seasia": ("Southeast Asia", "동남아시아"),
    "southasia": ("South Asia", "남아시아"), "europe": ("Europe", "유럽"), "mideast": ("Middle East", "중동"), "africa": ("Africa", "아프리카"),
}

# (English in index.html, Korean on the .ko.html pages)
KO = [
    ("content=\"The real world, and Northeast Asia, Southeast Asia, South Asia, Europe, the Middle East and Africa, drawn like a 4X strategy map: hex terrain, cities with yields, lenses and resources, all from public data. The US map is Andrej Karpathy's original usaciv.\"",
     "content=\"세계 전체와 동북아·동남아·남아시아·유럽·중동·아프리카의 실제 데이터를 4X 전략 게임 지도처럼 그렸습니다: 육각형 지형, 산출량이 붙은 도시, 렌즈와 자원, 모두 공개 데이터로. 미국 지도는 Andrej Karpathy의 원작 usaciv.\""),
    ("content=\"eastciv\"",
     "content=\"세계 문명\""),
    ("content=\"The world as a strategy-game map\"",
     "content=\"아시아·유럽·중동·아프리카를 전략 게임 지도로\""),
    ("content=\"Real economic and terrain data drawn like a 4X strategy map (UN, GHSL, World Bank, ESA, USGS, Natural Earth). The US map is Andrej Karpathy's original usaciv.\"",
     "content=\"실제 경제·지형 데이터를 4X 전략 게임 지도처럼 그린 시각화 (UN, GHSL, 세계은행, ESA, USGS, Natural Earth). 미국은 Andrej Karpathy의 원작 usaciv.\""),
    ("title=\"Choose a map: World · NE Asia · SE Asia · South Asia · Europe · Middle East · Africa · USA (original)\"",
     "title=\"지도 고르기: 세계 · 동북아 · 동남아 · 남아시아 · 유럽 · 중동 · 아프리카 · 미국(원작)\""),
    ("<span class=\"brand-text\">World</span>",
     "<span class=\"brand-text\">세계</span>"),
    ("aria-label=\"Yields of the whole map\"",
     "aria-label=\"지역 전체 산출량\""),
    ("placeholder=\"Search cities &amp; provinces\"",
     "placeholder=\"도시·지역 검색\""),
    ("aria-label=\"Search cities and provinces (/ or Ctrl K)\"",
     "aria-label=\"도시와 지역 검색 (/ 또는 Ctrl K)\""),
    ("aria-label=\"Share this view\" title=\"Share: copy a link or download an image\"",
     "aria-label=\"이 화면 공유\" title=\"공유: 링크 복사 또는 이미지 저장\""),
    ("aria-label=\"Keyboard and mouse help\" title=\"Help (?)\"",
     "aria-label=\"키보드·마우스 도움말\" title=\"도움말 (?)\""),
    ("aria-label=\"Open the Almanac\" title=\"What every number means and where it comes from\"",
     "aria-label=\"연감 열기\" title=\"모든 숫자의 뜻과 출처\""),
    ("aria-label=\"Hex map of the world\"",
     "aria-label=\"세계 육각형 지도\""),
    ("aria-label=\"Details\"",
     "aria-label=\"자세히\""),
    ("aria-label=\"Choose a lens\"",
     "aria-label=\"렌즈 고르기\""),
    ("aria-label=\"Lens legend\"",
     "aria-label=\"렌즈 범례\""),
    ("aria-label=\"Map lenses\"",
     "aria-label=\"지도 렌즈\""),
    ("aria-label=\"Resources on tiles (R)\" title=\"Show or hide resources on tiles (R)\"",
     "aria-label=\"타일 위 자원 (R)\" title=\"타일 위 자원 보이기/숨기기 (R)\""),
    ("aria-label=\"Minimap: click to jump\"",
     "aria-label=\"미니맵: 눌러서 이동\""),
    ("aria-label=\"Show the minimap\"",
     "aria-label=\"미니맵 보기\""),
    ("aria-label=\"Search results\"",
     "aria-label=\"검색 결과\""),
    ("aria-label=\"Share\" hidden",
     "aria-label=\"공유\" hidden"),
    ("aria-label=\"Choose a map\" hidden",
     "aria-label=\"지도 고르기\" hidden"),
    ("aria-label=\"Report\"",
     "aria-label=\"전체 보고서\""),
    ("aria-label=\"Almanac\">",
     "aria-label=\"연감\">"),
    ("aria-label=\"Close the Almanac\"",
     "aria-label=\"연감 닫기\""),
    ("aria-label=\"Almanac pages\"",
     "aria-label=\"연감 목차\""),
    ("<div id=\"loading\">Surveying the land…</div>",
     "<div id=\"loading\">땅을 측량하는 중…</div>"),
    ("<button id=\"btn-lang\" class=\"btn\" lang=\"ko\" aria-label=\"한국어로 보기 (View in Korean)\" title=\"한국어로 보기 (View in Korean)\"></button>",
     "<button id=\"btn-lang\" class=\"btn\" lang=\"en\" aria-label=\"View in English (영어로 보기)\" title=\"View in English (영어로 보기)\"></button>"),
]


def page(src: str, rid: str, lang: str) -> str:
    en_name, ko_name = NAMES[rid]
    out = src.replace('<html lang="en">', f'<html lang="{lang}" data-region="{rid}">', 1)
    if lang == "ko":
        for en, ko in KO:
            if en not in out:
                raise SystemExit(f"tools/region_pages.py: not found in index.html: {en!r}")
            out = out.replace(en, ko)
        out = out.replace('<span class="brand-text">세계</span>', f'<span class="brand-text">{ko_name}</span>', 1)
        title = f"{ko_name} 문명 — 실제 데이터로 그린 전략 게임 지도"
    else:
        out = out.replace('<span class="brand-text">World</span>', f'<span class="brand-text">{en_name}</span>', 1)
        title = f"{en_name} as a strategy-game map — eastciv"
    out = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", out, count=1)
    return out.replace("<!doctype html>", "<!doctype html>\n<!-- Generated by tools/region_pages.py from index.html: edit index.html, then rerun. -->", 1)


IMPORT = re.compile(r'^\s*(?:import|export)\s[^;]*?from\s+"(\.[^"]+)"', re.M | re.S)
START_BLOCK = re.compile(r"(  <!-- start-up files .*?-->\n).*?(  <!-- /start-up files -->\n)", re.S)


def start_modules() -> list[str]:
    """The modules main.js needs before the first frame: its static imports, and snapshot.js, which main() waits for."""
    web = ROOT / "web"
    seen: dict[Path, None] = {}
    todo = [web / "js/main.js", web / "js/render/snapshot.js"]
    while todo:
        f = todo.pop(0).resolve()
        if f not in seen:
            seen[f] = None
            todo += [f.parent / spec for spec in IMPORT.findall(f.read_text())]
    return [f.relative_to(web.resolve()).as_posix() for f in seen]


def with_start_files(src: str, rid: str, lang: str) -> str:
    start = f"data/{rid}/start{'.en' if lang == 'en' else ''}.json"
    lines = [f'  <link rel="preload" as="fetch" crossorigin href="{start}">\n']
    lines += [f'  <link rel="modulepreload" href="{m}">\n' for m in start_modules()]
    out, n = START_BLOCK.subn(lambda m: m[1] + "".join(lines) + m[2], src)
    if n != 1:
        raise SystemExit("index.html: the start-up files block is missing")
    return out


def main() -> None:
    index = ROOT / "web" / "index.html"
    src = with_start_files(index.read_text(), "world", "en")
    index.write_text(src)
    for rid in ALL:
        for lang, name in (("en", f"{rid}.html"), ("ko", f"{rid}.ko.html")):
            (ROOT / "web" / name).write_text(with_start_files(page(src, rid, lang), rid, lang))
            print(f"web/{name}")


if __name__ == "__main__":
    main()
