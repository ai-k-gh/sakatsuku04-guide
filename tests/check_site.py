#!/usr/bin/env python3
"""Static checks for the generated 育成足球04 site."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html",
    "overview.html",
    "management.html",
    "training.html",
    "sponsors-study-abroad.html",
    "transfers.html",
    "formations.html",
    "league.html",
    "pitfalls.html",
    "cheats.html",
    "sources.html",
    "credits.html",
]
# Game chapters. Full foreign URLs may appear only in the bottom「來源」list.
CHAPTER_PAGES = [
    name for name in PAGES if name not in ("sources.html", "credits.html")
]
REQUIRED_TERMS = [
    "プレイスタイル",
    "フォーメーションコンボ",
    "油野茂一",
    "ジャバン",
    "カナリアスタイル",
    "ニューイヤーカップ",
    "Jリーグ プロサッカークラブをつくろう!'04",
    "SLPM-65530",
    "5 億日圓",
]
FORBIDDEN_HOTLINK = re.compile(r"<img\b[^>]*\bsrc=[\"'](?:https?:)?//", re.I)
RAW_URL = re.compile(r"https?://", re.I)
IMAGE_URL = re.compile(r"https?://[^\s\"'<>]+\.(?:jpe?g|png|gif|webp)\b", re.I)
PIRACY = ("rom download", ".iso", "破解光碟下載", "盜版下載連結")
NOTES_NAME = "sakatsuku04-sponsor-ryugaku-notes.md"


def fail(message: str) -> None:
    print("FAIL:", message)
    raise SystemExit(1)


def fence_blocks(text: str) -> list[str]:
    blocks = re.findall(r"```\n(.*?)```", text, flags=re.S)
    return [block.strip("\n") for block in blocks]


def article_halves(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("article.prose")
    if article is None:
        fail("page is missing article.prose")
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


def rail_labels(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    rail = soup.select_one("nav.rail")
    if rail is None:
        fail("missing chapter rail")
    return [link.get_text(strip=True) for link in rail.find_all("a")]


def main() -> None:
    images = sorted((ROOT / "images").glob("*.jpg"))
    if len(images) != 31:
        fail(f"expected 31 jpegs, found {len(images)}")
    for image in images:
        if image.read_bytes()[:3] != b"\xff\xd8\xff":
            fail(f"not a jpeg: {image.name}")

    html_blobs = []
    for name in PAGES:
        path = ROOT / name
        if not path.is_file():
            fail(f"missing page {name}")
        text = path.read_text(encoding="utf-8")
        html_blobs.append(text)
        if 'lang="zh-Hant"' not in text:
            fail(f"{name} missing zh-Hant")
        if FORBIDDEN_HOTLINK.search(text):
            fail(f"{name} has an external image")
        if "sakatsuku2026" in text.lower():
            fail(f"{name} mentions the other repository")
        for bad in PIRACY:
            if bad in text.lower():
                fail(f"{name} contains piracy string {bad}")
        soup = BeautifulSoup(text, "html.parser")
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if not src.startswith("images/"):
                fail(f"{name} image not relative: {src}")
            if not (ROOT / src).is_file():
                fail(f"{name} missing file for {src}")
            if not img.get("alt"):
                fail(f"{name} image without alt: {src}")

    combined = "\n".join(html_blobs)
    for term in REQUIRED_TERMS:
        if term not in combined:
            fail(f"missing source term: {term}")
    if "新創造球會2026" not in combined:
        fail("version warning about 2026 was dropped")
    if "SEGA／Smilebit" not in combined:
        fail("copyright notice missing")
    if "無法實機覆核" not in (ROOT / "cheats.html").read_text(encoding="utf-8"):
        fail("cheat page lost the unverified warning")
    if "唔係預設" not in (ROOT / "cheats.html").read_text(encoding="utf-8"):
        fail("cheat page lost the not-default warning")
    if "ROM、ISO" not in (ROOT / "cheats.html").read_text(encoding="utf-8"):
        fail("cheat page lost the no-ROM warning")

    source_codes = fence_blocks((ROOT / "content" / "08-cheats-secrets.md").read_text(encoding="utf-8"))
    page_codes = []
    soup = BeautifulSoup((ROOT / "cheats.html").read_text(encoding="utf-8"), "html.parser")
    for pre in soup.find_all("pre"):
        page_codes.append(pre.get_text().strip("\n"))
    if source_codes != page_codes:
        fail(
            f"cheat code blocks changed: source {len(source_codes)} html {len(page_codes)}"
        )
    if len(source_codes) < 8:
        fail("expected the published PAR blocks to survive")

    used = set()
    for text in html_blobs:
        used.update(re.findall(r"images/[a-z0-9-]+\.jpg", text))
    expected = {f"images/{path.name}" for path in images}
    missing = expected - used
    if missing:
        fail(f"images never referenced: {sorted(missing)}")

    credits = (ROOT / "credits.html").read_text(encoding="utf-8")
    if credits.count("<img ") < 31:
        fail("credits page should show every local image")
    if "game.watch.impress.co.jp" not in credits or "collection.rcgs.jp" not in credits:
        fail("image credit URLs missing")
    if not IMAGE_URL.search(credits):
        fail("image credit page should keep the image file URLs")

    if list(ROOT.rglob(NOTES_NAME)):
        fail("coordinator notes file must not be published")

    sponsor = (ROOT / "sponsors-study-abroad.html").read_text(encoding="utf-8")
    for phrase in (
        "限界突破型",
        "実能力型",
        "平均型",
        "突破限界",
        "實際能力",
        "平均能力",
        "森泉製紙",
        "光明飲料",
        "大正フィルム",
        "大正製紙",
        "ＸＸトラベル",
        "フェンリルランド",
        "心力作業屋",
        "ホテルシンパティコ",
        "海外集訓地效果一覽",
        "國內集訓效果",
        "初期集訓地點一覽",
        "無把掃描圖放進本站圖片目錄",
        "css/style.css",
        "js/nav.js",
        "唔提供 ROM、ISO",
        "K Mok 嘅非官方球迷攻略",
    ):
        if phrase not in sponsor:
            fail(f"sponsors page missing {phrase}")
    if "images/sponsor-contract.jpg" not in sponsor:
        fail("sponsors page should reuse the local sponsor contract image")
    sponsor_soup = BeautifulSoup(sponsor, "html.parser")
    sponsor_prev = sponsor_soup.select_one("a[rel='prev']")
    sponsor_next = sponsor_soup.select_one("a[rel='next']")
    if sponsor_prev is None or sponsor_prev.get_text(strip=True) != "上一頁育成":
        fail("sponsors page previous link should be 育成")
    if sponsor_next is None or sponsor_next.get_text(strip=True) != "下一頁轉會":
        fail("sponsors page next link should be 轉會")

    index = (ROOT / "index.html").read_text(encoding="utf-8")
    if 'href="sponsors-study-abroad.html"' not in index:
        fail("index does not link the sponsors chapter")
    if "贊助商、留學同突破界限" not in index:
        fail("index directory is missing the sponsors chapter title")
    if "集訓表" not in index:
        fail("index directory does not mention the camp tables")

    training = (ROOT / "training.html").read_text(encoding="utf-8")
    transfers = (ROOT / "transfers.html").read_text(encoding="utf-8")
    if 'rel="next" href="sponsors-study-abroad.html"' not in training:
        fail("training page should move on to the sponsors chapter")
    if 'rel="prev" href="sponsors-study-abroad.html"' not in transfers:
        fail("transfers page should come back from the sponsors chapter")
    for name in ("management.html", "training.html", "transfers.html", "league.html"):
        if 'href="sponsors-study-abroad.html"' not in (ROOT / name).read_text(encoding="utf-8"):
            fail(f"{name} is missing the sponsors cross-link")

    labels = rail_labels(index)
    try:
        train_at = labels.index("育成")
        sponsor_at = labels.index("贊助商、留學同集訓")
        transfer_at = labels.index("轉會")
    except ValueError:
        fail(f"chapter rail is missing a required label: {labels}")
    if not (train_at < sponsor_at < transfer_at and sponsor_at == train_at + 1 and transfer_at == sponsor_at + 1):
        fail(f"贊助商、留學同集訓 should sit between 育成 and 轉會, got {labels}")
    for name in PAGES:
        page_labels = rail_labels((ROOT / name).read_text(encoding="utf-8"))
        if page_labels != labels:
            fail(f"{name} rail does not match the index rail")

    for name in CHAPTER_PAGES:
        text = (ROOT / name).read_text(encoding="utf-8")
        if IMAGE_URL.search(text):
            fail(f"{name} has an image file URL; those stay on credits.html")
        if NOTES_NAME in text:
            fail(f"{name} publishes the coordinator notes")
        before, after = article_halves(text)
        if RAW_URL.search(before):
            fail(f"{name} has a raw http(s) URL before the bottom 來源 list")
        before_soup = BeautifulSoup(before, "html.parser")
        for anchor in before_soup.find_all("a"):
            href = anchor.get("href") or ""
            if href.startswith(("http://", "https://", "//")):
                fail(f"{name} mid-page link leaves the site: {href}")
        article = BeautifulSoup(text, "html.parser").select_one("article.prose")
        if article is None:
            fail(f"{name} missing article")
        for caption in article.find_all("figcaption"):
            if RAW_URL.search(str(caption)):
                fail(f"{name} image caption contains a raw URL")
        if after:
            later = BeautifulSoup(after, "html.parser").find_all(["h2", "h3"])
            if len(later) > 1:
                fail(f"{name} has a heading after the bottom 來源 list")

    cheats = (ROOT / "cheats.html").read_text(encoding="utf-8")
    cheat_before, cheat_after = article_halves(cheats)
    for needle in ("kako.5ch.net", "chaos-file.jp/?", "https://chaos-file.jp", "http://"):
        if needle in cheat_before:
            fail(f"cheats page still has mid-page URL fragment {needle}")
    if "kako.5ch.net" not in cheat_after or "chaos-file.jp/?" not in cheat_after:
        fail("cheats page dropped the 5ch or chaos-file URL from the bottom source list")

    sources = (ROOT / "sources.html").read_text(encoding="utf-8")
    for phrase in (
        "sponsors-study-abroad.html",
        "內容對照",
        "引用排版",
        "https://ocn1.net/saka/saka04ryuugaku.htm",
        "https://www.ikasumi.org/sakab_log/04/1/zoleik.html",
        "https://w.atwiki.jp/gamebeat04/pages/18.html",
        "id=\"src-25\"",
        "id=\"src-36\"",
        "id=\"src-37\"",
        "id=\"src-38\"",
        "id=\"src-39\"",
        "id=\"src-40\"",
        "id=\"src-41\"",
        "id=\"src-42\"",
        "別冊功效用字",
        "25–36",
        "37–40、42",
        "GameWatch!!",
        "完全攻略別冊",
        "ADVANCED 大攻略",
        "新作指南專題",
        "41 今次未用來寫留學表",
    ):
        if phrase not in sources:
            fail(f"sources.html missing mapping item {phrase}")
    if IMAGE_URL.search(sources):
        fail("image file URLs belong on credits.html, not sources.html")
    if NOTES_NAME in sources:
        fail("sources.html publishes the coordinator notes")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    if "sponsors-study-abroad.html" not in readme or "09-sponsors-study-abroad.md" not in readme:
        fail("repo README does not list the sponsors chapter")
    if "贊助商、留學同集訓" not in readme:
        fail("repo README does not mention the updated nav label")

    management = (ROOT / "management.html").read_text(encoding="utf-8")
    if "ADVANCED 大攻略" not in management or "刊頁 050" not in management:
        fail("management page lost the ADVANCED sponsor warning")
    training_page = (ROOT / "training.html").read_text(encoding="utf-8")
    if "別冊同雜誌嘅餐單注意" not in training_page or "刊頁 051" not in training_page:
        fail("training page lost the booklet practice-menu notes")
    pitfalls = (ROOT / "pitfalls.html").read_text(encoding="utf-8")
    if "留學同集訓" not in pitfalls or "突破限界／實際能力／平均能力" not in pitfalls:
        fail("pitfalls page lost the study-abroad and camp warning")
    credits_page = (ROOT / "credits.html").read_text(encoding="utf-8")
    if "無複製到" not in credits_page or "images/" not in credits_page:
        fail("credits page should say booklet scans were not copied into images/")
    if list(ROOT.rglob("*.pdf")) or list(ROOT.rglob("*.zip")):
        fail("PDF or zip must not be published")

    print("ok", len(images), "images;", len(PAGES), "pages;", len(source_codes), "code blocks")


if __name__ == "__main__":
    main()
