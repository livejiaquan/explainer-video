#!/usr/bin/env python3
"""從一批參考逐字稿算出「講話用語」的基準帶（voice_check.py 用）。

用法：
  python3 voice_baseline.py distill/ --out ../assets/distill/voice-baseline.json [--markers markers.json]

distill/ 是 transcribe_batch.py 的輸出（讀 txt/*.txt）。逐字稿若是簡體，會用 macOS 內建的 ICU（swift）轉成繁體
再計數；沒有 swift 時原樣計數並警告（簡體稿對繁體詞表會漏算）。

每個標記算「每萬字次數」（中文字＋英文詞），輸出每部的值、中位數、最小與最大，當成「真人講者的用量範圍」。
標記表預設在 ../assets/distill/voice-markers.json：分兩類，
  voice  ：參考講者常用、我們的稿子常常缺的說法（我們、嗎、呢、比如、所謂……）
  tic    ：我們的稿子常用、參考講者幾乎不用的說法（可是、件事、那一層、代價……）
"""
import argparse, glob, json, os, re, shutil, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MARKERS = os.path.join(HERE, '..', 'assets', 'distill', 'voice-markers.json')
S2T_SWIFT = '''import Foundation
let d = FileHandle.standardInput.readDataToEndOfFile()
let s = NSMutableString(string: String(data: d, encoding: .utf8) ?? "")
CFStringTransform(s, nil, "Simplified-Traditional" as CFString, false)
print(s)'''


def s2t(text):
    if not shutil.which('swift'):
        print('警告：找不到 swift，無法簡轉繁，簡體逐字稿會漏算', file=sys.stderr)
        return text
    tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.s2t.swift')
    with open(tmp, 'w') as f:
        f.write(S2T_SWIFT)
    try:
        return subprocess.run(['swift', tmp], input=text.encode(), capture_output=True, timeout=600).stdout.decode()
    finally:
        os.remove(tmp)


def units(t):
    return len(re.findall(r'[一-鿿]', t)) + len(re.findall(r'[A-Za-z0-9]+', t))


def rates(text, markers):
    u = units(text) or 1
    return {name: round(len(re.findall(rx, text)) / u * 10000, 2) for name, rx in markers.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('distill')
    ap.add_argument('--out', required=True)
    ap.add_argument('--markers', default=DEFAULT_MARKERS)
    ap.add_argument('--no-convert', action='store_true', help='逐字稿已是繁體時跳過轉換')
    ap.add_argument('--exclude', default='', help='不算的代號，逗號分隔（例如操作示範、純業配片）')
    args = ap.parse_args()
    markers = json.load(open(args.markers, encoding='utf-8'))
    allm = {**markers['voice'], **markers['tic']}
    skip = {x.strip() for x in args.exclude.split(',') if x.strip()}
    files = [f for f in sorted(glob.glob(os.path.join(args.distill, 'txt', '*.txt'))) if os.path.basename(f)[:-4] not in skip]
    if not files:
        sys.exit('找不到 txt/*.txt')
    texts = [re.sub(r'\[\d+:\d+\]\s*', '', open(f, encoding='utf-8').read()) for f in files]
    if not args.no_convert:
        joined = s2t('\n@@@@\n'.join(texts))
        texts = joined.split('\n@@@@\n')
        if len(texts) != len(files):
            sys.exit('轉換後段數不符，請檢查')
    per = {os.path.basename(f)[:-4]: rates(t, allm) for f, t in zip(files, texts)}
    band = {}
    for name in allm:
        vals = sorted(per[k][name] for k in per)
        band[name] = {'median': round(statistics.median(vals), 2), 'min': vals[0], 'max': vals[-1],
                      'p25': round(vals[len(vals) // 4], 2), 'p75': round(vals[(3 * len(vals)) // 4], 2),
                      'kind': 'voice' if name in markers['voice'] else 'tic'}
    out = {'source': os.path.abspath(args.distill), 'docs': len(files), 'excluded': sorted(skip), 'units': sum(units(t) for t in texts),
           'markers': allm, 'band': band, 'per_doc': per}
    json.dump(out, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(files)} 部、{out["units"]} 字 → {args.out}')
    print(f'{"標記":16s} {"中位":>6s} {"最小":>6s} {"最大":>6s}')
    for name, b in band.items():
        print(f'{name:16s} {b["median"]:6.1f} {b["min"]:6.1f} {b["max"]:6.1f}')


if __name__ == '__main__':
    main()
