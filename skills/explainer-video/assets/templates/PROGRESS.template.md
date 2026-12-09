# 製作進度

## 專案資訊
- 主題：
- 頻道名稱：
- 目標長度：
- 講法風格檔：
- 視覺風格：
- 全自動：（是／否。是的話，確認點改成在下方決策紀錄寫下決定與理由）
- 類型與 playbook：（概念講解／現象解釋／經驗分享／操作教學 → concept；時事解讀 → news）
- 旁白來源：（Gemini TTS／自己錄／edge-tts／複製聲音／先無聲）
- 參考影片：（沒有就寫「無」）

## 目前狀態
- 階段：
- 下一步：

## B. 拆解參考影片（沒有參考就跳過）
- [ ] 選定分析區間
- [ ] 跑 analyze_reference.py
- [ ] 看完聯絡表與連續幀
- [ ] grammar.md（參考影片的 beat sheet）
- [ ] style.md

## C. 蒸餾創作者（沒有就跳過）
- [ ] 轉逐字稿（transcribe_batch.py）
- [ ] 統計與假設檢驗（distill_stats.py）
- [ ] 逐部大綱
- [ ] 跨片歸納＋逐條檢驗
- [ ] 講法風格檔
- [ ] 解釋模組

## 時事解讀（走 news playbook 才做；概念型跳到 Phase 1）
- [ ] 一句話：觀眾為什麼現在要看
- [ ] 選類型（解讀／一次看懂／故事／週報／數據拆解）
- [ ] claims.md（每條有狀態與來源；爭議說法有另一方回應）
- [ ] outline.md，使用者確認
- [ ] script.md；claims_check.py 無錯誤；engage_check.py 看過
- [ ] 盲讀（沒看過資料的 subagent 挑「像事實的推測」）
- [ ] assets.md，下載前給使用者看
- [ ] 之後跳到 Phase 4（make_beats.py 從 script.md 切分鏡，不走 Phase 1～3）

## Phase 1 教學設計（概念型）
- [ ] 選講法風格檔、決定招牌句
- [ ] 查證來源（含每一步的設計理由）
- [ ] lesson.md（推導鏈表＋組裝揭曉＋階梯）
- [ ] 使用者確認（全自動模式：自己判斷後勾掉，決定寫進下方決策紀錄）

## Phase 2 腳本
- [ ] 口語段落稿 script.md（笑點標好 `<!-- 笑點：類型 -->`）
- [ ] narrative_check.py script.md 沒有錯誤、笑點間隔不超過兩分鐘
- [ ] voice_check.py script.md 沒有警告（有保留的要寫理由）
- [ ] 使用者確認

## Phase 3 分鏡
- [ ] 切成字幕行、標好觸發詞與強調詞
- [ ] beats.md（含推導步驟、概念欄）
- [ ] beats.json（beats_md_to_json.py）
- [ ] narrative_check.py 沒有錯誤
- [ ] 通過分鏡檢查清單
- [ ] 使用者確認

## Phase 4 旁白與對齊
- [ ] narration.txt（給 TTS 的版本：大數字國字、百分之）
- [ ] 時事片：make_beats.py → beats.json、audio/narration.txt
- [ ] 旁白音檔（narrate_gemini.py 先 --dry-run 看呼叫次數）
- [ ] audio_check.py 在目標範圍內；asr_segments.py 抽聽人名、專有名詞
- [ ] 配樂底（music_bed.py）＋ sidechain 混音
- [ ] words.json
- [ ] src/timeline.ts 與 timeline.json

## Phase 5 實作
- [ ] 專案建立、stage 元件與字型就位
- [ ] 各段落組件
- [ ] Studio 預覽給使用者看

## Phase 6 檢查
- [ ] tsc 通過
- [ ] beat_stills 聯絡表檢查完
- [ ] 同步與文字檢查
- [ ] video_metrics.py：畫面在動 ≥ 25％、變化 ≥ 8 次／分
- [ ] 時事片：publish.md（標題、說明欄、章節時間用 chapter_times.py 算、來源、免責）
- [ ] 成片（使用者要求時）

## 決策紀錄
| 日期 | 決定 | 理由 |
|---|---|---|

## 已建立的檔案
-
