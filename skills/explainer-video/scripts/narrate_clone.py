#!/usr/bin/env python3
"""用聲音複製模型（Qwen3-TTS Base + mlx-audio）合成旁白：逐塊合成、whisper 驗收、不像就重抽。

要用裝了 mlx-audio 的 Python 執行（只複製使用者本人的聲音）：
  /path/to/voice-clone/.venv/bin/python narrate_clone.py narration.txt audio/clone \\
      --ref-audio ref.wav --ref-text ref.txt --model-dir /path/to/voice-clone/model

narration.txt：段落之間空一行；句子用。？！結尾；想多停一下的地方寫 ⏸。
輸出：outdir/narration.wav（48 kHz、−16 LUFS）、narration-raw.wav、clone-log.json（每塊的分數與辨識結果）。

為什麼這樣做（2026-11 兩支片的經驗）：
- 一次生成太長容易漏字、念歪，所以每塊最多 70 字。
- 模型偶爾停不下來（10 秒的句子生成 72 秒），所以依字數限制 max_tokens（每秒約 12.5 個 token）。
- 每塊交給 whisper 聽、和稿子比相似度，低於 0.9 就換種子重抽，最多 5 次，留最像的。
- 參考錄音的結尾會被模型「接下去」（原錄音結尾的「我覺得」出現在每一句開頭），參考錄音要停在完整句子後的停頓。
- 停頓：言究院的停頓短而密（中位 0.2 秒），而且停頓裡永遠有底噪或配樂；我們插長的全靜音停頓，聽起來是「卡」。
  所以預設塊間只停 0.18 秒、段間 0.6 秒、頭尾淡入淡出、加 −52 dBFS 底噪；語氣連貫靠 --max-chars 加長每塊。
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')

import numpy as np
import mlx.core as mx
from mlx_audio.audio_io import write as write_audio
from mlx_audio.tts.utils import load_model
from mlx_audio.utils import load_audio

PUNCT = re.compile(r'[\s，。、！？!?,.:;：；「」『』《》〈〉（）()…—\-~～·%⏸]')
MAX_CHARS = 70  # 可用 --max-chars 改
MARK = '⏸'


def to_tw(s):
    r = subprocess.run(['opencc', '-c', 's2tw'], input=s, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else s


def norm(s):
    return PUNCT.sub('', to_tw(s)).lower()


def units(s):
    return len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[A-Za-z0-9.%]+', s))


def chunks(paragraph):
    """切成 (文字, 後面要不要加長停頓)。⏸ 一定是切點。"""
    out = []
    for piece_i, piece in enumerate(paragraph.split(MARK)):
        cur = []
        for s in re.findall(r'[^。？！]+[。？！]?」?', piece):
            if cur and len(cur[-1]) + len(s) <= MAX_CHARS:
                cur[-1] += s
            else:
                cur.append(s)
        cur = [c.strip() for c in cur if c.strip()]
        if not cur:
            continue
        for j, c in enumerate(cur):
            last_of_piece = j == len(cur) - 1
            out.append((c, last_of_piece and piece_i < paragraph.count(MARK)))
    return out


def heard(audio, sr, tmp, whisper):
    write_audio(str(tmp / 'chunk.wav'), mx.array(audio), sr)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(tmp / 'chunk.wav'), '-ar', '16000', '-ac', '1', str(tmp / 'chunk16.wav')], check=True)
    subprocess.run(['whisper-cli', '-m', whisper, '-l', 'zh', '-nt', '-np', '-otxt', '-of', str(tmp / 'asr'), str(tmp / 'chunk16.wav')],
                   capture_output=True, check=True)
    return (tmp / 'asr.txt').read_text(encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('text')
    ap.add_argument('outdir')
    ap.add_argument('--ref-audio', required=True, help='參考錄音（10～20 秒，停在完整句子後）')
    ap.add_argument('--ref-text', required=True, help='參考錄音的逐字稿（檔案路徑或直接文字），要一字不差')
    ap.add_argument('--model-dir', required=True, help='Qwen3-TTS Base 模型資料夾')
    ap.add_argument('--whisper', required=True, help='whisper.cpp ggml 模型路徑')
    ap.add_argument('--max-chars', type=int, default=70, help='每塊最多幾字；越長語氣越連貫，但越容易念歪')
    ap.add_argument('--gap-sentence', type=float, default=0.18, help='塊與塊之間的停頓')
    ap.add_argument('--gap-para', type=float, default=0.6)
    ap.add_argument('--gap-mark', type=float, default=0.35, help='⏸ 額外加的停頓')
    ap.add_argument('--fade', type=float, default=0.03, help='每塊頭尾淡入淡出秒數，避免接縫爆音')
    ap.add_argument('--room', type=float, default=-52.0, help='全片底噪（dBFS），避免停頓變成完全無聲；設 0 關掉')
    ap.add_argument('--tempo', type=float, default=1.0, help='整體加速，建議 ≤1.08')
    ap.add_argument('--lufs', type=float, default=-16.0)
    ap.add_argument('--temperature', type=float, default=0.8)
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--only', type=int, help='只做第幾段（從 1 開始），試音用')
    a = ap.parse_args()
    global MAX_CHARS
    MAX_CHARS = a.max_chars

    ref_text = Path(a.ref_text).read_text(encoding='utf-8').strip() if Path(a.ref_text).exists() else a.ref_text
    paras = [p.strip() for p in Path(a.text).read_text(encoding='utf-8').split('\n\n') if p.strip()]
    if a.only:
        paras = [paras[a.only - 1]]
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='narrate-', dir=out))

    mx.set_memory_limit(7 * 1024**3)
    t0 = time.monotonic()
    model = load_model(a.model_dir)
    sr = model.sample_rate
    reference = load_audio(a.ref_audio, sample_rate=sr)
    silence = lambda s: np.zeros(int(sr * s), np.float32)  # noqa: E731

    pieces, log = [], []
    for pi, para in enumerate(paras):
        for ci, (text, long_pause) in enumerate(chunks(para)):
            expect = units(text) / 4.5
            best, tries = None, 0
            for attempt in range(5):
                tries += 1
                mx.random.seed(a.seed + 100 * attempt + 10 * pi + ci)
                parts = []
                for r in model.generate(text=text, lang_code='Chinese', ref_audio=reference, ref_text=ref_text,
                                        temperature=a.temperature, max_tokens=int(expect * 12.5 * 1.8) + 36):
                    mx.eval(r.audio)
                    parts.append(np.array(r.audio, dtype=np.float32))
                cand = np.concatenate(parts) if parts else np.zeros(1, np.float32)
                secs = len(cand) / sr
                asr = heard(cand, sr, tmp, a.whisper)
                score = difflib.SequenceMatcher(None, norm(text), norm(asr), autojunk=False).ratio()
                if not (0.6 * expect <= secs <= 1.5 * expect + 2):
                    score -= 0.3
                if best is None or score > best[0]:
                    best = (score, cand, asr, attempt)
                if score >= 0.9:
                    break
                print(f'  重做（{secs:.1f} 秒、相似度 {score:.2f}）聽到：{asr.strip()[:30]}', flush=True)
            score, audio, asr, attempt = best
            log.append({'para': pi + 1, 'chunk': ci + 1, 'text': text, 'seconds': round(len(audio) / sr, 2), 'expected': round(expect, 1),
                        'kept_attempt': attempt + 1, 'tries': tries, 'score': round(score, 3), 'heard': asr.strip(), 'long_pause': long_pause})
            print(f'段 {pi + 1}-{ci + 1}：{len(audio) / sr:.1f} 秒  相似度 {score:.2f}  {text[:20]}…', flush=True)
            n = int(a.fade * sr)
            if n and len(audio) > 2 * n:
                ramp = np.linspace(0, 1, n, dtype=np.float32)
                audio = audio.copy()
                audio[:n] *= ramp
                audio[-n:] *= ramp[::-1]
            pieces += [audio, silence(a.gap_sentence + (a.gap_mark if long_pause else 0))]
        pieces[-1] = silence(a.gap_para)

    full = np.concatenate(pieces)
    full = full * (0.8 / (float(np.max(np.abs(full))) or 1.0))
    if a.room:
        # 很小聲的粉紅噪音當底噪：真人錄音的停頓裡永遠有房間的聲音，數位全靜音聽起來像斷線
        rng = np.random.default_rng(0)
        w = rng.standard_normal(len(full)).astype(np.float32)
        pink = np.cumsum(w) - np.convolve(np.cumsum(w), np.ones(400) / 400, mode='same')
        pink = pink / (np.std(pink) or 1) * (10 ** (a.room / 20))
        full = full + pink.astype(np.float32)
    raw = out / 'narration-raw.wav'
    write_audio(str(raw), mx.array(full), sr)
    final = out / 'narration.wav'
    af = (f'atempo={a.tempo},' if a.tempo != 1.0 else '') + f'loudnorm=I={a.lufs}:TP=-1.5:LRA=11'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', af, '-ar', '48000', str(final)], check=True)
    meta = {k: getattr(a, k) for k in ('ref_audio', 'tempo', 'gap_sentence', 'gap_para', 'gap_mark', 'lufs', 'temperature', 'seed')}
    meta.update({'elapsed_seconds': round(time.monotonic() - t0, 1), 'peak_memory_gib': round(mx.get_peak_memory() / 1024**3, 2), 'chunks': log})
    (out / 'clone-log.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    low = [c for c in log if c['score'] < 0.9]
    print(f'完成：{len(log)} 塊，{sum(c["tries"] for c in log)} 次生成，{len(low)} 塊低於 0.9，{meta["elapsed_seconds"]} 秒')
    for c in low:
        print(f'  段 {c["para"]}-{c["chunk"]} {c["score"]}：{c["text"][:24]}… 聽到：{c["heard"][:24]}')


if __name__ == '__main__':
    main()
