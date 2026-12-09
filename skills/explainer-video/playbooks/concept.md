# Playbook：概念講解、現象解釋、經驗分享、操作教學

這本管**怎麼講一個東西**。寫完 `script.md` 和 `beats.md` 之後，回 [SKILL.md](../SKILL.md) 的「製作階段」做旁白、對齊、畫面。

分三層：

- **內容層：推導引擎。** 不是介紹名詞，而是帶觀眾親手重新設計一次：每個概念都是上一個問題的答案，所以觀眾永遠知道它為什麼存在。見 [narrative-engine.md](../references/narrative-engine.md)，**先讀第 2 節的示範**，好的推導聽起來是一個人在講話，不是在填表。
- **讓人想聽下去：好笑的例子。** 太正經很無聊。最好的笑點通常是一個把題目難處放到最大的具體例子，從頭用到尾；比喻負責解釋、要平實；機制段落不放笑點。見 [telling-it-well.md](../references/telling-it-well.md)。
- **畫面層：逐句狀態分鏡。** 畫面像黑板一樣被一筆一筆寫出來：每句旁白只改一件事，觀眾只需要看哪裡變了。見 [teaching-moves.md](../references/teaching-moves.md)。

**先有推導，才有畫面。** 內容層沒過，不要開始做畫面。

## 先判斷片型

推導引擎不是所有片都適用。動手前先問：**觀眾真的不知道這個東西嗎？**

| 片型 | 例子 | 內容骨架 |
|---|---|---|
| 概念講解：觀眾不懂 X，想知道它是什麼、為什麼存在 | 「Redis 是什麼」「Kafka 架構怎麼樣」「Harness Engineering 是什麼」 | 推導引擎（假裝不懂，重新發明一次） |
| 現象解釋：觀眾看到一個現象，想知道為什麼 | 「AI 畫中文為什麼像鬼畫符」「沙箱為什麼突然變成新基建」 | 現象 → 它怎麼運作（短推導）→ 為什麼出問題 → 解法 → 新瓶頸 → 回到開頭一口氣重講因果鏈；骨架見[風格檔第 8 節](../narrative-styles/xiaobai-debug.md) |
| 經驗分享：講者親手做了 X，觀眾想知道它長怎樣、為什麼這樣做 | 「公司的 LLM 平台是怎麼架的」「我們的部署架構」「專案回顧」 | [決策紀錄](../references/case-study.md)（架構圖先給，每個決定講選了什麼、為什麼、代價） |
| 操作教學、實測評測、產品示範、觀點 | 「手把手部署 X」「用 Y 寫 40 萬行專案實測」 | 不用推導引擎，但**問題鏈、用語、數字、對照**全部共用：每一步「做完 → 新問題 → 怎麼辦」，骨架見[風格檔第 8 節](../narrative-styles/xiaobai-debug.md)；畫面層照常 |

判斷不了時，看主角是誰：主角是「技術本身」就用推導引擎；主角是「做這件事的人和他的取捨」就用決策紀錄。用錯骨架時，句型檢查全部過關，聽起來還是硬套：觀眾每天在用的東西被「揭曉」，講者本人被虛構的「你」取代。

經驗分享片的 Phase 1 產出 `lesson.md` 時，改寫「架構全貌、起點限制、決定清單（每個決定四欄：選了什麼／考慮過什麼／為什麼／代價）、踩過的雷」；**動機欄查不到就留空，問講者，不要編**。Phase 2 之後的流程相同。

## Phase 1：教學設計（只寫文字）

先讀 [narrative-engine.md](../references/narrative-engine.md)，再讀 [teaching-design.md](../references/teaching-design.md)。經驗分享片改讀 [case-study.md](../references/case-study.md)，下面的推導鏈換成決定清單。

1. **選講法風格檔**（[narrative-styles/](../narrative-styles/README.md)）。結構可以借；招牌句要用使用者自己的版本。
2. **查證**，包括每個元件**為什麼要這樣設計**，以及標題背後觀眾真正的疑問。查不到設計理由就講行為，不要編動機。
3. 產出 `lesson.md`：真正的疑問、一句話結論、觀眾起點、鉤子情境、**推導鏈**（先寫一行一個概念的清單並念順，再補成表）、組裝揭曉、常見誤解、關係與階梯、一個主要比喻、**有趣的地方**（題目難處、好笑的例子、痛點清單、觀眾自己的梗；讀 [telling-it-well.md](../references/telling-it-well.md)）、預估長度。
4. 片長由概念數決定：**每個概念 40～60 秒**。60～90 秒的短片只放得下 2～3 個概念。
5. 使用者有同主題的參考影片時，先照 SKILL.md 入口 B 看它的整片結構；只學結構，不搬內容。

讓使用者確認 `lesson.md` 再往下。純文字最便宜改，分鏡和程式碼最貴。

## Phase 2：腳本

讀 [script-writing.md](../references/script-writing.md)。**先寫口語段落，念順了，再切成字幕行。** 一個概念一段，新問題從上一段解法的後果長出來，用連接詞串起因果，名字放在段落最後。反問、自問自答、類比、「說白了」只放在真正需要的地方（數量上限見推導引擎第 4 節）。語速約每秒 5.4 字。

**句子怎麼寫**，讀 [voice.md](../references/voice.md)：跟觀眾一起做（「我們可以…」），短句，每 20～40 秒一個有症狀的小問題馬上答（「怎麼辦呢？很簡單」），機制講完用「這種…就是所謂的 X」命名，「比如」給算得出來的數字。推導引擎第 4 節的句型頻率是**範圍，不是上限**：全部壓到 0 會變成念講義，voice.md 第 3 節有下限。

口語段落寫完就先檢查，不用等到分鏡（笑點標成 `<!-- 笑點：類型 -->`，推導段標題寫成 `## 推導二：概念 [推翻]`）：

```bash
python3 "$SKILL_DIR/scripts/narrative_check.py" script.md --title "影片標題"
python3 "$SKILL_DIR/scripts/voice_check.py" script.md
```

`narrative_check.py` 算骨架、概念秒數、句型密度，並列出每個笑點的時間點，超過兩分鐘沒有笑點、或機制段裡有沒標類型的笑點，都會提醒。`voice_check.py` 拿稿子和參考講者 18 部講解片比用語：參考常用而稿子太少的（太書面），和只有我們的稿才有的口頭禪（「可是」「這件事」「那一層」「代價」…）。兩個都要看；**改的是句子結構，不是換詞**。

讓使用者確認 `script.md` 再往下。

## Phase 3：逐句狀態分鏡

讀 [beat-sheet.md](../references/beat-sheet.md) 與 [teaching-moves.md](../references/teaching-moves.md)。`beats.md` 每句一列，寫出時間點、概念、畫面招式、狀態差異、舞台元素數；「推導步驟」只標關鍵的幾拍（概念的第一句、機制、定義、骨架段落）。

```bash
python3 "$SKILL_DIR/scripts/beats_md_to_json.py" beats.md beats.json
python3 "$SKILL_DIR/scripts/narrative_check.py" beats.json --title "影片標題"
```

`narrative_check.py` 有錯誤就回頭改腳本：骨架缺段、概念沒有定義、以問題出場的概念不到六成。它也會統計句型密度和類比數量：超過上限就是公式腔，回到口語段落改寫，不要只刪幾個詞。警告要有理由才保留。

分鏡過了，回 [SKILL.md](../SKILL.md) 的製作階段。這類片的製作階段要注意：

- **旁白**：給 TTS 的 `audio/narration.txt` 從 `beats.json` 的 `text` 欄組回段落（去掉 `{}` 強調標記；大數字寫國字）。
- **畫面**：視覺風格預設像素風（[style-kit.md](../references/style-kit.md)），推導步驟對應的畫面做法見 teaching-moves.md 的「推導步驟對應的畫面」；完整範例在 [examples/layers-scene.tsx](../examples/layers-scene.tsx)。
- **檢查**：用 `timeline.json` 再跑一次 `narrative_check.py --timeline timeline.json`，確認每個概念的真實秒數；其餘照 [qa-checklist.md](../references/qa-checklist.md)。
