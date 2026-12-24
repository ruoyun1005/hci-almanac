---
title: "人與 AI 互動準則"
title_en: "Human-AI interaction guidelines"
summary: "針對輸出不確定、行為會改變的系統所提出的設計原則。"
updated: "2026-12-24"
---

## 定義

一般介面準則假設系統行為一致。人與 AI 互動準則另外處理不確定性，包含說明能力、決定介入時機、修正錯誤與長期調整。

## 現有證據

- 18 條準則在 10 類產品中均找得到相關案例，支持其通用性。[[papers/2026-12-22-guidelines-for-human-ai-interaction]]
- 「說明做得多好」「解釋原因」「整體控制」三項經常遭到違反。[[papers/2026-12-22-guidelines-for-human-ai-interaction]]

## 爭議與未解

- 證據主要來自 2019 年以前的圖形介面產品，能否適用於生成式系統與沉浸式環境，尚待驗證。
- 準則處理介入時機，但未處理介入頻率。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]]

## 相關概念

- [[concepts/proactive-agents]]：準則中的介入時機問題，在主動式 AI 中成為核心。
- [[concepts/agent-memory]]：實作「記住近期互動」的技術基礎。
