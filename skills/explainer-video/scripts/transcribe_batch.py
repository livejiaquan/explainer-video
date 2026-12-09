#!/usr/bin/env python3
"""批次把一個資料夾的影片轉成帶時間的逐字稿（蒸餾入口 C 的第一步）。

用法：
  python3 transcribe_batch.py /path/to/videos --model ggml-large-v3-turbo.bin --out distill/

輸出（都在 --out 底下）：
  index.json            代號 → 原始檔案
  tx/<代號>.json         whisper-cli -ojf 原始輸出（含每段時間）
  txt/<代號>.txt         一段一行：[mm:ss] 文字（給人和 Claude 讀）

代號依檔名排序取 v01、v02……，對照表在 index.json。
whisper 會有同音錯字，結構分析通常不受影響；要引用原句時以影片為準。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

VIDEO_EXT = ('.mp4', '.mov', '.mkv', '.webm', '.m4v')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--model', required=True, help='whisper.cpp ggml 模型路徑')
    ap.add_argument('--out', required=True)
    ap.add_argument('--language', default='zh')
    ap.add_argument('--prompt', default='以下是一段普通话的技术科普视频。', help='給 whisper 的提示，幫助標點與專有名詞')
    ap.add_argument('--threads', type=int, default=8)
    args = ap.parse_args()

    if not shutil.which('whisper-cli'):
        sys.exit('找不到 whisper-cli（brew install whisper-cpp）')
    if not os.path.exists(args.model):
        sys.exit(f'找不到模型：{args.model}')
    files = sorted(f for f in os.listdir(args.folder) if f.lower().endswith(VIDEO_EXT))
    if not files:
        sys.exit('資料夾裡沒有影片')
    os.makedirs(os.path.join(args.out, 'tx'), exist_ok=True)
    os.makedirs(os.path.join(args.out, 'txt'), exist_ok=True)

    index = {}
    for n, f in enumerate(files, 1):
        key = f'v{n:02d}'
        index[key] = os.path.abspath(os.path.join(args.folder, f))
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, 'a.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', index[key], '-vn', '-ar', '16000', '-ac', '1', wav], check=True)
            prefix = os.path.join(args.out, 'tx', key)
            subprocess.run(['whisper-cli', '-m', args.model, '-f', wav, '-l', args.language, '-t', str(args.threads),
                            '--prompt', args.prompt, '-ojf', '-of', prefix],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segs = json.load(open(prefix + '.json'))['transcription']
        lines = []
        for s in segs:
            ms = s['offsets']['from']
            lines.append(f'[{ms // 60000:02d}:{ms % 60000 // 1000:02d}] {s["text"].strip()}')
        with open(os.path.join(args.out, 'txt', key + '.txt'), 'w') as fh:
            fh.write('\n'.join(lines) + '\n')
        print(f'{key}  {f}  {len(segs)} 段', flush=True)

    with open(os.path.join(args.out, 'index.json'), 'w') as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)
    print(f'{len(files)} 部 → {args.out}')


if __name__ == '__main__':
    main()
