#!/usr/bin/env python3
"""拆解參考影片：產生換場點、動畫活躍區間、帶標籤的聯絡表、轉場前後連續幀、主要配色。

用法：
  python3 analyze_reference.py ref.mp4 --start 23.8 --end 45 --out analysis/

輸出（都在 --out 底下）：
  report.md          證據摘要（量測層），給人和 Claude 讀
  analysis.json      同樣資料的機器可讀版
  frames/NNNN.png    區間內每一幀（1920 寬）；幀號從 0 開始，對應 report 裡的幀號
  sheets/sheet_K.jpg 每 0.2 秒一格的聯絡表，左上角標幀號
  strips/strip_K.jpg 每個動畫活躍區間的前後連續幀
  palette.json       主要配色

腳本只負責找「候選」時間點。換場、動畫是什麼，要自己看聯絡表判斷。
長影片先分析一段代表性的區間（30 到 60 秒），不要整支跑。
"""
import argparse
import json
import os
import subprocess
import sys

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit('需要 numpy 與 Pillow：pip install numpy pillow')


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f'指令失敗：{" ".join(cmd)}\n{r.stderr[-2000:]}')
    return r


def probe(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries',
             'stream=codec_type,codec_name,width,height,r_frame_rate:format=duration',
             '-of', 'json', path])
    info = json.loads(r.stdout)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    num, den = v['r_frame_rate'].split('/')
    return {
        'width': v['width'], 'height': v['height'],
        'fps': float(num) / float(den), 'duration': float(info['format']['duration']),
        'video_codec': v['codec_name'],
        'has_audio': any(s['codec_type'] == 'audio' for s in info['streams']),
    }


def extract_frames(path, start, end, out_dir, fps):
    os.makedirs(out_dir, exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-i', path, '-t', str(end - start),
         '-vf', f'fps={fps},scale=1920:-2', '-start_number', '0', os.path.join(out_dir, '%04d.png')])
    return sorted(f for f in os.listdir(out_dir) if f.endswith('.png'))


def small_gray(p):
    return np.asarray(Image.open(p).convert('L').resize((480, 270)), dtype=np.int16)


def diffs(frame_dir, files):
    """相鄰幀差異：回傳 (變化像素數, 平均絕對差)。排除最上與最下 12% 避免字幕、進度條干擾。"""
    out = [(0, 0.0)]
    prev = small_gray(os.path.join(frame_dir, files[0]))
    for f in files[1:]:
        cur = small_gray(os.path.join(frame_dir, f))
        a, b = prev[32:238], cur[32:238]
        d = np.abs(a - b)
        out.append((int((d > 25).sum()), float(d.mean())))
        prev = cur
    return out


def find_cuts(d, mean_thresh=18.0):
    return [i for i, (_, m) in enumerate(d) if m >= mean_thresh]


def activity_windows(d, cuts, min_px=60, gap=1):
    """把有明顯變化的連續幀併成區間（換場幀除外）。"""
    wins, cur = [], None
    for i, (px, _) in enumerate(d):
        if i in cuts or px < min_px:
            continue
        if cur and i <= cur[1] + gap + 1:
            cur[1] = i
            cur[2] = max(cur[2], px)
        else:
            if cur:
                wins.append(cur)
            cur = [i, i, px]
    if cur:
        wins.append(cur)
    return [{'start': a, 'end': b, 'peak_px': p} for a, b, p in wins]


def split_idle(wins, big=600, tol=0.12, min_cluster=4, min_px=150):
    """分出閒置動畫：變化量小、而且有很多次幅度幾乎相同（例如金幣旋轉、裝飾閃爍）。
    其餘保留，包含只有 1 幀的瞬間出現（打叉、打勾這類）。
    很小的真實變化（例如換一個小符號）可能被誤判為閒置，所以聯絡表還是要自己看。"""
    idle, keep = [], []
    peaks = [w['peak_px'] for w in wins]
    for w in wins:
        p = w['peak_px']
        if p >= big:
            keep.append(w)
            continue
        similar = sum(1 for q in peaks if abs(q - p) <= p * tol)
        if similar >= min_cluster:
            idle.append(w)
        elif p >= min_px:
            keep.append(w)
    return idle, keep


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 8 * len(text) + 8, 18], fill='white')
    d.text((4, 3), text, fill='red')
    return img


def contact_sheets(frame_dir, files, fps, out_dir, step_s=0.2, cols=5, rows=5, tile_w=384):
    os.makedirs(out_dir, exist_ok=True)
    step = max(1, round(fps * step_s))
    picks = list(range(0, len(files), step))
    tile_h = tile_w * 9 // 16
    paths = []
    for k in range(0, len(picks), cols * rows):
        sheet = Image.new('RGB', (cols * tile_w, rows * tile_h), 'white')
        for j, i in enumerate(picks[k:k + cols * rows]):
            im = Image.open(os.path.join(frame_dir, files[i])).convert('RGB').resize((tile_w, tile_h))
            sheet.paste(label(im, f'f{i} {i / fps:.2f}s'), ((j % cols) * tile_w, (j // cols) * tile_h))
        p = os.path.join(out_dir, f'sheet_{k // (cols * rows) + 1}.jpg')
        sheet.save(p, quality=88)
        paths.append(p)
    return paths


def strips(frame_dir, files, fps, events, out_dir, per_strip=8, tile_w=480):
    """每個事件取 2 幀前到結束後 1 幀，最多 8 幀，排成 4 欄。"""
    os.makedirs(out_dir, exist_ok=True)
    tile_h = tile_w * 9 // 16
    paths = []
    for n, ev in enumerate(events):
        lo = max(0, ev['start'] - 2)
        hi = min(len(files) - 1, ev['end'] + 1)
        idx = list(range(lo, hi + 1))
        if len(idx) > per_strip:
            idx = [idx[round(k * (len(idx) - 1) / (per_strip - 1))] for k in range(per_strip)]
        cols = 4
        rows = (len(idx) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tile_w, rows * tile_h), 'white')
        for j, i in enumerate(idx):
            im = Image.open(os.path.join(frame_dir, files[i])).convert('RGB').resize((tile_w, tile_h))
            sheet.paste(label(im, f'f{i}'), ((j % cols) * tile_w, (j // cols) * tile_h))
        p = os.path.join(out_dir, f'strip_{n + 1:02d}_f{ev["start"]}.jpg')
        sheet.save(p, quality=88)
        paths.append(p)
    return paths


def palette(frame_dir, files, n_frames=6, colors=16):
    picks = [files[round(k * (len(files) - 1) / max(1, n_frames - 1))] for k in range(n_frames)]
    ims = [Image.open(os.path.join(frame_dir, f)).convert('RGB').resize((480, 270)) for f in picks]
    w, h = ims[0].size
    canvas = Image.new('RGB', (w, h * len(ims)))
    for i, im in enumerate(ims):
        canvas.paste(im, (0, i * h))
    q = canvas.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:colors * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    out = []
    for c, idx in counts:
        r, g, b = pal[idx * 3:idx * 3 + 3]
        out.append({'hex': f'#{r:02x}{g:02x}{b:02x}', 'share': round(c / total, 4)})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video')
    ap.add_argument('--start', type=float, default=0.0, help='起點秒數')
    ap.add_argument('--end', type=float, help='終點秒數（預設起點後 60 秒）')
    ap.add_argument('--out', required=True)
    ap.add_argument('--fps', type=float, help='抽幀率（預設用影片原始幀率）')
    ap.add_argument('--cut-thresh', type=float, default=18.0, help='平均差異超過此值視為換場')
    ap.add_argument('--reuse', action='store_true', help='frames/ 已存在時不重新抽幀')
    args = ap.parse_args()

    info = probe(args.video)
    end = args.end if args.end is not None else min(info['duration'], args.start + 60)
    fps = args.fps or info['fps']
    os.makedirs(args.out, exist_ok=True)
    frame_dir = os.path.join(args.out, 'frames')
    existing = sorted(f for f in os.listdir(frame_dir) if f.endswith('.png')) if os.path.isdir(frame_dir) else []
    if args.reuse and existing:
        files = existing
    else:
        print(f'抽幀 {args.start:.2f}s–{end:.2f}s @ {fps:g}fps …', file=sys.stderr)
        files = extract_frames(args.video, args.start, end, frame_dir, fps)
    if len(files) < 2:
        sys.exit('抽到的幀太少，檢查 --start/--end')

    d = diffs(frame_dir, files)
    cuts = find_cuts(d, args.cut_thresh)
    wins = activity_windows(d, set(cuts))
    idle, keep = split_idle(wins)
    events = [{'start': c, 'end': c, 'peak_px': d[c][0], 'kind': 'cut'} for c in cuts]
    events += [dict(w, kind='motion') for w in keep]
    events.sort(key=lambda e: e['start'])

    sheets = contact_sheets(frame_dir, files, fps, os.path.join(args.out, 'sheets'))
    strip_paths = strips(frame_dir, files, fps, events, os.path.join(args.out, 'strips'))
    pal = palette(frame_dir, files)
    with open(os.path.join(args.out, 'palette.json'), 'w') as f:
        json.dump(pal, f, ensure_ascii=False, indent=2)

    periodic = None
    if len(idle) >= 4:
        gaps = np.diff([w['start'] for w in idle])
        periodic = {'count': len(idle), 'median_gap_frames': float(np.median(gaps))}

    data = {
        'source': os.path.abspath(args.video), 'probe': info, 'range_s': [args.start, end], 'fps': fps,
        'frames': len(files), 'cuts': cuts, 'events': events, 'idle_periodic': periodic,
        'sheets': sheets, 'strips': strip_paths, 'palette': pal,
    }
    with open(os.path.join(args.out, 'analysis.json'), 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    lines = [
        f'# 參考影片分析：{os.path.basename(args.video)}', '',
        '## 量測（腳本產生，可信）', '',
        f'- 原始規格：{info["width"]}×{info["height"]}，{info["fps"]:g}fps，{info["duration"]:.2f} 秒，{info["video_codec"]}'
        + ('，有音軌' if info['has_audio'] else '，無音軌'),
        f'- 分析區間：{args.start:.2f}s–{end:.2f}s，共 {len(files)} 幀（幀號從 0 起算，原片時間 = 起點 + 幀號 / {fps:g}）',
        f'- 換場候選：{len(cuts)} 個', f'- 動畫活躍區間：{len(wins)} 個',
    ]
    if periodic:
        lines.append(f'- 週期性小變化 {periodic["count"]} 次，間隔約 {periodic["median_gap_frames"]:g} 幀（多半是閒置動畫）')
    lines += ['', '## 事件表', '', '| # | 類型 | 幀 | 秒 | 長度（幀） | 變化量 | 連續幀圖 |', '|---|---|---|---|---|---|---|']
    for n, ev in enumerate(events):
        dur = ev['end'] - ev['start'] + 1
        lines.append(f'| {n + 1} | {"換場" if ev["kind"] == "cut" else "動畫"} | {ev["start"]}–{ev["end"]} | '
                     f'{ev["start"] / fps:.2f} | {dur} | {ev["peak_px"]} | strips/{os.path.basename(strip_paths[n])} |')
    lines += ['', '## 主要配色（前 10）', '', '| 色碼 | 佔比 |', '|---|---|']
    lines += [f'| `{p["hex"]}` | {p["share"] * 100:.1f}% |' for p in pal[:10]]
    lines += ['', '## 下一步（要自己看圖）', '',
              '1. 依序看 `sheets/`，寫下每一拍畫面多了什麼（觀察層）。',
              '2. 對每個事件看 `strips/`，記錄動畫方式：掉落、浮入、彈出、展開、瞬間出現，以及幾幀完成。',
              '3. 對照字幕或語音，把事件寫回 beat sheet，標出教學招式（詮釋層）。',
              '4. 需要精確座標或色碼時，直接對 `frames/` 取樣，不要用眼睛估。']
    with open(os.path.join(args.out, 'report.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print(os.path.join(args.out, 'report.md'))


if __name__ == '__main__':
    main()
