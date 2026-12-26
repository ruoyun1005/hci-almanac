---
title: "穿戴式輔助裝置"
title_en: "Wearable Assistive Devices"
summary: "配戴於人體表面以提供環境感知、資訊補償與互動支援的智慧輔助硬體系統。"
updated: "2026-12-27"
---

## 定義

穿戴式輔助裝置指設計為配戴於人體表面（如頭部、耳部、手腕等部位）的智慧輔助系統。這類裝置結合感測器、致動器與演算法，在不造成永久侵入性手術傷害的前提下，為感官損害或日常活動者提供即時的環境資訊補償與互動支援。

## 現有證據

穿戴式輔助硬體在維持既有生活習慣與感官暢通性上具備重要價值。傳統聽覺輔助系統常因耳塞塞入健康耳道而造成聲音悶塞，並阻礙配戴者使用日常音樂耳機等個人配件。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]] 提出一款夾扣於日常眼鏡鏡架的骨傳導裝置 asEars。該系統將骨傳導振動子貼合於健側耳廓後方，在不阻塞耳道的前提下補償頭部陰影效應造成的高頻衰減。結果顯示保持耳道開放能顯著提升聲音自然度與整體有效性。

在視覺與情境感知的穿戴裝置方面，鏡架滑移是阻礙長期穩定感測的主要問題。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]] 指出日常推擠、走動跳躍或重新配戴眼鏡，都會使鏡架相對臉部產生位移，導致眼動追蹤校準嚴重漂移。該研究透過結合智慧型手機的單點頭部旋轉校準，以及在鏡架位移後執行 5 到 10 秒的點頭與搖頭動作，成功將平均視線誤差降至 2.26 度，並快速復原滑移後的追蹤精度。

## 爭議與未解

1. 配重平衡與全天候穿戴性：外掛式或模組化穿戴裝置容易因電池與電路分布不均而對局部肌膚（如鼻樑、耳根）造成持續性機械壓迫。如何在續航力與長時間物理舒適度之間取得平衡仍是挑戰。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]]
2. 聲學與機械振動回授控制：當麥克風與致動器同時整合於同一穿戴剛性結構（如眼鏡框架）時，機械傳導常引發回授嘯叫，限制了裝置的最大補償增益。[[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc]]
3. 動態配戴下的非線性幾何形變：現有鏡架滑移修正多仰賴 2D 平移假設。日常動態晃動中鏡腳與鼻墊接觸面產生的微幅旋轉或傾斜，仍可能導致局部感測誤差放大。[[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment]]

## 相關概念

- [[concepts/assistive-technology-acceptance]]
- [[concepts/in-session-calibration]]
- [[concepts/mixed-reality-assistance]]
