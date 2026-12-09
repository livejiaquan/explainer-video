#!/usr/bin/env python3
"""用語檢查：這份稿子講話的方式，和參考講者比起來像不像人。

用法：
  python3 voice_check.py script.md [--baseline ../assets/distill/voice-baseline.json]

只看口語段落（遇到含「第二部分」「字幕行」「自我檢查」「長度估算」「格式說明」的標題就停），去掉標題、引用、表格、註解與標記符號。
兩類標記（詞表在 voice-baseline.json 的 markers，由 voice_baseline.py 從參考逐字稿算出基準帶）：
  voice：參考講者常用的說法。低於參考的第一四分位（p25）→ 警告「太書面」
  tic  ：我們的稿子常見、參考講者幾乎不用的說法。高於參考 p75 的 2 倍（至少每萬字 3）且至少 3 次 → 警告「AI 腔／skill 腔」
每一條都印出命中的句子，方便回去改。
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASELINE = os.path.join(HERE, '..', 'assets', 'distill', 'voice-baseline.json')


def narration(path):
    out, seen = [], False
    for line in open(path, encoding='utf-8'):
        s = line.strip()
        if s.startswith('# '):
            if seen and re.search(r'第二部分|字幕行|自我檢查|長度估算|格式說明', s):
                break
            seen = True
        if not s or s.startswith(('#', '>', '|', '```', '<!--')):
            continue
        s = re.sub(r'<!--.*?-->', '', s)
        s = re.sub(r'\[[^\]]*\]', '', s)
        s = re.sub(r'←.*$', '', s)
        s = re.sub(r'〔[^〕]*〕', '', s)
        s = re.sub(r'^[-*]\s+', '', s)
        s = re.sub(r'[{}【】*`]', '', s)
        out.append(s)
    return '\n'.join(out)


def units(t):
    return len(re.findall(r'[一-鿿]', t)) + len(re.findall(r'[A-Za-z0-9]+', t))


def sentences(text):
    # 口語段落用句號切；字幕行格式（一行一句、少標點）用換行切
    return [s.strip() for s in re.split(r'(?<=[。？！?!])|\n', text) if s.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script')
    ap.add_argument('--baseline', default=DEFAULT_BASELINE)
    ap.add_argument('--show', type=int, default=4, help='每條最多印幾句命中的句子')
    args = ap.parse_args()
    base = json.load(open(args.baseline, encoding='utf-8'))
    text = narration(args.script)
    u = units(text) or 1
    sents = sentences(text)
    warns, rows = [], []
    for name, rx in base['markers'].items():
        b = base['band'][name]
        hits = [s for s in sents if re.search(rx, s)]
        n = sum(len(re.findall(rx, s)) for s in sents)
        r = n / u * 10000
        flag = ''
        if b['kind'] == 'voice' and r < b['p25'] and b['median'] >= 2:
            flag = '低於參考'
            warns.append((name, f'{name}：每萬字 {r:.1f} 次，參考講者 {base["docs"]} 部有四分之三在 {b["p25"]:.1f} 以上（中位 {b["median"]:.1f}，最多 {b["max"]:.1f}）。太書面，口語會多用這種說法', hits))
        elif b['kind'] == 'tic' and n >= 3 and r > max(b['p75'] * 2, 3):
            flag = '高於參考'
            warns.append((name, f'{name}：每萬字 {r:.1f} 次（{n} 次），參考講者 {base["docs"]} 部裡四分之三是 {b["p75"]:.1f} 次以下（最多 {b["max"]:.1f}）。這是我們的稿子才有的口頭禪，換成一般說法或拆掉句型', hits))
        rows.append((b['kind'], name, n, r, b['p25'], b['median'], b['max'], flag))
    print(f'# 用語檢查：{u} 字，{len(sents)} 句（基準：{base["docs"]} 部參考影片）\n')
    for kind, title in (('voice', '## 參考講者常用的說法（每萬字；低於 p25 → 太書面）'),
                        ('tic', '## 我們的稿子才有的口頭禪（每萬字；高於最大值兩倍 → AI 腔／skill 腔）')):
        print(title + '\n')
        print('| 標記 | 次數 | 每萬字 | 參考 p25 | 中位 | 最大 | |')
        print('|---|---|---|---|---|---|---|')
        for k, name, n, r, mn, md, mx, flag in rows:
            if k == kind:
                print(f'| {name} | {n} | {r:.1f} | {mn:.1f} | {md:.1f} | {mx:.1f} | {flag} |')
        print()
    print(f'## 警告（{len(warns)} 條）\n')
    if not warns:
        print('- 無')
    for name, msg, hits in warns:
        print(f'- {msg}')
        for h in hits[:args.show]:
            print(f'    - {h[:60]}')
    sys.exit(0)


if __name__ == '__main__':
    main()
