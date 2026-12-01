#!/usr/bin/env python3
"""Static checks for the generated 育成足球04 site."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html",
    "overview.html",
    "management.html",
    "training.html",
    "transfers.html",
    "formations.html",
    "league.html",
    "pitfalls.html",
    "cheats.html",
    "sources.html",
    "credits.html",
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
PIRACY = ("rom download", ".iso", "破解光碟下載", "盜版下載連結")


def fail(message: str) -> None:
    print("FAIL:", message)
    raise SystemExit(1)


def fence_blocks(text: str) -> list[str]:
    blocks = re.findall(r"```\n(.*?)```", text, flags=re.S)
    return [block.strip("\n") for block in blocks]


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

    print("ok", len(images), "images;", len(PAGES), "pages;", len(source_codes), "code blocks")


if __name__ == "__main__":
    main()
