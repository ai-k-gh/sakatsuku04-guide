#!/usr/bin/env python3
"""Build the static GitHub Pages site from content/*.md.

The Markdown in content/ is the only source of game facts. This script
converts it to HTML and adds navigation chrome. It does not add stats,
formulas, or cheat lines that are not already in those files.
"""

from __future__ import annotations

import re
import struct
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
IMAGES = ROOT / "images"

LINK_MAP = {
    "01-overview.md": "overview.html",
    "02-management.md": "management.html",
    "03-training-development.md": "training.html",
    "04-transfers.md": "transfers.html",
    "05-formation-tactics.md": "formations.html",
    "06-league-cups.md": "league.html",
    "07-pitfalls.md": "pitfalls.html",
    "08-cheats-secrets.md": "cheats.html",
    "09-sponsors-study-abroad.md": "sponsors-study-abroad.html",
    "SOURCES.md": "sources.html",
    "IMAGES.md": "credits.html",
    "README.md": "index.html",
}

# Order is the reading order used by the chapter rail and pager.
PAGES = [
    {
        "src": "README.md",
        "out": "index.html",
        "nav": "開局",
        "group": "閱讀",
    },
    {
        "src": "01-overview.md",
        "out": "overview.html",
        "nav": "概論",
        "group": "閱讀",
    },
    {
        "src": "02-management.md",
        "out": "management.html",
        "nav": "經營",
        "group": "閱讀",
    },
    {
        "src": "03-training-development.md",
        "out": "training.html",
        "nav": "育成",
        "group": "閱讀",
    },
    {
        "src": "09-sponsors-study-abroad.md",
        "out": "sponsors-study-abroad.html",
        "nav": "贊助商、留學同集訓",
        "group": "閱讀",
    },
    {
        "src": "04-transfers.md",
        "out": "transfers.html",
        "nav": "轉會",
        "group": "閱讀",
    },
    {
        "src": "05-formation-tactics.md",
        "out": "formations.html",
        "nav": "陣式",
        "group": "閱讀",
    },
    {
        "src": "06-league-cups.md",
        "out": "league.html",
        "nav": "聯賽",
        "group": "閱讀",
    },
    {
        "src": "07-pitfalls.md",
        "out": "pitfalls.html",
        "nav": "陷阱",
        "group": "閱讀",
    },
    {
        "src": "08-cheats-secrets.md",
        "out": "cheats.html",
        "nav": "秘技",
        "group": "閱讀",
        "risk": True,
    },
    {
        "src": "SOURCES.md",
        "out": "sources.html",
        "nav": "來源",
        "group": "參考",
    },
    {
        "src": "IMAGES.md",
        "out": "credits.html",
        "nav": "圖片",
        "group": "參考",
    },
]

SITE = "https://ai-k-gh.github.io/sakatsuku04-guide/"
UNCERTAIN_KEYS = (
    "不肯定",
    "不詳",
    "未經",
    "無法實機",
    "單一來源",
    "單一攻略",
    "單一維基",
    "未獨立核實",
    "唔保證",
    "無法逐格核對",
    "未能逐條",
    "未逐條",
    "沒有共識",
)


def jpeg_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()
    i = 2
    while i < len(data) - 8:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            return width, height
        if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > len(data):
            break
        seglen = struct.unpack(">H", data[i + 2 : i + 4])[0]
        i += 2 + seglen
    return None


def rewrite_links(text: str) -> str:
    for src, dest in LINK_MAP.items():
        text = text.replace(f"]({src})", f"]({dest})")
        text = text.replace(f"]({src}#", f"]({dest}#")
    return text


def convert_markdown(text: str) -> str:
    return markdown.markdown(
        rewrite_links(text),
        extensions=["tables", "fenced_code", "sane_lists"],
        output_format="html",
    )


def add_class(tag: Tag, name: str) -> None:
    classes = tag.get("class", [])
    if name not in classes:
        classes.append(name)
        tag["class"] = classes


def enhance(fragment: str) -> BeautifulSoup:
    soup = BeautifulSoup(fragment, "html.parser")
    body = soup.body if soup.body else soup

    seen_img = False
    for img in list(body.find_all("img")):
        if img.find_parent("figure"):
            continue
        src = img.get("src", "")
        if src.startswith(("http://", "https://", "//")):
            raise SystemExit(f"refusing external image: {src}")
        img["decoding"] = "async"
        img["loading"] = "eager" if not seen_img else "lazy"
        seen_img = True
        size = jpeg_size(IMAGES / Path(src).name) if src.startswith("images/") else None
        if size:
            img["width"] = str(size[0])
            img["height"] = str(size[1])
        parent = img.parent if isinstance(img.parent, Tag) else None
        figure = soup.new_tag("figure")
        if (
            parent
            and parent.name == "p"
            and parent.get_text(strip=True) == ""
            and len(parent.find_all("img")) == 1
        ):
            parent.insert_before(figure)
            figure.append(img)
            nxt = parent.find_next_sibling()
            if not parent.get_text(strip=True) and not parent.find(["img", "a", "em", "strong"]):
                parent.decompose()
            if isinstance(nxt, Tag) and nxt.name == "p" and _is_caption(nxt):
                cap = soup.new_tag("figcaption")
                for child in list(nxt.contents):
                    cap.append(child.extract())
                figure.append(cap)
                nxt.decompose()
        else:
            img.wrap(figure)

    for table in list(body.find_all("table")):
        block = soup.new_tag("div")
        block["class"] = ["table-block"]
        hint = soup.new_tag("p")
        hint["class"] = ["table-hint"]
        hint.string = "表格可以左右撥。"
        scroll = soup.new_tag("div")
        scroll["class"] = ["table-scroll"]
        table.wrap(scroll)
        scroll.insert_before(block)
        block.append(hint)
        block.append(scroll.extract())

    for pre in body.find_all("pre"):
        add_class(pre, "code-scroll")

    for el in body.find_all(["p", "li"]):
        text = el.get_text(" ", strip=True)
        if "風險" in text:
            add_class(el, "note-risk")
        elif any(key in text for key in UNCERTAIN_KEYS):
            add_class(el, "note-uncertain")

    for index, heading in enumerate(body.find_all(["h2", "h3"]), start=1):
        if not heading.get("id"):
            heading["id"] = f"s{index}"

    for anchor in body.find_all("a"):
        href = anchor.get("href", "")
        if href.startswith(("http://", "https://")):
            anchor["target"] = "_blank"
            anchor["rel"] = ["noopener", "noreferrer"]

    insert_toc(body)
    return body


def _is_caption(tag: Tag) -> bool:
    if tag.find("img"):
        return False
    emphasis = tag.find_all(["em", "i"])
    if len(emphasis) != 1:
        return False
    return tag.get_text(strip=True) == emphasis[0].get_text(strip=True)


def inner_html(body: BeautifulSoup) -> str:
    return "".join(str(child) for child in body.contents).strip()


def anchor_source_items(body: BeautifulSoup) -> None:
    """Give each bibliography item a stable sources.html anchor."""
    for ol in body.find_all("ol"):
        if ol.find_parent(class_="page-toc"):
            continue
        try:
            start = int(ol.get("start") or 1)
        except ValueError:
            start = 1
        for offset, item in enumerate(ol.find_all("li", recursive=False)):
            item["id"] = f"src-{start + offset}"


def first_heading(body: BeautifulSoup) -> str:
    heading = body.find(["h1", "h2"])
    if heading:
        return heading.get_text(" ", strip=True)
    return "育成足球04"


def plain_lead(body: BeautifulSoup) -> str:
    for p in body.find_all("p"):
        if p.find("img") or "table-hint" in p.get("class", []):
            continue
        text = " ".join("".join(str(piece) for piece in p.strings).split())
        if text:
            return text
    return ""


def insert_toc(body: BeautifulSoup) -> None:
    html = toc_html(body)
    if not html:
        return
    details = BeautifulSoup(html, "html.parser").find("details")
    if details is None:
        return
    heading = body.find("h1")
    if heading:
        heading.insert_after(details)
    else:
        body.insert(0, details)


def toc_html(body: BeautifulSoup) -> str:
    items = []
    for heading in body.find_all("h2"):
        hid = heading.get("id")
        if not hid:
            continue
        items.append(
            f'<li><a href="#{hid}">{escape(heading.get_text(" ", strip=True))}</a></li>'
        )
    if len(items) < 2:
        return ""
    return (
        '<details class="page-toc"><summary>本頁目錄</summary><ol>'
        + "".join(items)
        + "</ol></details>"
    )


def escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def rail(current: str) -> str:
    links = []
    for page in PAGES:
        current_attr = ' aria-current="page"' if page["out"] == current else ""
        links.append(
            f'<a href="{page["out"]}"{current_attr}>{escape(page["nav"])}</a>'
        )
    return '<nav class="rail" aria-label="章節">' + "".join(links) + "</nav>"


def sheet(current: str) -> str:
    groups: dict[str, list[str]] = {}
    for page in PAGES:
        current_attr = ' aria-current="page"' if page["out"] == current else ""
        groups.setdefault(page["group"], []).append(
            f'<a href="{page["out"]}"{current_attr}>{escape(page["nav"])}</a>'
        )
    blocks = []
    for name, links in groups.items():
        blocks.append(
            f'<p class="sheet-label">{escape(name)}</p><div class="sheet-links">{"".join(links)}</div>'
        )
    return (
        '<div id="site-nav" class="sheet" hidden>'
        '<div class="sheet-panel" role="dialog" aria-modal="true" aria-label="目錄">'
        '<div class="sheet-head"><strong>目錄</strong>'
        '<button type="button" class="sheet-close" data-close-nav>關閉</button></div>'
        + "".join(blocks)
        + "</div></div>"
    )


def pager(index: int) -> str:
    prev_link = ""
    next_link = ""
    if index > 0:
        prev_page = PAGES[index - 1]
        prev_link = (
            f'<a class="pager-link" rel="prev" href="{prev_page["out"]}">'
            f'<span>上一頁</span><strong>{escape(prev_page["nav"])}</strong></a>'
        )
    else:
        prev_link = '<span class="pager-link is-empty"></span>'
    if index < len(PAGES) - 1:
        next_page = PAGES[index + 1]
        next_link = (
            f'<a class="pager-link pager-next" rel="next" href="{next_page["out"]}">'
            f'<span>下一頁</span><strong>{escape(next_page["nav"])}</strong></a>'
        )
    else:
        next_link = '<span class="pager-link is-empty"></span>'
    return f'<nav class="pager" aria-label="前後頁">{prev_link}{next_link}</nav>'


def risk_banner() -> str:
    return """<aside class="risk-banner">
  <p><strong>唔係預設打法。</strong>呢頁只紀錄查到、而且來源有標明屬呢一版嘅小技同改造碼。改存檔、外置金手指、重置亂數都可能弄壞存檔；機種同 PAR 版本報告好亂，呢度無法實機覆核。本站唔提供 ROM、ISO、盜版下載或破解檔，亦唔會臆造密碼。</p>
</aside>"""


def gallery_from_images_md(text: str) -> str:
    """Show every local JPEG listed in IMAGES.md. Captions come from that table."""
    rows = []
    for line in text.splitlines():
        if not line.startswith("| `images/"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        filename = cells[0].strip("`")
        source = cells[1]
        credit = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cells[2])
        credit_href = ""
        match = re.search(r"\((https?://[^)]+)\)", cells[2])
        if match:
            credit_href = match.group(1)
        use = cells[4]
        src_match = re.search(r"https?://\S+", source)
        source_href = src_match.group(0).rstrip(")") if src_match else ""
        rows.append((filename, source_href, credit, credit_href, use))
    if len(rows) != 31:
        raise SystemExit(f"expected 31 image rows in IMAGES.md, found {len(rows)}")
    figures = []
    for filename, source_href, credit, credit_href, use in rows:
        path = IMAGES / Path(filename).name
        if not path.is_file():
            raise SystemExit(f"missing local image {filename}")
        size = jpeg_size(path)
        size_attr = f' width="{size[0]}" height="{size[1]}"' if size else ""
        credit_html = escape(credit)
        if credit_href:
            credit_html = (
                f'<a href="{escape(credit_href)}" target="_blank" rel="noopener noreferrer">{escape(credit)}</a>'
            )
        source_html = ""
        if source_href:
            source_html = (
                f' <a href="{escape(source_href)}" target="_blank" rel="noopener noreferrer">檔案出處</a>'
            )
        figures.append(
            "<figure>"
            f'<img src="{escape(filename)}" alt="{escape(use)}"{size_attr} decoding="async" loading="lazy">'
            f"<figcaption>{escape(use)} {credit_html}{source_html}</figcaption>"
            "</figure>"
        )
    return (
        '<section class="gallery" aria-labelledby="local-gallery">'
        '<h2 id="local-gallery">本地圖庫</h2>'
        "<p>下面每張圖都放喺本站 <code>images/</code>，用相對路徑顯示。出處網址只係文字連結，圖片唔會熱鏈去 GAME Watch、RCGS 或其他外站。</p>"
        + "".join(figures)
        + "</section>"
    )


def render_page(page: dict, index: int, article: str, title: str, description: str, extra: str) -> str:
    desc = description.replace("\n", " ").strip()
    if len(desc) > 160:
        desc = desc[:157] + "…"
    banner = risk_banner() if page.get("risk") else ""
    canonical = SITE if page["out"] == "index.html" else SITE + page["out"]
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · 育成足球04</title>
  <meta name="description" content="{escape(desc)}">
  <meta name="theme-color" content="#0f4c3a">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" href="favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="css/style.css">
</head>
<body>
  <a class="skip" href="#content">跳到正文</a>
  <header class="dock">
    <a class="brand" href="index.html">育成足球<span>04</span></a>
    <p class="dock-note">PS2 · 2004</p>
    <button type="button" class="menu-btn" aria-expanded="false" aria-controls="site-nav">目錄</button>
  </header>
  {rail(page["out"])}
  {sheet(page["out"])}
  <main id="content" class="wrap">
    {banner}
    <article class="prose">
      {article}
    </article>
    {extra}
    {pager(index)}
  </main>
  <footer class="site-footer">
    <div class="wrap">
      <p>K Mok 嘅非官方球迷攻略。遊戲著作權屬 SEGA／Smilebit（2004）。本站同 SEGA 無隸屬關係，亦唔係官方攻略。</p>
      <p>只限 PlayStation 2《Jリーグ プロサッカークラブをつくろう!'04》（育成足球04／創造球會04，系列通稱サカつく）。唔好同《新創造球會2026》或其他年份撈亂。唔提供 ROM、ISO、盜版下載或破解檔。</p>
      <p>正文整理：Grok Bot，2026年12月1日（香港時間）；攻略書書目補入於 2026年12月4日。不肯定嘅數字同玩家說法已喺正文標明，請一併睇來源。</p>
      <p><a href="sources.html">主要來源</a> · <a href="credits.html">圖片出處</a> · <a href="https://github.com/ai-k-gh/sakatsuku04-guide">GitHub 倉庫</a></p>
    </div>
  </footer>
  <script src="js/nav.js"></script>
</body>
</html>
"""


RAW_URL = re.compile(r"https?://", re.I)
IMAGE_URL = re.compile(r"https?://[^\s\"'<>]+\.(?:jpe?g|png|gif|webp)\b", re.I)


def article_halves(html: str) -> tuple[str, str]:
    """Split a chapter article at the final bottom source list."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("article.prose")
    if article is None:
        raise SystemExit("page is missing article.prose")
    before: list[str] = []
    after: list[str] = []
    seen = False
    for child in article.children:
        if (
            not seen
            and isinstance(child, Tag)
            and child.name in ("h2", "h3")
            and child.get_text(" ", strip=True) == "來源"
        ):
            seen = True
        (after if seen else before).append(str(child))
    return "".join(before), "".join(after)


def enforce_chapter_citations(html: str, out_name: str) -> None:
    """Chapter bodies name sources only. Full URLs stay in the bottom list.

    Image captions may keep a short credit. Raw http(s) text, and any link
    that leaves the site, are rejected before the bottom「來源」heading.
    A linked source name in that region must point at sources.html.
    """
    if out_name == "credits.html":
        return
    if IMAGE_URL.search(html):
        raise SystemExit(f"image URL outside the credits page: {out_name}")
    if out_name == "sources.html":
        return
    before, after = article_halves(html)
    if RAW_URL.search(before):
        raise SystemExit(f"{out_name} has a raw URL before the bottom source list")
    before_soup = BeautifulSoup(before, "html.parser")
    for anchor in before_soup.find_all("a"):
        href = anchor.get("href", "")
        if href.startswith(("http://", "https://", "//")):
            raise SystemExit(f"{out_name} mid-page link leaves the site: {href}")
    article = BeautifulSoup(html, "html.parser").select_one("article.prose")
    if article is None:
        raise SystemExit(f"{out_name} missing article")
    for caption in article.find_all("figcaption"):
        if RAW_URL.search(str(caption)):
            raise SystemExit(f"{out_name} image caption contains a raw URL")
    if after:
        after_soup = BeautifulSoup(after, "html.parser")
        later = after_soup.find_all(["h2", "h3"])
        if len(later) > 1:
            raise SystemExit(f"{out_name} has another heading after 來源")


def main() -> None:
    for page_index, page in enumerate(PAGES):
        source = (CONTENT / page["src"]).read_text(encoding="utf-8")
        body = enhance(convert_markdown(source))
        if page["out"] == "sources.html":
            anchor_source_items(body)
        title = first_heading(body)
        description = plain_lead(body) or title
        extra = ""
        if page["out"] == "credits.html":
            extra = gallery_from_images_md(source)
        html = render_page(page, page_index, inner_html(body), title, description, extra)
        if re.search(r"<img[^>]+src=[\"']https?:", html):
            raise SystemExit(f"external image hotlink in {page['out']}")
        enforce_chapter_citations(html, page["out"])
        (ROOT / page["out"]).write_text(html + "\n", encoding="utf-8")
        print(f"wrote {page['out']}")


if __name__ == "__main__":
    main()
