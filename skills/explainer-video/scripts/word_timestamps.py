#!/usr/bin/env python3
"""用 whisper.cpp（whisper-cli）取得逐字時間戳，轉成通用的 words.json。

用法：
  python3 word_timestamps.py narration.wav --model ggml-large-v3-turbo.bin --out words.json
  python3 word_timestamps.py --from-whisper-json existing.json --out words.json   # 只轉格式

輸出格式（align_beats.py 吃這個）：
  {"source": "...", "words": [{"text": "那麼", "start": 0.12, "end": 0.48}, ...]}

模型：whisper.cpp 的 ggml 模型（例如 ggml-large-v3-turbo.bin、ggml-medium.bin）。
中文建議用 medium 以上。沒有模型時先問使用者要不要下載。
也可以用其他工具產生同格式的 words.json（例如 TTS 引擎自帶的字詞邊界）。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile


def to_words(whisper_json):
    words = []
    for seg in whisper_json.get('transcription', []):
        for tok in seg.get('tokens', []):
            text = tok.get('text', '')
            if not text.strip() or text.strip().startswith('[_') or text.strip().startswith('<|'):
                continue
            off = tok.get('offsets', {})
            if 'from' not in off:
                continue
            words.append({'text': text.strip(), 'start': off['from'] / 1000, 'end': off['to'] / 1000})
    # whisper 的 token 可能把一個中文字切成多個位元組片段，合併無法顯示的碎片
    merged = []
    for w in words:
        if merged and ('�' in w['text'] or '�' in merged[-1]['text']):
            merged[-1]['text'] = (merged[-1]['text'] + w['text']).replace('�', '')
            merged[-1]['end'] = w['end']
        else:
            merged.append(dict(w))
    return [w for w in merged if w['text']]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', nargs='?')
    ap.add_argument('--model', help='whisper.cpp ggml 模型路徑')
    ap.add_argument('--language', default='zh')
    ap.add_argument('--from-whisper-json', help='已有的 whisper-cli -ojf 輸出，直接轉格式')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    if args.from_whisper_json:
        data = json.load(open(args.from_whisper_json))
        source = args.from_whisper_json
    else:
        if not args.audio or not args.model:
            sys.exit('需要音檔與 --model；或改用 --from-whisper-json')
        if not shutil.which('whisper-cli'):
            sys.exit('找不到 whisper-cli（brew install whisper-cpp）')
        if not os.path.exists(args.model):
            sys.exit(f'找不到模型：{args.model}')
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, 'in.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.audio, '-ar', '16000', '-ac', '1', wav], check=True)
            prefix = os.path.join(tmp, 'out')
            subprocess.run(['whisper-cli', '-m', args.model, '-f', wav, '-l', args.language,
                            '-ojf', '-of', prefix, '-ml', '1', '-sow'], check=True,
                           stdout=subprocess.DEVNULL)
            data = json.load(open(prefix + '.json'))
        source = os.path.abspath(args.audio)

    words = to_words(data)
    if not words:
        sys.exit('沒有取到任何字詞時間，檢查模型與語言設定')
    with open(args.out, 'w') as f:
        json.dump({'source': source, 'words': words}, f, ensure_ascii=False, indent=1)
    print(f'{len(words)} 個字詞 → {args.out}')


if __name__ == '__main__':
    main()
