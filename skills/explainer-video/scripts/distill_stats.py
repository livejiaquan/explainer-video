#!/usr/bin/env python3
"""蒸餾入口 C：從一批逐字稿算出節奏與句型統計，並對常見假設做檢驗。

用法：
  python3 distill_stats.py distill/ [--patterns my_patterns.json] [--window 45]

distill/ 是 transcribe_batch.py 的輸出資料夾（需要 tx/*.json 與 index.json）。
預設句型表：assets/distill/patterns.zh.json（簡繁都有）。換創作者時複製一份，依他的口頭禪調整。

輸出 distill/stats.md（給人讀）與 distill/stats.json，內容：
  1. 每部的片長、語速（中文字＋英文詞 ÷ 片長）
  2. 句型次數表（patterns 的 counts）
  3. 假設檢驗：
     a. 定義句之前 --window 秒內有沒有問題陳述（概念是不是以「解決問題」進場）
     b. 問句標題（X 是什麼？）和同名定義句的先後
     c. 組裝揭曉、串流走一遍出現在片長的哪裡

這些是候選證據，不是結論。沒判到的要自己讀原文確認（例如問題在更早之前提出）。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PATTERNS = os.path.join(HERE, '..', 'assets', 'distill', 'patterns.zh.json')


def mmss(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def char_timeline(segs):
    """每個字一個 (字, 秒)，段內平均分配時間。"""
    out = []
    for s in segs:
        t = s['text']
        a = s['offsets']['from'] / 1000
        b = s['offsets']['to'] / 1000
        for i, ch in enumerate(t):
            out.append((ch, a + (b - a) * i / max(1, len(t))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--patterns', default=DEFAULT_PATTERNS)
    ap.add_argument('--window', type=float, default=45.0, help='定義句往前找問題陳述的秒數')
    args = ap.parse_args()

    pat = json.load(open(args.patterns))
    index_path = os.path.join(args.folder, 'index.json')
    index = json.load(open(index_path)) if os.path.exists(index_path) else {}
    txdir = os.path.join(args.folder, 'tx')
    keys = sorted(f[:-5] for f in os.listdir(txdir) if f.endswith('.json'))
    if not keys:
        sys.exit('tx/ 裡沒有 whisper JSON')

    report = {'videos': {}, 'checks': {}}
    lines = ['# 蒸餾統計', '', f'來源：{len(keys)} 部。句型表：`{os.path.basename(args.patterns)}`。', '']

    # 1. 節奏
    lines += ['## 1. 節奏', '', '| 代號 | 檔案 | 片長 | 中文字 | 英文詞 | 語速（字／秒） |', '|---|---|---|---|---|---|']
    data = {}
    rates = []
    for k in keys:
        segs = json.load(open(os.path.join(txdir, k + '.json')))['transcription']
        if not segs:
            continue
        chars = char_timeline(segs)
        text = ''.join(c for c, _ in chars)
        dur = segs[-1]['offsets']['to'] / 1000
        cjk = len(re.findall(r'[一-鿿]', text))
        en = len(re.findall(r'[A-Za-z]+', text))
        rate = (cjk + en) / dur if dur else 0
        rates.append(rate)
        data[k] = (chars, text, dur)
        name = os.path.basename(index.get(k, k))
        report['videos'][k] = {'file': name, 'duration_s': round(dur, 1), 'cjk': cjk, 'en_words': en, 'rate': round(rate, 2)}
        lines.append(f'| {k} | {name} | {mmss(dur)} | {cjk} | {en} | {rate:.2f} |')
    if rates:
        srt = sorted(rates)
        lines += ['', f'語速範圍 {srt[0]:.2f}～{srt[-1]:.2f}，中位數 {srt[len(srt) // 2]:.2f}。', '']

    # 2. 句型次數
    counts = pat.get('counts', {})
    lines += ['## 2. 句型次數', '', '| 句型 | ' + ' | '.join(data) + ' | 合計 | 出現的部數 |',
              '|' + '---|' * (len(data) + 3)]
    report['counts'] = {}
    for name, rx in counts.items():
        vals = [len(re.findall(rx, data[k][1], flags=re.M)) for k in data]
        report['counts'][name] = dict(zip(data, vals))
        lines.append(f'| {name} | ' + ' | '.join(map(str, vals)) + f' | {sum(vals)} | {sum(1 for v in vals if v)}/{len(vals)} |')
    lines.append('')

    # 3a. 定義句之前有沒有問題
    lines += ['## 3. 假設檢驗', '', f'### a. 概念是否以「解決問題」進場（定義句前 {args.window:g} 秒內有問題陳述）', '']
    tot = hit = 0
    misses = []
    for k, (chars, text, dur) in data.items():
        n = h = 0
        for m in re.finditer(pat['definition'], text):
            t = chars[m.start()][1]
            j = m.start()
            while j > 0 and chars[j - 1][1] >= t - args.window:
                j -= 1
            ok = re.search(pat['problem'], text[j:m.start()]) is not None
            n += 1
            h += ok
            if not ok:
                misses.append(f'{k} {mmss(t)} …{text[max(0, m.start() - 24):m.end() + 12]}')
        tot += n
        hit += h
        lines.append(f'- {k}：{h}/{n}')
    pct = hit / tot * 100 if tot else 0
    report['checks']['problem_before_definition'] = {'hit': hit, 'total': tot, 'misses': misses}
    lines += ['', f'合計 **{hit}/{tot}（{pct:.0f}%）**。以下沒判到，要讀原文確認是「問題在更早之前」、「延伸」還是「對照」：', '']
    lines += [f'- {x}' for x in misses] + ['']

    # 3b. 問句標題 → 定義句
    lines += ['### b. 問句標題與同名定義句的先後', '']
    pairs = []
    for k, (chars, text, dur) in data.items():
        for m in re.finditer(pat['heading'], text):
            name = m.group(1).strip(' ,，。')
            if len(name) < 2 or m.start() < 60:
                continue
            key = name[-4:]
            seg = text[m.end():m.end() + 1500]
            d = re.search(pat['definition'] + '.{0,14}' + re.escape(key), seg)
            if d:
                gap = chars[m.end() + d.start()][1] - chars[m.start()][1]
                pairs.append((k, name, mmss(chars[m.start()][1]), round(gap)))
    report['checks']['heading_then_definition'] = pairs
    lines.append(f'配對成功 {len(pairs)} 組（標題在前、定義在後），間隔：' +
                 ('、'.join(f'{k} {n}@{t} +{g}s' for k, n, t, g in pairs) if pairs else '無') + '。')
    lines += ['', '找不到「定義在前、標題在後」的反例時，代表名字先以問句出現、機制講完才定義。', '']

    # 3c. 組裝揭曉、串流走一遍的位置
    lines += ['### c. 組裝揭曉、串流走一遍的位置（佔片長 %）', '', '| 代號 | 組裝揭曉 | 串流走一遍 |', '|---|---|---|']
    pos = {}
    for k, (chars, text, dur) in data.items():
        asm = [chars[m.start()][1] / dur * 100 for m in re.finditer(pat['assembly'], text)]
        walk = [chars[m.start()][1] / dur * 100 for m in re.finditer(pat['walkthrough'], text)]
        pos[k] = {'assembly_pct': [round(x) for x in asm], 'walkthrough_pct': [round(x) for x in walk]}
        lines.append(f'| {k} | ' + ('、'.join(f'{x:.0f}%' for x in asm) or '—') + ' | ' +
                     ('、'.join(f'{x:.0f}%' for x in walk) or '—') + ' |')
    report['checks']['positions'] = pos
    lines += ['', '片頭 10% 內的命中通常是預告（「一次串起來」），不是真正的段落。', '']

    with open(os.path.join(args.folder, 'stats.md'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    with open(os.path.join(args.folder, 'stats.json'), 'w') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(os.path.join(args.folder, 'stats.md'))


if __name__ == '__main__':
    main()
