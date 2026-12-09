#!/usr/bin/env python3
"""自己合成一段低調的新聞配樂底（沒有授權問題）：小調和弦墊底＋很輕的脈動。
用法：python3 music_bed.py out.wav --seconds 90 --bpm 72
混音時用 ffmpeg sidechaincompress 讓旁白出來時自動壓低（見 references/audio-pacing.md）。"""
import argparse, subprocess
import numpy as np
SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--seconds', type=float, default=90); ap.add_argument('--bpm', type=float, default=72)
a = ap.parse_args()
n = int(a.seconds * SR); t = np.arange(n) / SR
f = lambda m: 440 * 2 ** ((m - 69) / 12)
# Am – F – C – G（小調開頭，帶一點懸疑），每個和弦 8 拍
prog = [[57, 60, 64], [53, 57, 60], [48, 55, 64], [55, 59, 62]]
beat = 60 / a.bpm; bar = beat * 8
pad = np.zeros(n, np.float32)
for i in range(int(np.ceil(a.seconds / bar)) + 1):
    s0 = int(i * bar * SR); s1 = min(n, int((i + 1) * bar * SR + 1.5 * SR))
    if s0 >= n: break
    tt = np.arange(s1 - s0) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (bar + 1.5 - tt)) / 1.5)
    for m in prog[i % 4]:
        for det in (-0.06, 0.06):
            ph = 2 * np.pi * f(m) * (1 + det / 100) * tt
            pad[s0:s1] += (env * (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)) * 0.12).astype(np.float32)
    root = f(prog[i % 4][0] - 12)
    pad[s0:s1] += (env * np.sin(2 * np.pi * root * tt) * 0.18).astype(np.float32)
# 輕脈動：每拍一個很短的低頻「咚」
pulse = np.zeros(n, np.float32)
k = np.arange(int(0.25 * SR)) / SR
thump = (np.sin(2 * np.pi * (55 + 40 * np.exp(-k * 30)) * k) * np.exp(-k * 18)).astype(np.float32)
for i in range(int(a.seconds / beat)):
    s0 = int(i * beat * SR)
    if s0 + len(thump) < n:
        pulse[s0:s0 + len(thump)] += thump * (0.35 if i % 2 == 0 else 0.2)
mix = pad + pulse
fade = np.minimum(1, np.minimum(t / 2, (a.seconds - t) / 3)).astype(np.float32)
mix = mix * fade
mix = mix / (np.max(np.abs(mix)) or 1) * 0.8
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'lowpass=f=5000,loudnorm=I=-30:TP=-6', '-ar', '48000', a.out], input=mix.tobytes(), check=True)
print('→', a.out)
