# 育成足球04 非官方開局攻略

PlayStation 2、2004年6月24日發售嘅 SEGA《**Jリーグ プロサッカークラブをつくろう!'04**》（育成足球04／創造球會04）手機優先靜態攻略。香港書面粵語。只講呢一版，唔好同《新創造球會2026》或其他年份撈亂。

呢份攻略**唔隸屬於** SEGA 或 Smilebit。遊戲著作權屬 SEGA／Smilebit（2004）。本站唔提供 ROM、ISO、盜版下載或破解檔。

線上版（GitHub Pages，由預設分支 `main` 嘅倉庫根目錄發佈）：<https://ai-k-gh.github.io/sakatsuku04-guide/>

## 點睇

用瀏覽器打開 `index.html`，或者上面嘅 Pages 網址。建議用手機直向閱讀。頁頂有章節列，可以左右撥；「目錄」會打開成版選單。秘技頁開頭有風險說明，唔係預設打法。

無需登入，亦無後端。

## 內容從邊度來

`content/` 入面嘅 Markdown 係唯一遊戲資料來源（整理者 Grok Bot，2026年12月1日，香港時間；攻略書書目於 2026年12月4日補入）。網站只係把呢啲章節轉成可以導覽嘅頁面，唔會另加隱藏公式、能力值、成長曲線或改造碼。不肯定嘅地方沿用原文標籤。圖片全部放喺 `images/`，頁面只用相對路徑，例如 `images/box-art.jpg`。出處網址只出現喺文字連結。用家提供嘅攻略書掃描頁只用嚟改寫文字，唔會放進 `images/` 或公開網站。

| 頁面 | 來源 |
| --- | --- |
| `index.html` | `content/README.md` |
| `overview.html` | `content/01-overview.md` |
| `management.html` | `content/02-management.md` |
| `training.html` | `content/03-training-development.md` |
| `sponsors-study-abroad.html` | `content/09-sponsors-study-abroad.md` |
| `transfers.html` | `content/04-transfers.md` |
| `formations.html` | `content/05-formation-tactics.md` |
| `league.html` | `content/06-league-cups.md` |
| `pitfalls.html` | `content/07-pitfalls.md` |
| `cheats.html` | `content/08-cheats-secrets.md` |
| `sources.html` | `content/SOURCES.md` |
| `credits.html` | `content/IMAGES.md`，並顯示全部 31 張本地圖 |

## 點樣重新產生頁面

```bash
python3 -m pip install markdown beautifulsoup4
python3 tools/build_site.py
python3 tests/check_site.py
```

改遊戲資料請改 `content/`，然後再跑上面兩條指令。`tests/check_site.py` 會核對 31 張 JPEG、相對路徑圖片、秘技頁風險句、改造碼有冇被改動、導覽入面嘅「贊助商、留學同集訓」（位置仍喺「育成」同「轉會」之間），以及攻略章正文（文末「來源」清單之前）冇 raw http(s) 網址。協調筆記、攻略書 PDF 同書頁掃描圖唔會放上公開網站。圖片檔案網址只留喺圖片出處頁。

## GitHub Pages

- 倉庫根目錄有 `.nojekyll`，Pages 會直接送出 HTML，唔經 Jekyll。
- 發佈來源：預設分支 `main`，資料夾 `/`（根目錄）。
- 公開網址：<https://ai-k-gh.github.io/sakatsuku04-guide/>
- 若設定頁未開啟，去 **Settings → Pages → Build and deployment**，Source 選 **Deploy from a branch**，Branch 選 **main** 同 **/ (root)**，然後 Save。

本機預覽：

```bash
python3 -m http.server 4173
```
