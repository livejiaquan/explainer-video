# 上架前檢查

## 事實

- [ ] `python3 "$SKILL_DIR/scripts/claims_check.py" script.md claims.md` 沒有錯誤；警告逐條看過。
- [ ] 每個指控都有另一方的回應，或寫明「沒有回應」。
- [ ] 盲讀：把 `script.md`（拿掉 `[c…]` 標記）交給一個沒看過資料的 subagent，請它列出「聽起來像事實、但其實是推測或單一來源」的句子。列出來的句子，回去加出處或改成判斷語氣。
- [ ] 日期、時區、金額單位（億／兆、美元／台幣）都對過原始來源。
- [ ] 資訊截止時間寫在 `claims.md` 最上面和說明欄。

## 權利

- [ ] `assets.md` 每一列都有授權，或標「自己畫的」。
- [ ] 畫面上每張照片右上角都有出處小字。
- [ ] 沒有新聞社照片、別人的影片片段、AI 生成的真人圖像。

## 聲音

- [ ] `python3 "$SKILL_DIR/scripts/audio_check.py" audio/narration.wav --text narration.txt`：語速 3.8～4.4 字／秒、0.35 秒以上的長停頓每分鐘不超過 6 次、旁白約 −16 LUFS（目標值見 audio-pacing.md；成片有配樂會量得偏少，量旁白音檔最準）。
- [ ] 人名、地名、公司名念對了（whisper 辨識結果對不上的地方，請使用者聽）。

## 畫面

- [ ] `python3 "$SKILL_DIR/scripts/beat_stills.py"` 聯絡表：文字沒有被裁切或擠出框，出處小字看得到。
- [ ] 大標和照片沒有打架（照片有壓暗）。
- [ ] 章節卡和說明欄的章節時間一致。
- [ ] `python3 "$SKILL_DIR/scripts/video_metrics.py" <成片>`：畫面在動 ≥ 25％、明顯變化 ≥ 8 次／分、照片畫面 ≥ 50％、最小聲不低於 −60 dB。
