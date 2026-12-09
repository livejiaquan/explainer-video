#!/usr/bin/env python3
"""把音檔在停頓處切成小段，逐段給 whisper 聽，印出聽到的文字。

用法：python3 asr_segments.py narration.wav --model ggml-large-v3-turbo.bin [--json out.json]

為什麼要切：整段一次丟給 whisper 會跳句、幻聽；切成每段 6～12 秒逐段聽，才能拿來驗收 TTS 有沒有念錯字。
比對時要自己扣掉同音字（賄／匯、獻／現），whisper 分不出來。
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio')
    ap.add_argument('--model', required=True, help='whisper.cpp ggml 模型路徑')
    ap.add_argument('--language', default='zh')
    ap.add_argument('--min-seg', type=float, default=6.0, help='至少隔幾秒才在停頓處切')
    ap.add_argument('--json', help='另外輸出每段的起訖與文字')
    a = ap.parse_args()
    if not Path(a.model).exists():
        sys.exit(f'找不到模型：{a.model}')

    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.audio],
                               capture_output=True, text=True, check=True).stdout)
    err = subprocess.run(['ffmpeg', '-i', a.audio, '-af', 'silencedetect=noise=-35dB:d=0.15', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    mids = [(float(s) + float(e)) / 2 for s, e in zip(re.findall(r'silence_start: ([\d.]+)', err), re.findall(r'silence_end: ([\d.]+)', err))]
    cuts, last = [0.0], 0.0
    for m in mids:
        if m - last > a.min_seg:
            cuts.append(m)
            last = m
    cuts.append(dur)
    segs = []
    with tempfile.TemporaryDirectory() as td:
        for i, (s, e) in enumerate(zip(cuts, cuts[1:])):
            p = f'{td}/{i}.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s), '-to', str(e), '-i', a.audio, '-ar', '16000', '-ac', '1', p], check=True)
            subprocess.run(['whisper-cli', '-m', a.model, '-l', a.language, '-nt', '-np', '-otxt', '-of', f'{td}/{i}', p],
                           capture_output=True, check=True)
            text = Path(f'{td}/{i}.txt').read_text(encoding='utf-8').strip()
            segs.append({'start': round(s, 2), 'end': round(e, 2), 'text': text})
            print(text)
    if a.json:
        Path(a.json).write_text(json.dumps({'segments': segs}, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
