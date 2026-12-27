---
title: "主動式 AI 代理人"
title_en: "proactive agents"
summary: "主動感測情境並決定介入時機與形式的智慧系統，在自主生成與人類意圖控制之間尋求平衡。"
updated: "2026-12-28"
---

## 定義

相對於回應式系統，主動式代理人會持續感測情境，並決定是否介入、何時介入、以何種形式介入。

## 現有證據

- 2019 年的產品評估中，依情境選擇服務時機的準則最常被評為不適用，顯示當時主動式產品仍少。[[papers/2026-12-22-guidelines-for-human-ai-interaction]]
- 小組對話情境中，加入隱性回饋後，六組中四組的建議採納程度顯著提高。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]]
- 部分使用者因頻繁建議感到壓力，該系統的介入率接近九成。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]]
- 在即時語音筆記任務中，全自動摘要往往脫離使用者的個人關注點。[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]] 證實人機共航機制的必要性。系統主動從語音串流擷取情境詞並推導衍生詞，但將筆記生成與確認的控制權留給使用者，其契合個人意圖與記憶喚起評分顯著高於事後全自動摘要。

## 爭議與未解

- 介入頻率與使用者壓力的因果關係尚未直接檢驗。
- 採納建議是否等同於對話品質改善，目前沒有證據。
- 全自動生成與人機共航之間的最適介入邊界：何種情境該完全由系統代勞，何時必須引入人類篩選以維持意圖契合，仍需更多實證。[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]]

## 相關概念

- [[concepts/human-ai-guidelines]]
- [[concepts/mixed-reality-assistance]]
