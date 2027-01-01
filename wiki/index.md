# 目錄

由程式產生，請勿手改。

## 概念

- [[concepts/agent-memory|代理人記憶]]：代理人儲存、評分與檢索過往經驗的機制。
- [[concepts/assistive-technology-acceptance|輔助科技接受度]]：輔助科技接受度指特定限制族群採納或棄用科技的心理與行為歷程，受臨床效益、自我污名、裝置外觀及初始設定門檻等多重因素影響。
- [[concepts/asymmetric-multimodal-interaction|非對稱多模態互動]]：非對稱多模態互動指人與系統在互動通道、表達形式或資訊密度上採取不同模態分工，發揮各自優勢以降低認知負荷與提升溝通效率。
- [[concepts/believable-agents|可信代理人]]：行為在觀察者眼中合理且前後一致的虛擬角色。
- [[concepts/creativity-support-tools|創意支援工具]]：創意支援工具指協助人類探索新想法、解決開放式問題並增強創造力與表現水準的互動運算系統。
- [[concepts/force-feedback|力回饋]]：透過致動機構阻擋或引導肢體運動以呈現物體重量、硬度與實體幾何形狀的動力學技術。
- [[concepts/haptic-feedback|觸覺回饋]]：透過機械力、振動或形變模擬真實接觸感，以增強虛擬與混合實境沉浸感與形狀感知的技術。
- [[concepts/human-ai-guidelines|人與 AI 互動準則]]：針對輸出不確定、行為會改變的系統所提出的設計原則。
- [[concepts/in-session-calibration|工作階段內校準]]：在互動系統運作期間以低中斷或隱蔽方式快速復原感測器精確度的校準機制。
- [[concepts/llm-evaluation|大型語言模型評估]]：檢驗大型語言模型在特定任務中的能力表現與評估可靠度的方法與框架。
- [[concepts/mixed-reality-assistance|混合實境輔助]]：透過頭戴裝置或智慧眼鏡將情境感知資訊與多模態互動整合於使用者視野，支援日常活動而不中斷實體工作。
- [[concepts/multimodal-disambiguation|多模態消歧義]]：多模態消歧義指系統整合語音、注視、手勢等模態，利用語意脈絡與空間關係排除不確定性以推論使用者真實意圖的運算過程。
- [[concepts/older-adult-technology-learning|高齡者科技學習與支援]]：高齡者科技學習與支援探討高齡族群獲取數位技能的策略偏好，以及跨世代協同支援與自適應輔助資源的設計原則。
- [[concepts/proactive-agents|主動式 AI 代理人]]：主動感測情境並決定介入時機與形式的智慧系統，在自主生成與人類意圖控制之間尋求平衡。
- [[concepts/wearable-assistive-devices|穿戴式輔助裝置]]：配戴於人體的非侵入性智慧硬體，透過感測與致動技術提供即時環境資訊補償與低負荷互動支援。

## 論文

- 2027-01-02 [[papers/2027-01-02-noemia-a-shared-thought-space-for-asymmetric-multi|Noemia: A Shared Thought Space for Asymmetric Multimodal Grounding in Human--AI Voice Dialogue]]：提出非對稱多模態共識建立原則與 Noemia 系統。受試者內研究證實其顯著增進討論結構理解與指示代名詞溝通，但伴隨顯著的分心與資訊過載。
- 2027-01-01 [[papers/2027-01-01-fingerx-rendering-haptic-shapes-of-virtual-objects|FingerX: Rendering Haptic Shapes of Virtual Objects Augmented by Real Objects using Extendable and Withdrawable Supports on Fingers]]：提出穿戴式觸覺裝置 FingerX，透過四指獨立伸縮支撐結構呈現虛擬形狀，在視覺回饋下達到 76.59% 形狀辨識率，並顯著提升虛擬實境真實感。
- 2026-12-31 [[papers/2026-12-31-xtick-rendering-omnidirectional-hit-and-hold-impac|XTick: Rendering Omnidirectional Hit-and-Hold Impact Feedback All Round a Controller by Integrating Impact and Pressing Force]]：提出結合衝擊力與按壓力的控制器 XTick，探討力量量值對齊與過渡機制，實現在虛擬實境中呈現全方向且任意持續時間的打擊並維持回饋。
- 2026-12-30 [[papers/2026-12-30-technology-adoption-and-learning-preferences-for-o|Technology Adoption and Learning Preferences for Older Adults:: Evolving Perceptions, Ongoing Challenges, and Emerging Design Opportunities]]：本研究揭示高齡者已轉向自主摸索與網路搜尋等自主學習模式，且說明了穿戴式健康監測裝置在初始設定與螢幕尺寸上的接受門檻，為新一代跨世代遠端學習支援系統建立設計基礎。
- 2026-12-29 [[papers/2026-12-29-intenbot-flexible-and-imprecise-multimodal-input-f|IntenBot: Flexible and Imprecise Multimodal Input for LLMs to Understand User Intentions for Casual and Human-Like HRI]]：提出結合 XR 頭戴裝置與 LLM 消歧義的多模態人機互動系統 IntenBot，找出注視（14 度）與指點（11 度）最佳容許角度，實證自由多模態互動在心智負荷與效率上顯著優於純語音基準。
- 2026-12-28 [[papers/2026-12-28-gazenoter-co-piloted-ar-note-taking-via-gaze-selec|GazeNoter: Co-Piloted AR Note-Taking via Gaze Selection of LLM Suggestions to Match Users' Intentions]]：提出結合 AR 視線選擇與智慧戒指確認的共航筆記系統 GazeNoter，支援情境內與情境外筆記生成。兩項使用者研究證實其在靜態演講與動態走動會議中顯著降低分心與認知負荷，產出更契合意圖的筆記。
- 2026-12-27 [[papers/2026-12-27-gazefield-fast-in-session-eye-tracking-realignment|GazeField: Fast In-Session Eye-Tracking Realignment for AI Glasses via Natural Head Motion and a Personalized Gaze Template]]：提出結合手機臉部追蹤的單點注視頭部旋轉校準法與點頭搖頭快速復原技術，在 20 人實驗中使平均視線誤差降至 2.26 度，並於鏡架滑移後以 5 到 10 秒動作復原精度。
- 2026-12-26 [[papers/2026-12-26-asears-designing-and-evaluating-the-user-experienc|asEars: Designing and Evaluating the User Experience of Wearable Assistive Devices for Single-Sided Deafness]]：提出結合眼鏡與耳廓骨傳導的單側聽損輔助裝置 asEars，四週縱向對照研究證實其在有效性與旁觀者社會接受度上顯著優於傳統 CROS 助聽器，並揭示接受與拒絕者在不同體驗階段的動態軌跡。
- 2026-12-25 [[papers/2026-12-25-art-or-artifice-large-language-models-and-the-fals|Art or Artifice? Large Language Models and the False Promise of Creativity]]：提出改編自托倫斯測驗的托倫斯創意寫作測驗（TTCW），包含 14 項二元指標。專家評估顯示模型生成故事通過率僅為專業作家的十分之一到三分之一，且模型無法準確評估創意寫作。
- 2026-12-24 [[papers/2026-12-24-chatmuse-supporting-in-person-small-group-conversa|ChatMuse: Supporting In-Person Small-Group Conversation Experience with a Proactive Assistive AI Agent in Mixed Reality]]：以注視時間作為隱性回饋調整建議。六組中四組的建議採納程度顯著提高，工作負荷與易用性則無顯著差異。
- 2026-12-23 [[papers/2026-12-23-generative-agents-interactive-simulacra-of-human|Generative Agents: Interactive Simulacra of Human Behavior]]：提出記憶流、反思、計畫三部分組成的架構。100 位受試者的比較中，完整架構的可信度高於所有消融版本。
- 2026-12-22 [[papers/2026-12-22-guidelines-for-human-ai-interaction|Guidelines for Human-AI Interaction]]：由 168 項既有建議歸納出 18 條準則，並由 49 位從業者以 20 款產品驗證。「說明系統做得多好」與「解釋原因」是最常見的缺口。

## 電子報

- 2026-12-28 無感測器雙邊力回饋與觸覺音訊（`wiki/news/2026-12-28.json`）
- 2026-12-25 自動核准削弱監督，多工代理改變協作（`wiki/news/2026-12-25.json`）
- 2026-12-20 答錯過半，觀眾仍想繼續問（`wiki/news/2026-12-20.json`）
