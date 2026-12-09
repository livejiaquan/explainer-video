#!/usr/bin/env python3
"""用 Gemini TTS 合成旁白：逐塊合成、whisper 驗收、短停頓、底噪、響度正規化。

用法：
  python3 narrate_gemini.py narration.txt audio/ --voice Algieba --whisper ggml-large-v3-turbo.bin --dry-run
  python3 narrate_gemini.py narration.txt audio/ --voice Algieba --whisper ggml-large-v3-turbo.bin

narration.txt：段落之間空一行；句子用。？！結尾；想多停一下的地方寫 ⏸（會變成切點並加長停頓）。
輸出：outdir/narration.wav（48 kHz、−16 LUFS）、narration-raw.wav、chunks/NN.wav（每塊原始音訊）、tts-log.json。

API key：--key-file（預設 ~/.config/gemini/key）或環境變數 GEMINI_API_KEY。不要把 key 印出來或寫進專案。
免費方案每天有呼叫次數上限（2026 年底約 10 次／天），所以：
- 先 --dry-run 看會切幾塊；每塊預設最多 400 字，一塊約 1～1.5 分鐘音訊。
- 每塊合成後存在 chunks/，重跑會直接沿用，不會再花次數；要重做某幾塊用 --redo 3,7。
- 驗收不像預設只警告不重抽（--retries 0），自己聽過再決定用 --redo 重做哪幾塊。

為什麼這樣拼接：參考頻道的停頓短而密（中位 0.2 秒），而且停頓裡永遠有底噪或配樂；插長的全靜音停頓聽起來是「卡」。
所以塊間只停 --gap-chunk 秒、⏸ 再加 --gap-mark 秒、頭尾淡入淡出、加 −52 dBFS 的底噪。
"""
import argparse
import base64
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

MARK = '⏸'
SR = 48000
PUNCT = re.compile(r'[\s，。、！？!?,.:;：；「」『』《》〈〉（）()…—\-~～·%⏸]')
DEFAULT_STYLE = '台灣口音的國語，像台灣的 YouTuber 在跟觀眾講一件重要的事，語氣自然、有起伏，語速中等偏快'


def units(s):
    return len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[A-Za-z0-9.%]+', s))


S2T_SWIFT = '''import Foundation
let d = FileHandle.standardInput.readDataToEndOfFile()
let s = NSMutableString(string: String(data: d, encoding: .utf8) ?? "")
CFStringTransform(s, nil, "Simplified-Traditional" as CFString, false)
print(s)'''
_warned = []


def to_tw(s):
    """whisper 常輸出簡體；有 opencc 用 opencc，macOS 沒裝就用內建 ICU（swift），都沒有就原樣比對。"""
    import shutil
    if shutil.which('opencc'):
        r = subprocess.run(['opencc', '-c', 's2tw'], input=s, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else s
    if shutil.which('swift'):
        tmp = Path(tempfile.gettempdir()) / 'narrate_s2t.swift'
        tmp.write_text(S2T_SWIFT)
        r = subprocess.run(['swift', str(tmp)], input=s.encode(), capture_output=True, timeout=600)
        return r.stdout.decode().rstrip('\n') if r.returncode == 0 else s
    if not _warned:
        _warned.append(1)
        print('警告：沒有 opencc 也沒有 swift，簡體辨識結果不轉繁體，相似度會偏低', file=sys.stderr)
    return s


def norm(s):
    """比對前：阿拉伯數字轉國字（稿子給 TTS 的是國字，whisper 聽回來是數字）、簡轉繁、去標點。"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from make_beats import num_to_zh
    s = re.sub(r'\d[\d,]*(?:\.\d+)?', lambda m: num_to_zh(m.group(0)), s)
    return PUNCT.sub('', to_tw(s)).lower()


def chunks(text, max_chars):
    """段落 → [(文字, 後面要不要加長停頓)]。段落邊界和 ⏸ 一定是切點；同一段內的句子盡量併成一塊。"""
    out = []
    for para in [p.strip() for p in text.split('\n\n') if p.strip()]:
        pieces = para.split(MARK)
        for pi, piece in enumerate(pieces):
            cur = []
            for s in re.findall(r'[^。？！]+[。？！]?」?', piece):
                if cur and units(cur[-1]) + units(s) <= max_chars:
                    cur[-1] += s
                else:
                    cur.append(s)
            cur = [c.strip() for c in cur if c.strip()]
            for j, c in enumerate(cur):
                out.append((c, j == len(cur) - 1 and pi < len(pieces) - 1))
        if out:
            out[-1] = (out[-1][0], 'para')
    return out


def read_key(path):
    env = os.environ.get('GEMINI_API_KEY')
    if env:
        return env.strip()
    p = Path(path).expanduser()
    if not p.exists():
        sys.exit(f'找不到 API key：設環境變數 GEMINI_API_KEY，或放在 {p}（chmod 600）')
    return p.read_text().strip()


def tts(text, a, key):
    item = {'type': 'text', 'text': text}
    if a.style:
        item['annotations'] = [{'type': 'speech_metadata', 'style': a.style}]
    body = {'model': a.model, 'input': [{'type': 'user_input', 'content': [item]}],
            'response_format': {'type': 'audio'}, 'generation_config': {'speech_config': [{'voice': a.voice}]}}
    req = urllib.request.Request(a.endpoint, json.dumps(body).encode(),
                                 {'x-goog-api-key': key, 'Content-Type': 'application/json'})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise SystemExit(f'HTTP {e.code}：{e.read().decode()[:400]}')
    aud = [c for s in d.get('steps', []) if s.get('type') == 'model_output' for c in s.get('content', []) if c.get('type') == 'audio']
    if not aud:
        raise SystemExit(f'沒有音訊：{json.dumps(d, ensure_ascii=False)[:400]}')
    return base64.b64decode(aud[-1]['data']), d.get('usage')


def write_wav_bytes(raw, path):
    """API 回傳的是 WAV 容器就直接存；不是就當 24 kHz 16-bit 單聲道 PCM 包起來。"""
    if raw[:4] == b'RIFF':
        Path(path).write_bytes(raw)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-', str(path)],
                       input=raw, check=True)


def load_f32(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def heard(path, whisper):
    """切成小段逐段聽，整段一次丟 whisper 會跳句、幻聽。"""
    here = Path(__file__).resolve().parent
    r = subprocess.run([sys.executable, str(here / 'asr_segments.py'), str(path), '--model', whisper],
                       capture_output=True, text=True)
    if r.returncode:
        print(f'  whisper 失敗：{r.stderr.strip()[:200]}', file=sys.stderr)
        return ''
    return r.stdout.replace('\n', '')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('text')
    ap.add_argument('outdir')
    ap.add_argument('--voice', default='Algieba', help='Gemini 聲音名；低音男聲 Algieba、Charon、Iapetus 都可以')
    ap.add_argument('--style', default=DEFAULT_STYLE, help='語氣描述；空字串就不送')
    ap.add_argument('--model', default='gemini-3.8-flash-tts')
    ap.add_argument('--endpoint', default='https://generativelanguage.googleapis.com/v1beta/interactions')
    ap.add_argument('--key-file', default='~/.config/gemini/key')
    ap.add_argument('--max-chars', type=int, default=400, help='每塊最多幾字；越長語氣越連貫、呼叫越少')
    ap.add_argument('--whisper', help='whisper.cpp ggml 模型路徑；不給就不驗收')
    ap.add_argument('--retries', type=int, default=0, help='相似度低於 --min-score 時最多重抽幾次（每次都花一次呼叫）')
    ap.add_argument('--min-score', type=float, default=0.9)
    ap.add_argument('--redo', default='', help='強制重做的塊，從 1 開始，例如 3,7')
    ap.add_argument('--gap-chunk', type=float, default=0.25, help='塊與塊之間的停頓（秒）')
    ap.add_argument('--gap-para', type=float, default=0.6, help='段落之間的停頓')
    ap.add_argument('--gap-mark', type=float, default=0.35, help='⏸ 額外加的停頓')
    ap.add_argument('--fade', type=float, default=0.03)
    ap.add_argument('--room', type=float, default=-52.0, help='全片底噪（dBFS）；設 0 關掉')
    ap.add_argument('--tempo', type=float, default=1.0, help='整體加速，建議 ≤ 1.08')
    ap.add_argument('--lufs', type=float, default=-16.0)
    ap.add_argument('--dry-run', action='store_true', help='只列出切塊與呼叫次數，不呼叫 API')
    a = ap.parse_args()

    text = Path(a.text).read_text(encoding='utf-8')
    plan = chunks(text, a.max_chars)
    out = Path(a.outdir)
    cdir = out / 'chunks'
    redo = {int(x) for x in a.redo.split(',') if x.strip()}
    todo = [i for i in range(len(plan)) if (i + 1) in redo or not (cdir / f'{i + 1:02d}.wav').exists()]
    total_units = sum(units(c) for c, _ in plan)
    print(f'{len(plan)} 塊、{total_units} 字、預估 {total_units / 4.5 / 60:.1f} 分鐘；這次要呼叫 {len(todo)} 次（其餘沿用 chunks/）')
    if a.whisper and not Path(a.whisper).exists():
        print(f'警告：找不到 whisper 模型 {a.whisper}，真的跑會失敗', file=sys.stderr)
    if not os.environ.get('GEMINI_API_KEY') and not Path(a.key_file).expanduser().exists():
        print(f'警告：找不到 API key（環境變數 GEMINI_API_KEY 或 {a.key_file}）', file=sys.stderr)
    if a.dry_run:
        for i, (c, pause) in enumerate(plan):
            print(f'  {i + 1:02d} [{units(c):3d} 字{"，⏸" if pause is True else "，段尾" if pause == "para" else ""}] {c[:40]}…')
        return

    key = read_key(a.key_file)
    out.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(exist_ok=True)
    log, calls, t0 = [], 0, time.monotonic()
    for i, (c, pause) in enumerate(plan):
        wav = cdir / f'{i + 1:02d}.wav'
        entry = {'chunk': i + 1, 'text': c, 'units': units(c)}
        if i in todo:
            best = None
            for attempt in range(a.retries + 1):
                raw, usage = tts(c, a, key)
                calls += 1
                with tempfile.NamedTemporaryFile(suffix='.wav', dir=cdir, delete=False) as tf:
                    write_wav_bytes(raw, tf.name)
                score, asr = None, ''
                if a.whisper:
                    asr = heard(tf.name, a.whisper)
                    score = difflib.SequenceMatcher(None, norm(c), norm(asr), autojunk=False).ratio()
                if best is None or (score or 0) > (best[0] or 0):
                    if best:
                        os.unlink(best[1])
                    best = (score, tf.name, asr, usage)
                else:
                    os.unlink(tf.name)
                if score is None or score >= a.min_score:
                    break
                if attempt < a.retries:
                    print(f'  第 {i + 1} 塊相似度 {score:.2f}，重抽…', flush=True)
            os.replace(best[1], wav)
            entry.update({'score': best[0], 'heard': best[2], 'usage': best[3]})
        else:
            entry['reused'] = True
            if a.whisper:
                asr = heard(wav, a.whisper)
                entry.update({'score': difflib.SequenceMatcher(None, norm(c), norm(asr), autojunk=False).ratio(), 'heard': asr})
        secs = len(load_f32(wav)) / SR
        entry['seconds'] = round(secs, 2)
        s = f'  相似度 {entry["score"]:.2f}' if entry.get('score') is not None else ''
        print(f'第 {i + 1:02d} 塊：{secs:.1f} 秒{s}  {c[:24]}…', flush=True)
        log.append(entry)

    # 拼接
    silence = lambda s: np.zeros(int(SR * s), np.float32)  # noqa: E731
    pieces = []
    for i, (c, pause) in enumerate(plan):
        audio = load_f32(cdir / f'{i + 1:02d}.wav')
        n = int(a.fade * SR)
        if n and len(audio) > 2 * n:
            ramp = np.linspace(0, 1, n, dtype=np.float32)
            audio[:n] *= ramp
            audio[-n:] *= ramp[::-1]
        gap = a.gap_para if pause == 'para' else a.gap_chunk + (a.gap_mark if pause is True else 0)
        pieces += [audio, silence(gap)]
    full = np.concatenate(pieces[:-1]) if pieces else silence(0.1)
    full = full * (0.8 / (float(np.max(np.abs(full))) or 1.0))
    if a.room:
        rng = np.random.default_rng(0)
        w = rng.standard_normal(len(full)).astype(np.float32)
        pink = np.cumsum(w) - np.convolve(np.cumsum(w), np.ones(400) / 400, mode='same')
        pink = pink / (np.std(pink) or 1) * (10 ** (a.room / 20))
        full = full + pink.astype(np.float32)
    raw = out / 'narration-raw.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', str(raw)],
                   input=full.astype(np.float32).tobytes(), check=True)
    final = out / 'narration.wav'
    af = (f'atempo={a.tempo},' if a.tempo != 1.0 else '') + f'loudnorm=I={a.lufs}:TP=-1.5:LRA=11'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', af, '-ar', str(SR), str(final)], check=True)

    meta = {k: getattr(a, k) for k in ('voice', 'model', 'style', 'max_chars', 'gap_chunk', 'gap_para', 'gap_mark', 'room', 'tempo', 'lufs')}
    meta.update({'api_calls': calls, 'elapsed_seconds': round(time.monotonic() - t0, 1), 'chunks': log})
    (out / 'tts-log.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    low = [c for c in log if c.get('score') is not None and c['score'] < a.min_score]
    print(f'完成：{len(log)} 塊，{calls} 次呼叫，{len(low)} 塊低於 {a.min_score}，{meta["elapsed_seconds"]} 秒 → {final}')
    for c in low:
        print(f'  第 {c["chunk"]} 塊 {c["score"]:.2f}：{c["text"][:24]}… 聽到：{c["heard"][:24]}（要重做：--redo {c["chunk"]}）')


if __name__ == '__main__':
    main()
