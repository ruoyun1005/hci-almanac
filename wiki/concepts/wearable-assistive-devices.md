---
title: "穿戴式輔助裝置"
title_en: "Wearable Assistive Devices"
summary: "配戴於人體的非侵入性智慧硬體，透過感測與致動技術提供即時環境資訊補償與低負荷互動支援。"
updated: "2026-12-29"
---

## 定義

穿戴式輔助裝置指設計為配戴於人體表面（如頭部、耳部、手腕或手指等部位）的智慧輔助系統。這類裝置結合感測器、致動器與演算法，在不造成永久侵入性手術傷害的前提下，為感官損害或日常活動者提供即時的環境資訊補償與互動支援。

## 現有證據

穿戴式輔助硬體在維持既有生活習慣與感官暢通性上具備重要價值。傳統聽覺輔助系統常因耳塞塞入健康耳道而造成聲音悶塞，並阻礙配戴者使用日常音樂耳機等個人配件。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]] 提出一款夾扣於日常眼鏡鏡架的骨傳導裝置 asEars。該系統將骨傳導振動子貼合於健側耳廓後方，在不阻塞耳道的前提下補償頭部陰影效應造成的高頻衰減。結果顯示保持耳道開放能顯著提升聲音自然度與整體有效性。

在互動輸入與操作隱蔽性方面，手部微型裝置展現出顯著優勢。[[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec]] 開發僅重 4.9 克的智慧指環搭配擴增實境眼鏡。使用者以食指觸摸紅外線感測器喚醒介面，按壓實體按鍵確認視線所選的筆記項目。此設計消除了純視線凝視確認的時間延遲與誤觸問題，並支援在口袋內以微手勢操作。在走動會議中顯著減少身體負擔並提升隱蔽性。[[papers/2026-12-29-intenbot-flexible-and-imprecise-multimodal-input-f]] 亦採用具備電容觸碰與實體按壓的智慧戒指作為多模態控制中樞。使用者觸摸按鍵即啟動語音錄製，按壓時同步擷取眼動追蹤與手指指點射線，大拇指鬆開則送出多模態指令。戒指的實體觸覺反饋讓使用者在無視覺準心的混合實境中，依舊能精準掌控輸入生命週期。

在視覺與情境感知的穿戴裝置方面，鏡架滑移是阻礙長期穩定感測的主要問題。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]] 指出日常推擠、走動跳躍或重新配戴眼鏡，都會使鏡架相對臉部產生位移，導致眼動追蹤校準嚴重漂移。該研究透過結合智慧型手機的單點頭部旋轉校準，以及在鏡架位移後執行 5 到 10 秒的點頭與搖頭動作，成功將平均視線誤差降至 2.26 度，並快速復原滑移後的追蹤精度。

## 爭議與未解

1. 配重平衡與全天候穿戴性：外掛式或模組化穿戴裝置容易因電池與電路分布不均而對局部肌膚（如鼻樑、耳根或手指）造成持續性機械壓迫。如何在續航力與長時間物理舒適度之間取得平衡仍是挑戰。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]]
2. 聲學與機械振動回授控制：當麥克風與致動器同時整合於同一穿戴剛性結構（如眼鏡框架）時，機械傳導常引發回授嘯叫，限制了裝置的最大補償增益。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]]
3. 動態配戴下的非線性幾何形變：現有鏡架滑移修正多仰賴 2D 平移假設。日常動態晃動中鏡腳與鼻墊接觸面產生的微幅旋轉或傾斜，仍可能導致局部感測誤差放大。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]]
4. 感測時序非對稱性整合：手部微裝置的觸發時間與頭戴裝置的眼動、語音輸入往往存在微秒至秒級的生理時序落差，穿戴感測架構需具備時間容忍機制以避免事件遺失。[[papers/2026-12-29-intenbot-flexible-and-imprecise-multimodal-input-f]]

## 相關概念

- [[concepts/assistive-technology-acceptance]]
- [[concepts/in-session-calibration]]
- [[concepts/mixed-reality-assistance]]
- [[concepts/multimodal-disambiguation]]
