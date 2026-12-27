---
title: "混合實境輔助"
title_en: "mixed reality assistance"
summary: "以頭戴裝置或智慧眼鏡將情境感知資訊置入視野，讓人在不脫離實體任務或人際互動的情況下即時取得指引。"
updated: "2026-12-28"
---

## 定義

混合實境輔助指以頭戴裝置或智慧眼鏡將情境感知資訊置入使用者視野，使其無須離開當下實體活動即可取得指引與支援的互動機制。

## 現有證據

資訊在視野中的呈現策略直接影響注意力與人際互動。靜態放置的資訊會造成頻繁的注意力切換，並可能阻擋配戴者與他人的眼神接觸。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]] 嘗試依配戴者的注視對象動態調整文字位置，此做法獲得多數受試者認可，但在視線快速移動時會出現渲染延遲。為降低視覺干擾，[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]] 採用邊緣布局策略。中央視野維持完全透視，關鍵字與候選句子分別推至視野邊緣，並搭配智慧指環以實體按鍵確認。研究顯示在靜態演講與走動會議中，此介面顯著降低分心與認知負荷，並維持良好社會接受度。

精確且低干擾的注視追蹤是實現即時情境輔助的關鍵基石。穿戴式智慧眼鏡容易因日常走動與觸碰產生鏡架滑移，造成注視點判定失準。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]] 提出藉由智慧型手機臉部追蹤引導的單點頭部旋轉校準建立個人化視線場，並在配戴位移後以 5 到 10 秒的自然點頭與搖頭動作復原精度，平均視線角度誤差達到 2.26 度，避免了在輔助任務進行中強制跳出全螢幕多點校準。

## 爭議與未解

1. 人際觀感與社會接受度：在面對面對話情境中，部分未配戴者認為配戴輔助眼鏡者表現較不真誠。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]] 不過在走動會議中，相較於低頭使用智慧型手機打字，以視線搭配微手勢記錄顯著提升了社會接受度與隱蔽性。[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]] 長期資訊不對等對人際信任的影響仍無充分資料。
2. 隱私與知情同意：環境感測器與前置相機在即時分析對話者或旁觀者時，涉及知情同意與隱私邊界問題。[[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa]]
3. 視力矯正鏡片與眼動漂移干擾：現有穿戴式注視追蹤多在未戴矯正鏡片下評估。鏡片折射對虛擬疊加精準度的影響仍待探討。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]] 此外商用頭戴裝置的眼動追蹤仍偶有漂移，容易造成即時互動中的誤選。[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]]

## 相關概念

- [[concepts/in-session-calibration]]
- [[concepts/proactive-agents]]
- [[concepts/wearable-assistive-devices]]
