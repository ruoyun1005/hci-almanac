---
title: "代理人記憶"
title_en: "Agent memory"
summary: "代理人儲存、評分與檢索過往經驗的機制。"
updated: "2026-12-24"
---

## 定義

語言模型一次能讀取的內容有限。記憶機制決定保留哪些經驗，以及在何時取出哪一部分。

## 現有證據

- 以新近性、重要性、相關性三項分數檢索記憶，可支持兩個遊戲日的連貫行為。[[papers/2026-12-23-generative-agents-interactive-simulacra-of-human]]
- 檢索失敗與添加虛構細節是主要錯誤類型。[[papers/2026-12-23-generative-agents-interactive-simulacra-of-human]]
- 使用者的注視時間可作為建議有用程度的隱性指標。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]]

## 爭議與未解

- 注視時間長可能表示有用，也可能表示難以理解。
- 記憶應如何向使用者揭露其來源與不確定性，尚無定論。準則研究指出，說明可靠程度本就是常見缺口。[[papers/2026-12-22-guidelines-for-human-ai-interaction]]

## 相關概念

- [[concepts/believable-agents]]
- [[concepts/human-ai-guidelines]]
