#!/usr/bin/env python3
"""把重做的幾塊旁白接回整段：用逐字時間找到「從哪句開始、到哪句之前」，在附近最安靜的地方切，換成新的那塊。

用法：
  python3 splice_chunks.py full.wav words.json out.wav \\
      --replace "據自由時報|至於小沈|retry/a/narration.wav" \\
      --replace "檢方要把|10月19|retry/b/narration.wav"

起點、終點字串用 whisper 聽到的字（數字是阿拉伯數字；簡體會先轉繁體再比）。
新的那塊會去掉頭尾多餘的靜音，前後各補 0.15 秒從原檔取的底噪，接點做 20 毫秒交叉淡化，最後整段 loudnorm −16 LUFS。
"""
import argparse
import json
import subprocess
import numpy as np

SR = 48000


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def chars(words):
    conv = subprocess.run(['opencc', '-c', 's2tw'], input='\n'.join(w['text'].replace('\n', ' ') for w in words), capture_output=True, text=True).stdout.split('\n')
    out = []
    for w, tw in zip(words, conv):
        t = ''.join(ch for ch in tw if ch.strip() and ch not in '，。、！？,.!?：:「」')
        for i, ch in enumerate(t):
            out.append((ch, w['start'] + (w['end'] - w['start']) * i / max(1, len(t))))
    return out


def find(cs, needle, after=0.0):
    s = ''.join(c for c, _ in cs)
    for i in range(len(s)):
        i = s.find(needle, i)
        if i < 0:
            break
        if cs[i][1] >= after:
            return cs[i][1]
    raise SystemExit(f'找不到「{needle}」（{after:.1f} 秒之後）')


def quiet(a, t, win=0.9):
    """t 前 win 秒內最安靜的 40 毫秒中點（樣本位置）"""
    hop = int(0.01 * SR)
    lo, hi = max(0, int((t - win) * SR)), int((t + 0.05) * SR)
    best, bi = None, lo
    for i in range(lo, hi - 4 * hop, hop):
        e = float(np.mean(a[i:i + 4 * hop] ** 2))
        if best is None or e < best:
            best, bi = e, i + 2 * hop
    return bi


def trim(a, thr=0.01, keep=0.05):
    nz = np.nonzero(np.abs(a) > thr)[0]
    if not len(nz):
        return a
    return a[max(0, nz[0] - int(keep * SR)): nz[-1] + int(keep * SR)]


def xfade(a, b, n=int(0.02 * SR)):
    if len(a) < n or len(b) < n:
        return np.concatenate([a, b])
    r = np.linspace(0, 1, n, dtype=np.float32)
    return np.concatenate([a[:-n], a[-n:] * (1 - r) + b[:n] * r, b[n:]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('full')
    ap.add_argument('words')
    ap.add_argument('out')
    ap.add_argument('--replace', action='append', required=True, help='起點字串|終點字串|新的 wav')
    a = ap.parse_args()
    full = load(a.full)
    cs = chars(json.load(open(a.words))['words'])
    jobs = []
    for r in a.replace:
        s, e, wav = r.split('|')
        ts = find(cs, s)
        te = find(cs, e, after=ts)
        jobs.append((quiet(full, ts), quiet(full, te), wav, s, e))
    jobs.sort()
    out, pos = np.zeros(0, np.float32), 0
    room = full[jobs[0][0] - int(0.15 * SR): jobs[0][0]] if jobs[0][0] > int(0.15 * SR) else np.zeros(int(0.15 * SR), np.float32)
    for p0, p1, wav, s, e in jobs:
        new = np.concatenate([room, trim(load(wav)), room])
        out = xfade(np.concatenate([out, full[pos:p0]]), new)
        pos = p1
        print(f'「{s}」{p0 / SR:.2f}s ～「{e}」{p1 / SR:.2f}s：原長 {(p1 - p0) / SR:.1f}s → 新長 {len(new) / SR:.1f}s')
    out = xfade(out, full[pos:])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', a.out], input=out.tobytes(), check=True)
    print(f'→ {a.out}，全長 {len(out) / SR / 60:.2f} 分鐘')


if __name__ == '__main__':
    main()
