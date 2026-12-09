---
name: explainer-video
description: 用在要做「有旁白的解說影片」的時候，不限題材：技術或知識講解（「X 是什麼？架構怎麼樣？和 Y 什麼關係」、科普、教學、給同事看的內部系統說明）、現象解釋（「為什麼會這樣」）、經驗分享（「我們的平台是怎麼架的」）、時事解讀（一件剛發生的事、人物、財報、一週市場，「幫我解讀這則新聞」「做一支像言究院那樣的片」「這週美股週報」）。也用在想學某支參考影片的畫面手法（「這支影片怎麼做的」「照這支的風格做」），或想學某個頻道的講法（「學這個頻道的講法」「蒸餾這些影片」）。使用者只說「用 Remotion 做一支影片」「把這個做成動畫」「做一支 explainer video」也適用。技術層依賴官方 remotion-best-practices。
---

# Explainer Video：有旁白的解說影片

這個 Skill 管兩件事：**怎麼講**（內容層），和**怎麼把講好的東西做成影片**（製作層：旁白、對齊、畫面、檢查）。Remotion 本身的 API、建專案、渲染，交給官方的 `remotion-best-practices`。

`SKILL_DIR` 指這個檔案所在的資料夾。所有腳本都用 `python3 "$SKILL_DIR/scripts/<腳本>"` 執行。

## 先判斷影片類型，選一本 playbook

內容層依題材分兩本 playbook。動手前先問：**觀眾點進來是想懂一個東西，還是想知道一件事怎麼了？**

| 觀眾想要的 | 類型 | playbook |
|---|---|---|
| 懂一個不懂的東西：「Redis 是什麼」「Kafka 架構怎麼樣」 | 概念講解 | [playbooks/concept.md](playbooks/concept.md)（推導引擎：假裝不懂，重新發明一次） |
| 知道一個現象為什麼會發生：「AI 畫中文為什麼像鬼畫符」 | 現象解釋 | 同上（短推導 → 為什麼出問題 → 解法 → 新瓶頸） |
| 知道講者親手做的東西長怎樣、為什麼這樣做：「我們的 LLM 平台怎麼架的」 | 經驗分享 | 同上（決策紀錄：架構圖先給，每個決定講選了什麼、為什麼、代價） |
| 跟著做、看實測、看示範：「手把手部署 X」 | 操作教學、評測 | 同上（不用推導引擎，但問題鏈、用語、數字、對照全部共用） |
| 知道一件真實發生的事怎麼了、代表什麼：判決、聲明、財報、選舉、一週市場、人物故事 | 時事解讀 | [playbooks/news.md](playbooks/news.md)（先釘住每句話的來源，再寫稿；先確認每張圖能不能用，再做畫面） |
| 新聞評論、產品開箱、觀點 | | 不走內容層，直接用下面的共用製作流程 |

判斷不了時看主角：主角是**技術本身** → concept；主角是**一件事或一個人** → news；主角是**做這件事的人和他的取捨** → concept 的決策紀錄。用錯 playbook 時，所有檢查都過，聽起來還是硬套：觀眾每天在用的東西被「揭曉」，或是一件新聞被當成概念來「推導」。

**先有內容，才有畫面。** playbook 的文字稿沒過，不要開始做畫面。

## 三種入口

| 使用者說 | 走哪條路 |
|---|---|
| 「做一支講 X 的影片」 | **A. 從主題製作**：選 playbook 寫稿 → 下面的共用製作流程 |
| 「這支影片的畫面怎麼做的」「照這支的畫面風格做 X」 | 先 **B. 拆解參考影片**（畫面），產出 `grammar.md` 與 `style.md`，再接 A |
| 「學這個頻道的講法」「這些影片的教學框架是什麼」 | 先 **C. 蒸餾創作者**（內容），產出講法風格檔，再接 A |

## 先決條件

1. **官方 Remotion skill**（技術層，做畫面才需要；只寫文字稿可以跳過）：
   ```bash
   npx skills list 2>/dev/null | grep remotion-best-practices || npx skills add remotion-dev/skills --skill remotion-best-practices
   ```
   安裝前先問使用者；全自動模式下裝在專案層級（不加 `-g`），並記在 `PROGRESS.md`。
2. `ffmpeg`／`ffprobe`、Python 3（`numpy`、`Pillow`）。
3. **旁白**：預設用 Gemini TTS（`scripts/narrate_gemini.py`，要一把 Gemini API key；免費方案每天有次數上限，一支 9 分鐘的片約 8 次呼叫）。沒有 key 時：使用者自己錄、`edge-tts`，或先做無聲版。細節見 [references/sync-and-audio.md](references/sync-and-audio.md)。
4. **逐字時間戳**：`whisper-cli`（whisper.cpp）加一個 ggml 模型（中文建議 `ggml-large-v3-turbo.bin`，約 1.6 GB，從 Hugging Face 的 `ggerganov/whisper.cpp` 下載，放在使用者指定的資料夾，下面指令的 `<ggml模型>` 就是它的路徑）。沒有模型時先問使用者要不要下載。

## 全自動模式

使用者授權全程自動時，所有「讓使用者確認」的地方改成自己判斷後繼續，並在 `PROGRESS.md` 的決策紀錄寫下決定與理由。招牌句（金句、收尾、頻道招呼）也由自己提出並記錄，交付時提醒使用者換成自己的版本。要下載東西時：whisper 模型、OFL 授權的字型可以直接下載並記在 `PROGRESS.md`；別人的照片和配樂不下載，照片用自己畫的圖卡代替、配樂用 `music_bed.py` 合成。

## 進度紀錄（每次接手先做）

在影片專案根目錄維護 `PROGRESS.md`（範本：[assets/templates/PROGRESS.template.md](assets/templates/PROGRESS.template.md)）。每次對話開始先讀它，從第一個未勾選的項目繼續；完成一項就立刻勾選並寫一行備註。不要批次補勾。

## A. 從主題製作

### 內容階段：照 playbook 走

- 概念講解、現象解釋、經驗分享、操作教學 → [playbooks/concept.md](playbooks/concept.md)，產出 `lesson.md`、`script.md`、`beats.md`。
- 時事解讀 → [playbooks/news.md](playbooks/news.md)，產出 `claims.md`、`outline.md`、`script.md`、`assets.md`。

兩本 playbook 都會告訴你在哪一步讓使用者確認。純文字最便宜改，分鏡和程式碼最貴。

### 製作階段（兩種類型共用）

`PROGRESS.md` 範本和參考文件裡的 Phase 4～6 就是這三段。

#### Phase 4：旁白與時間軸

**旁白。**

讀 [references/sync-and-audio.md](references/sync-and-audio.md)（來源怎麼選、怎麼合成）和 [references/audio-pacing.md](references/audio-pacing.md)（節奏：停頓短而密、不能有全靜音、要有配樂底）。

```bash
python3 "$SKILL_DIR/scripts/narrate_gemini.py" audio/narration.txt audio/ --voice Algieba --whisper <ggml模型> --dry-run   # 先看會切幾塊、呼叫幾次
python3 "$SKILL_DIR/scripts/narrate_gemini.py" audio/narration.txt audio/ --voice Algieba --whisper <ggml模型>
python3 "$SKILL_DIR/scripts/audio_check.py" audio/narration.wav --text audio/narration.txt
```

`audio/narration.txt` 是給 TTS 念的版本（大數字寫國字、少見字改好念的寫法），字幕照原稿；時事片由 `make_beats.py` 產出，概念片從 `beats.json` 組回段落。`audio_check.py` 量語速、停頓、響度，和 audio-pacing.md 的目標差太多就重做，不要靠加速補。配樂用 `music_bed.py` 自己合成再 sidechain 壓在旁白下，混法見 audio-pacing.md。

**逐字時間。**

```bash
python3 "$SKILL_DIR/scripts/word_timestamps.py" audio/narration.wav --model <ggml模型> --out words.json
```

**分鏡 → 時間軸。** 分鏡檔 `beats.json` 每句一拍，兩種類型來源不同：

- 概念講解：手寫 `beats.md`（每句的畫面招式、狀態差異），`python3 "$SKILL_DIR/scripts/beats_md_to_json.py" beats.md beats.json`。
- 時事解讀：直接從稿子切，`python3 "$SKILL_DIR/scripts/make_beats.py" script.md beats.json audio/narration.txt`（同時產出給 TTS 的全文；id 是 `b001` 這種三位數）。

```bash
python3 "$SKILL_DIR/scripts/align_beats.py" beats.json words.json --fps 30 --out src/timeline.ts --json timeline.json
```

輸出每個 beat 的 `start`、`trigger`（主要變化，預設句首）與 `cues`（句中的第二個變化）。程式碼一律用 beat id 引用（`'b05'`、`'b02.cross'`），不要手填幀號。改了旁白就重跑對齊，程式碼不用改。

#### Phase 5：畫面

讀 [references/stage-system.md](references/stage-system.md)。把 `assets/stage/` 複製進 Remotion 專案的 `src/stage/`，寫法是**宣告每個元素在各個 beat 的狀態**，轉場由 `useTrack` 自動補：

```tsx
const bottom = useTrack(tl, [
  {at: 'b01', y: 316},
  {at: 'b03', y: 476, motion: 'jump'},   // 先讓位
]);
```

每一刻用什麼元素，看那一刻畫面的工作，和風格無關：[references/visual-elements.md](references/visual-elements.md)。視覺風格：概念講解預設像素風（[references/style-kit.md](references/style-kit.md)）；時事解讀用 `assets/news-kit/` 的新聞元件（[references/visual-grammar.md](references/visual-grammar.md)），兩者共用 `stage/` 的時間軸引擎。**畫面要一直在動**：目標畫面在動 ≥ 25％、明顯變化 ≥ 8 次／分；時事片另加照片畫面 ≥ 50％。

#### Phase 6：檢查與上架

概念講解讀 [references/qa-checklist.md](references/qa-checklist.md)，時事解讀讀 [references/news-qa.md](references/news-qa.md)。至少要做：

- 內容：概念型用 `timeline.json` 再跑一次 `narrative_check.py`；時事型 `claims_check.py` 無錯誤，並做盲讀。
- 畫面：`python3 "$SKILL_DIR/scripts/beat_stills.py" out/draft.mp4 timeline.json --out qa/beats.jpg` 聯絡表，每張只比上一張多一個變化、文字沒被裁切。
- 同步：字幕和畫面變化對得上旁白（句首或指定的詞）。
- 好不好看：`python3 "$SKILL_DIR/scripts/video_metrics.py" out/draft.mp4`，對照上面的目標。

依官方 skill 的建議，先開 Studio 預覽給使用者看，使用者明確要求時才輸出成片。

上架：時事片產出 `publish.md`（[references/news-publish.md](references/news-publish.md)：標題、說明欄、章節時間、資料與圖片來源、免責），章節時間用 `python3 "$SKILL_DIR/scripts/chapter_times.py" timeline.json` 算。概念片有要上傳時也照這份寫。上傳由使用者自己按。

## B. 拆解參考影片（畫面）

讀 [references/reference-analysis.md](references/reference-analysis.md)。

1. 跑分析腳本，產生證據：
   ```bash
   python3 "$SKILL_DIR/scripts/analyze_reference.py" ref.mp4 --start 23.8 --end 45 --out analysis/
   ```
2. **自己看**聯絡表和連續幀。腳本只負責找候選時間點，判斷要靠眼睛。
3. 分三層記錄：**量測**／**觀察**／**詮釋**。
4. 產出 `grammar.md`（參考影片寫回成 beat sheet）與 `style.md`（網格、配色、字型、元件外觀、動畫曲線）。
5. 要逐幀重現時，用 `compare_video.py` 量 SSIM，再並排檢查。

## C. 蒸餾創作者（內容）

讀 [references/distill-creator.md](references/distill-creator.md)。從同一位創作者的一批影片（至少 5 部），萃取他怎麼講：

```bash
python3 "$SKILL_DIR/scripts/transcribe_batch.py" videos/ --model ggml-large-v3-turbo.bin --out distill/
python3 "$SKILL_DIR/scripts/distill_stats.py" distill/
```

之後**逐部讀稿寫大綱**、跨片歸納，再把每個結論當成假設檢驗。用語的部分另外跑 `voice_baseline.py` 建基準帶（看 [references/voice.md](references/voice.md) 怎麼用）。第一次蒸餾時，6 個主要結論裡有 3 個被推翻或修正，這一步不能省。產出一份講法風格檔（範本 [narrative-styles/_template.md](narrative-styles/_template.md)），重複出現的概念寫成[解釋模組](modules/_format.md)。

## B、C 共同原則

**只學手法、結構和風格，不抄內容。** 參考影片的文字、解釋原文、角色、標誌、招牌句都不能直接搬進新影片。把別人的影片換上自己的名字發布，是冒名也是侵權。

## 參考文件索引

| 文件 | 用在 |
|---|---|
| [playbooks/concept.md](playbooks/concept.md) | 概念講解、現象解釋、經驗分享、操作教學的內容流程（Phase 1～3） |
| [playbooks/news.md](playbooks/news.md) | 時事解讀的內容流程（查證、大綱、稿、素材）與畫面元件 |
| [narrative-engine.md](references/narrative-engine.md) | 概念型內容核心：七段骨架、推導循環、組裝揭曉、層級階梯、節奏 |
| [case-study.md](references/case-study.md) | 經驗分享片的內容骨架：決策紀錄 |
| [telling-it-well.md](references/telling-it-well.md) | 講得有趣：好笑的例子、笑點位置、梗要用觀眾自己的 |
| [voice.md](references/voice.md) | 講話的方式：一起做的口吻、短句、小問題馬上答、命名句、我們的稿才有的口頭禪黑名單 |
| [teaching-design.md](references/teaching-design.md) | 概念型 Phase 1：lesson.md 與推導鏈表 |
| [script-writing.md](references/script-writing.md) | 概念型 Phase 2：推導式腳本與短句規則 |
| [teaching-moves.md](references/teaching-moves.md) | 畫面層核心：教學招式、常駐主角圖 |
| [beat-sheet.md](references/beat-sheet.md) | 概念型 Phase 3：分鏡格式、完整範例、檢查清單 |
| [narrative-styles/](narrative-styles/README.md) | 講法風格檔（範本、一份從同一位創作者 28 部影片蒸餾出的範例） |
| [modules/](modules/_format.md) | 解釋模組：快取、預寫日誌、資料頁與索引 |
| [engagement.md](references/engagement.md) | 時事型：讓人看下去（5 個頻道 23 支片歸納） |
| [news-structure.md](references/news-structure.md) | 時事型：五種類型的骨架、鉤子四步、收尾 |
| [claims-and-sourcing.md](references/claims-and-sourcing.md) | 時事型：說法的狀態分級、怎麼掛來源、敏感題目 |
| [assets-and-rights.md](references/assets-and-rights.md) | 時事型：圖從哪裡來、哪些可以用、怎麼標出處 |
| [sync-and-audio.md](references/sync-and-audio.md) | 製作：旁白來源與合成、逐字時間、對齊、字幕切法 |
| [audio-pacing.md](references/audio-pacing.md) | 製作：語速、停頓、響度、配樂的目標值 |
| [stage-system.md](references/stage-system.md) | 製作：舞台元件與 `useTrack` |
| [visual-elements.md](references/visual-elements.md) | 製作：畫面元素怎麼選（和風格無關） |
| [style-kit.md](references/style-kit.md) | 製作：像素風視覺規格（概念型預設） |
| [visual-grammar.md](references/visual-grammar.md) | 製作：新聞風配色、版位、每種資訊圖什麼時候用（時事型預設） |
| [qa-checklist.md](references/qa-checklist.md) | 檢查：概念型的內容、畫面、同步、文字檢查；同題比較 |
| [news-qa.md](references/news-qa.md) | 檢查：時事型的事實、權利、聲音、畫面 |
| [news-publish.md](references/news-publish.md) | 上架：標題、說明欄、章節、免責 |
| [reference-analysis.md](references/reference-analysis.md) | B：拆解參考影片 |
| [distill-creator.md](references/distill-creator.md) | C：蒸餾創作者 |

## 腳本

| 腳本 | 作用 |
|---|---|
| `scripts/narrative_check.py` | 概念型內容檢查：骨架、概念出場方式、定義時機、每個概念秒數、句型密度（公式腔）、類比數量 |
| `scripts/voice_check.py` | 用語檢查：和參考講者比口語說法夠不夠，以及只有我們的稿才有的口頭禪 |
| `scripts/voice_baseline.py` | C：從一批逐字稿算出 voice_check 用的基準帶 |
| `scripts/claims_check.py` | 時事型：稿子和 `claims.md` 對帳，沒來源的事實句、不存在的編號、該講出處沒講的句子 |
| `scripts/engage_check.py` | 時事型：稿子會不會太乾，60 秒內的問題、章尾橋、數字換算、翻轉間隔、收尾 |
| `scripts/beats_md_to_json.py` | 概念型：`beats.md` → `beats.json`，檢查 id、指定的詞、推導步驟 |
| `scripts/make_beats.py` | 時事型：`script.md` → `beats.json`（一行字幕一拍）＋ 給 TTS 的 `narration.txt` |
| `scripts/narrate_gemini.py` | 旁白：Gemini TTS 逐塊合成、whisper 驗收、短停頓、底噪、響度正規化；有 `--dry-run` |
| `scripts/narrate_clone.py` | 旁白（選用）：用使用者自己的複製聲音合成（Qwen3-TTS＋mlx-audio），同樣的驗收與拼接 |
| `scripts/splice_chunks.py` | 只重做某幾塊旁白時，依逐字時間把新的那塊接回整段 |
| `scripts/music_bed.py` | 自己合成低調的配樂底（沒有授權問題） |
| `scripts/audio_check.py` | 量旁白或成片：語速、停頓頻率、響度 |
| `scripts/asr_segments.py` | 把音檔在停頓處切小段逐段給 whisper 聽，驗收 TTS 有沒有念錯字 |
| `scripts/word_timestamps.py` | whisper.cpp 逐字時間戳轉成通用的 `words.json` |
| `scripts/align_beats.py` | `beats.json` + `words.json` → 每個 beat 的 start／trigger 幀 |
| `scripts/beat_stills.py` | 依 timeline 在每個 beat 觸發後截圖並排成聯絡表 |
| `scripts/video_metrics.py` | 量成片：畫面在動、變化/分、照片畫面、最小聲、停頓 |
| `scripts/chapter_times.py` | 從 `timeline.json` 算每章第一拍的時間，印成說明欄用的章節時間 |
| `scripts/analyze_reference.py` | B：換場點、活躍區間、聯絡表、連續幀、配色 |
| `scripts/compare_video.py` | B：兩支影片並排，並分段計算 SSIM |
| `scripts/transcribe_batch.py` | C：批次轉逐字稿 |
| `scripts/distill_stats.py` | C：語速、句型次數、假設檢驗 |
