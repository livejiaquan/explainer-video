#!/usr/bin/env python3
"""檢查「一句一變化」：在每個 beat 觸發後擷取一張圖，排成聯絡表，並自動標出可疑的拍。

用法（先把影片渲染出來，草稿可用 --scale=0.5 加速）：
  npx remotion render src/index.ts Main out/draft.mp4 --scale=0.5
  python3 beat_stills.py out/draft.mp4 timeline.json --out qa/beats.jpg

timeline.json 由 align_beats.py --json 產生。
每張圖取在 trigger + offset 幀（預設 +12，讓進場動畫跑完）；有 cue 的拍會在 cue + offset 多取一張。
和上一拍比較畫面差異（排除字幕列與頂部進度條）：
  < 0.15%  標「沒變」：這句旁白畫面沒動，確認是不是故意的
  > 25%    標「大變」：除非是清場（cut），否則一拍可能塞了太多東西
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit('需要 numpy 與 Pillow：pip install numpy pillow')


def grab(video, frame, fps, out):
    t = frame / fps
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.4f}', '-i', video, '-frames:v', '1',
                    '-vf', 'scale=640:-2', out], check=True)
    return Image.open(out).convert('RGB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video')
    ap.add_argument('timeline')
    ap.add_argument('--out', required=True)
    ap.add_argument('--offset', type=int, default=12)
    ap.add_argument('--cols', type=int, default=4)
    args = ap.parse_args()

    tl = json.load(open(args.timeline))
    fps = tl['fps']
    tiles, flags = [], []
    prev = None
    # 每拍取一張；有 cue 的拍再依序多取幾張（標成 b05.cross），一起比較差異
    shots = []
    for b in tl['beats']:
        f = min(b['trigger'] + args.offset, b['end'] - 1) if b['end'] > b['trigger'] else b['trigger']
        shots.append((b['id'], max(f, 0), b))
        for name, cf in sorted((b.get('cues') or {}).items(), key=lambda kv: kv[1]):
            g = min(cf + args.offset, b['end'] - 1) if b['end'] > cf else cf
            shots.append((f'{b["id"]}.{name}', max(g, 0), dict(b, text=f'{b["text"]}（cue {name}）', cut=False)))
    with tempfile.TemporaryDirectory() as tmp:
        for sid, f, b in shots:
            im = grab(args.video, f, fps, os.path.join(tmp, f'{sid}.png'))
            arr = np.asarray(im.convert('L'), dtype=np.int16)
            h = arr.shape[0]
            body = arr[int(h * 0.04):int(h * 0.84)]
            note = ''
            if prev is not None:
                ratio = float((np.abs(body - prev) > 20).mean())
                if ratio < 0.0015:
                    note = '沒變'
                elif ratio > 0.25 and not b.get('cut'):
                    note = '大變'
                if note:
                    flags.append((sid, note, b['text'], round(ratio * 100, 2)))
            prev = body
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, im.width, 22], fill='white')
            tag = {'沒變': 'SAME', '大變': 'BIG'}.get(note, '')  # 預設字型沒有中文字
            d.text((4, 5), f'{sid} f{f}  {tag}', fill='red' if note else 'black')
            tiles.append(im)

    w, h = tiles[0].size
    rows = (len(tiles) + args.cols - 1) // args.cols
    sheet = Image.new('RGB', (args.cols * w, rows * h), 'white')
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % args.cols) * w, (i // args.cols) * h))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    sheet.save(args.out, quality=88)
    print(f'{len(tiles)} 拍 → {args.out}')
    for bid, note, text, pct in flags:
        print(f'  {bid} {note}（差異 {pct}%）：{text}')
    if not flags:
        print('  沒有可疑的拍')


if __name__ == '__main__':
    main()
