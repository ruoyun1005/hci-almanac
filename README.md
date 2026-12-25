# 每日一篇 HCI

每天早上 7:00（台灣時間）推播一篇 HCI 論文。前一晚先自動選好，讀全文寫成約 5 分鐘的繁中導讀，與先前論文串接，整理進 LLM wiki，並更新網站。

- 新論文來自 arXiv，優先選標明 CHI 或 UIST 的。經典來自 Semantic Scholar，限定 CHI 與 UIST，從引用數最高的幾篇裡挑。兩種輪流。
- 週一、二、四、五讀主軸：XR 觸覺回饋、XR 與 AI、人與機器人互動。週三、六、日讀 HCI 其他領域：人與 AI 互動、設計與創作工具、實體互動、無障礙、資料視覺化、健康與學習。
- 主軸日會先讀完優先書單（`config.json` 的 `reading_list`，填 `ARXIV:編號` 或 `DOI:編號`），再開始輪流。
- 兩組各自輪流，每個主題讀一篇新的和一篇經典再換下一個，都找不到時才放寬。
- 新論文在 CHI 與 UIST 找不到時，觸覺會看 IEEE VR 與 ISMAR，機器人會看 HRI。
- 有全文（arXiv 或公開 PDF）就讀全文，沒有才退回摘要，頁面會標明依據。
- 每篇論文的每一段都附完整的英文翻譯，用字簡單，用標題旁的圖示切換。單字與專有名詞集中在 Key words。
- 每週一另外出一期電子報：最近的 HCI 研究、AI 工具與開源專案，6 到 8 則，每則另有一篇讀過原文才寫的完整介紹。來源是 arXiv、Hacker News 與 GitHub。
- 不需要伺服器。

## 設定

1. **建立 repo**：在 GitHub 新增一個 Public repo（免費方案的 Pages 只支援公開 repo），不要勾選自動建立 README。

2. **開啟 Pages**：repo 的 Settings → Pages → Source 選「GitHub Actions」。

3. **上傳檔案**：在這個資料夾裡執行（網址換成你的）：

   ```
   git init -b main
   git add .
   git commit -m "開始每日一篇 HCI"
   git remote add origin https://github.com/你的帳號/repo名稱.git
   git push -u origin main
   ```

4. **加上金鑰**：Settings → Secrets and variables → Actions → New repository secret。

   | 名稱 | 用途 | 去哪裡拿 |
   |---|---|---|
   | `LLM_API_KEY` | 寫導讀、維護 wiki | [Google AI Studio](https://aistudio.google.com/apikey) 建立 Gemini API key |
   | `NTFY_TOPIC` | 手機推播 | 自己取一個難猜的名稱，例如 `hci-` 加一串亂碼 |
   | `S2_API_KEY` | 選用。經典論文常抓不到時再加 | [Semantic Scholar API](https://www.semanticscholar.org/product/api) |

   金鑰只放在 Secrets，不要寫進任何檔案。

5. **手機收推播**：安裝 [ntfy](https://ntfy.sh)，訂閱跟 `NTFY_TOPIC` 相同的名稱。

6. **測試**：Actions → 每日論文 → Run workflow。跑完會收到推播，點開就是網站。

沒設 `LLM_API_KEY` 也能運作，只是當天顯示英文摘要。之後補上金鑰，漏掉的導讀會自動補寫，每次最多 3 篇。

## 用 LLM wiki

在這個資料夾打開 Claude Code 或其他 AI 程式工具，它會讀 `AGENTS.md` 的規則。可以直接說：

- 「根據 wiki，主動式 AI 有哪些設計原則？」
- 「把這篇 PDF 收錄進 wiki」
- 「健檢 wiki，合併重複的概念」

開始前先 `git pull` 拿到最新內容，改完再 push，網站就會更新。`wiki/` 也可以直接用 Obsidian 開啟。

## 想改的時候

| 想改什麼 | 改哪裡 |
|---|---|
| 哪幾天讀主軸 | `config.json` 的 `focus_days` |
| 主題與關鍵字 | `config.json` 的 `focus_topics`（主軸）與 `other_topics`（其他領域） |
| AI 模型 | `config.json` 的 `llm` |
| 電子報的主題、搜尋關鍵字、星數門檻 | `config.json` 的 `news` |
| 電子報的語氣與挑選標準 | `AGENTS.md` 的「電子報」 |
| 英文版的難度 | `AGENTS.md` 的「英文版」 |
| 導讀語氣、章節、串接標準 | `AGENTS.md` |
| 推播時間 | `config.json` 的 `push_at`（台灣時間） |
| 前一晚開始準備的時間 | `.github/workflows/daily.yml` 的 `cron`（UTC，台灣時間減 8 小時） |
| 網站外觀 | `site/style.css` |
| 字體 | `site/style.css` 開頭的 `--font`，字體檔在 `site/fonts/` |
| 主畫面圖示 | 換掉 `site/icon.png`（512 × 512，正方形，不要透明），瀏覽器分頁的小圖示是 `site/icon.svg` |
| 主畫面名稱 | `site/index.html` 與 `site/manifest.webmanifest` 裡的「每日 HCI」 |

本機預覽：`python3 scripts/build.py && python3 -m http.server -d _site`，再開 http://localhost:8000

## 字體授權

中文字體是[未來熒黑](https://github.com/welai/glow-sans)，以 SIL Open Font License 1.1 授權，條款見 `site/fonts/OFL.txt`。

## 已知限制

- 導讀、串接與電子報由 AI 撰寫，可能有誤。引用前請核對原文。
- 電子報裡的工具沒有實測過。安裝前先看原始頁面，確認來源可信。
- 較舊的 CHI／UIST 論文常沒有公開全文，因此經典論文優先挑讀得到全文的。
- GitHub 的排程常常晚好幾個小時，所以前一晚就開始準備，再由 ntfy 準時送達。整晚都沒啟動的話，會等到啟動後才推播。
- 網站和 repo 都是公開的，不要把私人筆記放進來。
