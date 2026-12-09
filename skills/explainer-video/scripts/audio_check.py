#!/usr/bin/env python3
"""量旁白或成片的節奏：語速、停頓頻率、響度。

用法：
  python3 audio_check.py narration.wav [--words words.json] [--text narration.txt]

- 語速：給 --words（whisper 逐字時間，word_timestamps.py 產生）或 --text（旁白全文）才算得出來。
- 停頓：ffmpeg silencedetect（先濾到人聲頻段，−38 dB、0.35 秒）。有全程配樂的成片會量得偏少，量旁白音檔最準。
- 響度：ffmpeg ebur128 整合響度（LUFS）與真峰值。
目標值見 references/audio-pacing.md。
"""
import argparse
import json
import re
import subprocess

# 停頓目標 2026-11-11 改：參考頻道停頓短而密（中位約 0.2 秒），超過 0.35 秒的長停頓要少；舊的「每分鐘 ≥12 次長停頓」會讓旁白聽起來卡
TARGET = {'rate': (3.8, 4.4), 'pauses_max': 6, 'lufs': (-18.0, -14.0)}


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def pauses(path):
    err = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-map', '0:a', '-af',
                          'highpass=f=200,lowpass=f=4000,silencedetect=noise=-38dB:d=0.35', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', err)]


def loudness(path):
    err = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    tail = err[err.rfind('Summary:'):]
    i = re.search(r'I:\s+(-?[\d.]+) LUFS', tail)
    p = re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)
    return (float(i.group(1)) if i else None, float(p.group(1)) if p else None)


def units(text):
    return len(re.findall(r'[一-鿿]', text)) + len(re.findall(r'[A-Za-z0-9]+', text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio')
    ap.add_argument('--words')
    ap.add_argument('--text')
    a = ap.parse_args()

    d = duration(a.audio)
    rate = None
    if a.words:
        w = json.load(open(a.words))['words']
        rate = units(''.join(x['text'] for x in w)) / d
    elif a.text:
        rate = units(re.sub(r'\[\d+:\d+\]', '', open(a.text, encoding='utf-8').read())) / d
    ps = pauses(a.audio)
    per_min = len(ps) / (d / 60)
    lufs, peak = loudness(a.audio)

    def judge(ok):
        return '✓' if ok else '✗'

    print(f'長度 {d / 60:.1f} 分鐘')
    if rate is not None:
        lo, hi = TARGET['rate']
        print(f'語速 {rate:.2f} 字／秒  {judge(lo <= rate <= hi)}（目標 {lo}～{hi}）')
    print(f'停頓 >0.35 秒 {len(ps)} 次，每分鐘 {per_min:.1f}  {judge(per_min <= TARGET["pauses_max"] and not any(p > 0.7 for p in ps))}（目標每分鐘 ≤{TARGET["pauses_max"]}、沒有 >0.7 秒的）；>0.7 秒 {sum(p > 0.7 for p in ps)} 次')
    if lufs is not None:
        lo, hi = TARGET['lufs']
        print(f'響度 {lufs:.1f} LUFS  {judge(lo <= lufs <= hi)}（目標 {lo}～{hi}），峰值 {peak} dBFS')


if __name__ == '__main__':
    main()
