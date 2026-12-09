# Explainer Video｜有旁白的解說影片

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

一個給 AI 助理用的 Skill：你說「做一支講 Kafka 的影片」「幫我解讀這則新聞」「照這支的風格做」，它帶你從查證、寫稿、分鏡、旁白、對齊到 Remotion 畫面，做出一支有旁白、有字幕、畫面跟著旁白一句一變的解說影片。可用於 Claude Code、Codex 等支援 `SKILL.md` 的工具。

Remotion 本身的寫法交給官方的 [remotion-best-practices](https://github.com/remotion-dev/skills)，這個 skill 管的是**怎麼講**和**怎麼把講好的東西做出來**。

## 它會做什麼

- **先判斷你要做哪一種片，再選內容流程。**
  - 概念講解、現象解釋、經驗分享、操作教學：走「推導引擎」。不是介紹名詞，而是帶觀眾親手重新設計一次，每個概念都是上一個問題的答案。附一份從同一位創作者 28 部影片蒸餾出來的講法風格檔，以及用語檢查，稿子念起來像人在講，不像文章。
  - 時事解讀（事件、判決、財報、週報、人物）：先把每一句話的來源釘住再寫稿（`claims.md` 分官方／多家報導／單一報導／指控／傳聞），先確認每張圖的授權再做畫面；稿子有「讓人看下去」的檢查（60 秒內的謎、章尾的橋、每 60～90 秒一個翻轉、數字一定換算）。
- **製作流程兩種片共用**：Gemini TTS 旁白（逐塊合成、whisper 驗收、短停頓、底噪、響度正規化）→ whisper.cpp 逐字時間 → 分鏡對齊成時間軸 → 用 `useTrack` 宣告每個元素在各拍的狀態 → 聯絡表檢查「一句一變化」→ 量成片好不好看（畫面在動的比例、每分鐘變化次數、最小聲）。
- **兩個額外入口**：拆解一支參考影片的畫面手法（換場點、活躍區間、配色、SSIM 比對），或蒸餾一位創作者的講法（批次轉逐字稿、統計、假設檢驗、產出風格檔）。只學手法和結構，不抄內容。

## 安裝

```bash
npx skills add livejiaquan/explainer-video        # 安裝到目前專案
npx skills add livejiaquan/explainer-video -g     # 安裝到全域
```

手動安裝：把 `skills/explainer-video/` 整個資料夾複製到你的工具的 skills 目錄（Claude Code 是 `~/.claude/skills/`，Codex 是 `~/.codex/skills/`）。

做畫面時還要官方的 Remotion skill：

```bash
npx skills add remotion-dev/skills --skill remotion-best-practices
```

## 需要的東西

| 用途 | 工具 |
|---|---|
| 聲音與影片處理 | `ffmpeg`、`ffprobe` |
| 腳本 | Python 3，`numpy`、`Pillow` |
| 逐字時間戳、TTS 驗收 | `whisper-cli`（whisper.cpp）＋ 一個 ggml 模型，中文建議 `large-v3-turbo` |
| 旁白（預設） | Gemini API key，放在 `~/.config/gemini/key` 或環境變數 `GEMINI_API_KEY`；免費方案每天有呼叫次數上限，一支 9 分鐘的片約 8 次 |
| 旁白（替代） | 自己錄、`edge-tts`，或先做無聲版 |
| 畫面 | Node.js、Remotion |

## 用法

直接跟助理說要做什麼就會啟用，例如：

- 「用 explainer-video 做一支『Kafka 是什麼？架構怎麼樣？』的影片，先做到腳本就好。」
- 「幫我解讀這則新聞做成影片，像言究院那種。」
- 「這支影片的畫面怎麼做的？照它的風格做一支講 DNS 的。」

每支片在專案根目錄維護 `PROGRESS.md`，中斷再接手時從第一個沒勾的項目繼續。全自動模式下，所有「讓使用者確認」的地方會自己判斷並把理由寫進決策紀錄。

## 結構

```
skills/explainer-video/
  SKILL.md              入口：判斷類型、三種入口、共用製作流程
  playbooks/concept.md  概念講解等的內容流程（Phase 1～3）
  playbooks/news.md     時事解讀的內容流程與畫面元件
  references/           推導引擎、用語、分鏡、旁白節奏、畫面語法、檢查清單……
  narrative-styles/     講法風格檔（範本＋一份蒸餾範例）
  modules/              可重用的解釋模組（快取、預寫日誌、索引）
  scripts/              檢查與製作腳本（內容檢查、用語檢查、旁白、對齊、聯絡表、量測）
  assets/stage/         Remotion 舞台元件與 useTrack 時間軸引擎
  assets/news-kit/      新聞風資訊圖元件
  evals/                五組測試案例（三組概念型、兩組時事型）
```

## 測過什麼

- 概念型：同一組三個題目（Docker 同題、Kafka 新題、公司內部平台）用沒有 session 記憶的 subagent 從零寫稿，推導引擎版 11/11 項通過，改寫前的版本 4/11。之後三輪換題、換片型試跑，用語檢查都是 0 警告，而改之前的稿是 7～16 條。
- 時事型：兩組案例（事件解讀、一次看懂）有 skill 與沒有 skill 各跑一次，通過率 95% 對 15%。
- 製作流程：在幾支 5～13 分鐘的成片上走完整條（旁白、對齊 0 警告、聯絡表、量測）。Gemini TTS 的旁白腳本在合併成這個 skill 時只做了短句的端到端測試，還沒拿它做完一支完整的片。

## 授權

MIT。參考影片的講法、結構是學來的方法，可以借用；任何創作者的原文、角色、招牌句都不在這個 repo 裡，也不該被搬進你的影片。
