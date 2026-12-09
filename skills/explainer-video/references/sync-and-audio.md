# 旁白與時間對齊（Phase 4）

畫面的節奏完全跟著旁白走，所以**先有旁白，才有時間軸**。不要先排畫面再配音。

## 1. 取得旁白

| 來源 | 做法 | 注意 |
|---|---|---|
| Gemini TTS（預設） | `python3 "$SKILL_DIR/scripts/narrate_gemini.py" narration.txt audio/ --voice Algieba --whisper <ggml模型>` | 要 Gemini API key（`~/.config/gemini/key` 或 `GEMINI_API_KEY`）；免費方案每天有呼叫次數上限，先 `--dry-run` 看要幾次。低音男聲 Algieba 念錯字最少，Charon、Iapetus 也可以 |
| 使用者自己錄 | 照 `beats.md` 的旁白欄念，一句一口氣 | 句與句之間留約 0.2 秒空白，對齊比較準 |
| edge-tts | `edge-tts --voice zh-TW-HsiaoChenNeural --text "…" --write-media narration.mp3` | 免費、不用 key；先問使用者要不要安裝；整段一次生成，語氣比較連貫 |
| 使用者自己的複製聲音 | `narrate_clone.py`（Qwen3-TTS＋mlx-audio；逐塊 whisper 驗收、重抽） | 只複製使用者本人的聲音；咬字和口音比商用 TTS 差，先給使用者聽小樣 |
| 當天 Gemini 次數不夠 | 已合成的塊存在 `audio/chunks/`，隔天接著跑會沿用；趕時間就先用 edge-tts 做草稿版，之後只換音檔重跑對齊 | 程式碼用 beat id，不用改 |
| 先做無聲版 | 每句用「字數 ÷ 4.5 秒」估時長，手寫 `words.json` | 之後配音時重新對齊即可，程式碼不用改 |

給 TTS 的 `narration.txt` 和字幕可以不同：大數字寫國字（「121 億」會被念成「121」）、百分比寫「百分之」、少見字和縮寫改成好念的寫法。合成完用 `asr_segments.py` 逐段聽一次，人名、專有名詞特別要抽聽。

**節奏別只看語速。**「聲音複製」那支片語速 4.9 字／秒、每分鐘只有 6.5 次 0.35 秒以上的停頓、響度 −27 LUFS，被說「喘不過氣」；另一支插了長的全靜音停頓，被說「講話很卡」。目標值和配樂混法見 [audio-pacing.md](audio-pacing.md)，用 `audio_check.py` 量。

## 2. 逐字時間

```bash
python3 "$SKILL_DIR/scripts/word_timestamps.py" narration.wav --model ggml-medium.bin --out words.json
```

- 用 whisper.cpp（`whisper-cli`）。中文建議 medium 以上的模型；沒有模型先問使用者要不要下載。
- whisper 常輸出簡體字或錯字。不用手改 `words.json`，`align_beats.py` 會先轉成台灣繁體、去掉標點再比對，對不上的地方用模糊比對並印出警告。
- 用其他工具也可以，只要輸出同格式：`{"words": [{"text": "那麼", "start": 0.12, "end": 0.48}]}`。

## 3. 對齊分鏡

```bash
python3 "$SKILL_DIR/scripts/align_beats.py" beats.json words.json --out src/timeline.ts --json timeline.json
```

每個 beat 得到三個幀號：

| 欄位 | 意思 | 用在 |
|---|---|---|
| `start` | 這句開始念 | 字幕換句 |
| `trigger` | 主要變化 | `useTrack` 的 `at: 'b05'` |
| `cues.<name>` | 同一句裡的第二個變化 | `useTrack` 的 `at: 'b02.cross'` |

### trigger 預設在句首

實測參考影片，17 個有變化的拍裡，有 15 拍的畫面變化落在換句前後 2 幀內，也就是**句首**。所以 `beats.json` 不填 `trigger` 時就用句首（再提早 1 幀）。

只有兩種情況要填觸發詞：

- 要出現的東西在句子後段才念到，例如「模型和**顯卡**」，GPU 方塊要等念到「顯卡」才出現。
- 同一句裡有第二個變化，用 `cues`：

```json
{"id": "b02", "text": "怎樣才能在不增加{GPU}的前提下", "move": "M2",
 "cues": [{"name": "cross", "word": "前提下"}]}
```

改了旁白或重新配音，就重新跑 `align_beats.py`。程式碼裡只用 beat id，所以不用改任何幀號。

## 4. 字幕規則

- 字幕文字就是 `beats.json` 的 `text`，`{}` 內是強調詞。
- 換句時框體先縮 1 幀，然後每幀打出 2 個字。
- 清場拍（move 含 M11）字幕框消失 1 幀，再用 3 幀從中間展開。
- 字幕框寬度跟著字數變（實測：寬度 ≈ 122 + 52 × 中文字數，1080p）。

## 5. 音軌放進 Remotion

把音檔放到 `public/`，在根組件加上：

```tsx
<Audio src={staticFile('narration.wav')} />
```

Composition 的 `durationInFrames` 用 `TIMELINE.durationInFrames`。
