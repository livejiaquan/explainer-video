#!/usr/bin/env python3
"""兩支影片並排比較：輸出左右並排影片，並分段計算 SSIM（1.0 = 完全一樣）。

用法：
  python3 compare_video.py reference.mp4 remake.mp4 --out compare/ [--ranges 0-138,139-333,334-634]

兩支影片要先對齊到同一個起點與幀率。沒給 --ranges 時平均切成 4 段。
輸出：compare/side-by-side.mp4（左參考、右重建，音軌取重建版）、compare/ssim.json，
以及每段最差那一幀的並排圖 compare/worst_<段>.png。
"""
import argparse
import json
import os
import re
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('reference')
    ap.add_argument('remake')
    ap.add_argument('--out', required=True)
    ap.add_argument('--ranges', help='以逗號分隔的幀範圍，例如 0-138,139-333')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    log = os.path.join(args.out, 'ssim.log')

    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.reference, '-i', args.remake, '-lavfi',
                    '[0:v]scale=1920:1080,setpts=PTS-STARTPTS[a];[1:v]scale=1920:1080,setpts=PTS-STARTPTS[b];'
                    f'[a][b]ssim=stats_file={log}', '-f', 'null', '-'], check=True)
    vals = [float(re.search(r'All:([0-9.]+)', l).group(1)) for l in open(log)]
    if not vals:
        sys.exit('沒有算出 SSIM，檢查兩支影片是否可讀')

    if args.ranges:
        ranges = [tuple(int(x) for x in r.split('-')) for r in args.ranges.split(',')]
    else:
        n = len(vals)
        ranges = [(i * n // 4, (i + 1) * n // 4 - 1) for i in range(4)]

    report = {'frames': len(vals), 'mean': round(sum(vals) / len(vals), 4), 'ranges': []}
    for a, b in ranges:
        seg = vals[a:b + 1]
        if not seg:
            continue
        worst = a + seg.index(min(seg))
        report['ranges'].append({'range': [a, b], 'mean': round(sum(seg) / len(seg), 4),
                                 'min': round(min(seg), 4), 'worst_frame': worst})
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.reference, '-i', args.remake, '-filter_complex',
                        f'[0:v]select=eq(n\\,{worst}),scale=960:540[a];[1:v]select=eq(n\\,{worst}),scale=960:540[b];[a][b]hstack',
                        '-frames:v', '1', os.path.join(args.out, f'worst_{a}-{b}.png')], check=True)

    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.reference, '-i', args.remake, '-filter_complex',
                    '[0:v]scale=960:540,setpts=PTS-STARTPTS[a];[1:v]scale=960:540,setpts=PTS-STARTPTS[b];[a][b]hstack[v]',
                    '-map', '[v]', '-map', '1:a?', '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac',
                    os.path.join(args.out, 'side-by-side.mp4')], check=True)
    with open(os.path.join(args.out, 'ssim.json'), 'w') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f'整體 SSIM {report["mean"]}（{report["frames"]} 幀）')
    for r in report['ranges']:
        print(f'  幀 {r["range"][0]}–{r["range"][1]}：平均 {r["mean"]}，最低 {r["min"]}（第 {r["worst_frame"]} 幀）')


if __name__ == '__main__':
    main()
