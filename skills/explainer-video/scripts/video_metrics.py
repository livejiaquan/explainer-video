#!/usr/bin/env python3
"""量一支成片的「好不好看」硬指標，和 16 支參考片（言究院、志祺七七、Johnny Harris、Vox）同一個量法。

用法：python3 video_metrics.py video.mp4 [--max 600]

畫面（每秒 2 格、縮成 160×90 灰階、只看第 8～70 列＝扣掉字幕列）：
  畫面在動：相鄰兩格平均差 > 1.2 的比例（參考：言究院 16～42%，其他頻道 81～99%；目標 ≥ 25%）
  變化/分：平均差從 ≤ 8 跳到 > 8 的次數（參考 4.2～15.6；目標 ≥ 8）
  照片畫面：畫面標準差 > 28 的比例（參考 48～100%；目標 ≥ 50%）
  硬切/分：ffmpeg scene > 0.3
聲音：最小聲（每 0.1 秒 RMS 的第 5 百分位，參考 −33～−52 dB，不要低於 −60）、停頓（< −40 dB 超過 0.15 秒）。
"""
import argparse
import re
import subprocess
import numpy as np


def frames(path, fps=2, w=160, h=90, maxs=600):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-t', str(maxs), '-i', path, '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def audio(path, maxs=600):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-t', str(maxs), '-i', path, '-map', '0:a', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    w = x[: len(x) // 1600 * 1600].reshape(-1, 1600)
    r = 20 * np.log10(np.sqrt((w ** 2).mean(1)) + 1e-9)
    err = subprocess.run(['ffmpeg', '-nostats', '-t', str(maxs), '-i', path, '-map', '0:a', '-af', 'silencedetect=noise=-40dB:d=0.15', '-f', 'null', '-'], capture_output=True, text=True).stderr
    d = [float(v) for v in re.findall(r'silence_duration: ([\d.]+)', err)]
    return np.percentile(r, 5), len(d) / (maxs / 60), (np.median(d) if d else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--max', type=float, default=600)
    a = ap.parse_args()
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout)
    m = min(a.max, dur)
    f = frames(a.video, maxs=m)
    body = f[:, 8:70, :]
    d = np.abs(np.diff(body, axis=0)).mean((1, 2))
    moving = (d > 1.2).mean()
    events = ((d[1:] > 8) & (d[:-1] <= 8)).sum() / (len(f) / 2 / 60)
    photo = (body.std((1, 2)) > 28).mean()
    cuts = len(re.findall('pts_time', subprocess.run(['ffmpeg', '-t', str(m), '-i', a.video, '-vf', "select='gt(scene,0.3)',showinfo", '-an', '-f', 'null', '-'], capture_output=True, text=True).stderr)) / (m / 60)
    fl, pm, pmed = audio(a.video, m)
    print(f'量的長度：{m / 60:.1f} 分鐘（全片 {dur / 60:.1f} 分鐘）')
    print('| 畫面在動 | 變化/分 | 照片畫面 | 硬切/分 | 最小聲(5%) | 停頓/分 | 停頓中位 |')
    print('|---|---|---|---|---|---|---|')
    print(f'| {moving * 100:.0f}% | {events:.1f} | {photo * 100:.0f}% | {cuts:.1f} | {fl:.0f} dB | {pm:.0f} | {pmed:.2f}s |')


if __name__ == '__main__':
    main()
