#!/usr/bin/env python3
"""script.md（口語段落）→ beats.json（一行字幕一拍）＋ narration.txt（給 TTS 念的全文）。

用法：
  python3 make_beats.py script.md beats.json audio/narration.txt [--keep "人名|專有名詞"] [--max-width 1500]

切法：先在句號、問號、驚嘆號處斷句；超過 --max-units 字的句子再在逗號、冒號處切；
太短的片段併回前一行；沒有標點可切又超過字幕寬度的，按寬度平均切，切點優先放在「的、了、在」後面，
而且不切開 --keep 指定的詞（人名、公司名、帶單位的數字）。

稿子格式：一章一個 `## 標題` 段落；`> ` 開頭的行、HTML 註解、`[c3]` 這種查證編號都不念、不上字幕；`⏸` 是給 TTS 的停頓記號，字幕拿掉。

beat id 是 b001 這種三位數（時事片常有一兩百拍）；程式碼裡照 beats.json 的 id 引用即可。

narration.txt 是給 TTS 的版本：百分比寫成「百分之」、大數字寫成國字（TTS 常把「121 億」念成「121」），字幕照原稿。
"""
import argparse
import json
import pathlib
import re
import sys

DIGITS = '零一二三四五六七八九'
PARTICLES = set('的了在是把從和與到就也都還被給讓')


def width(s, cjk_px, latin_px):
    return sum(cjk_px if ord(ch) > 0x2E80 else latin_px for ch in s)


def units(s):
    return len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[A-Za-z0-9.%]+', s))


def int_to_zh(n):
    """0～9999 兆以內的整數轉國字（一千七百一十萬、一百二十一億）。"""
    if n == 0:
        return '零'
    units4 = ['', '萬', '億', '兆']
    small = ['', '十', '百', '千']
    out, idx = [], 0
    while n > 0 and idx < len(units4):
        part = n % 10000
        if part:
            s, zero = '', False
            for i, d in enumerate(reversed(str(part))):
                d = int(d)
                if d == 0:
                    zero = bool(s)
                    continue
                s = DIGITS[d] + small[i] + ('零' if zero else '') + s
                zero = False
            if s.startswith('一十'):
                s = s[1:]
            out.insert(0, s + units4[idx])
        n //= 10000
        idx += 1
    return ''.join(out)


def num_to_zh(text):
    m = re.fullmatch(r'(\d+)(?:\.(\d+))?', text.replace(',', ''))
    if not m:
        return text
    whole = int_to_zh(int(m.group(1)))
    if m.group(2):
        return whole + '點' + ''.join(DIGITS[int(d)] for d in m.group(2))
    return whole


def spoken(text):
    """只給 TTS 的念法。"""
    t = re.sub(r'(\d{4})[./-](\d{1,2})[./-](\d{1,2})', r'\1 年 \2 月 \3 號', text)
    t = re.sub(r'(\d[\d,]*(?:\.\d+)?)\s*%', lambda m: '百分之' + num_to_zh(m.group(1)), t)
    # 帶單位的數字一律國字；沒帶單位但 ≥ 1000 的也轉（年份除外）
    t = re.sub(r'(\d[\d,]*(?:\.\d+)?)\s*(萬|億|兆)\s*(元|美元|台幣|日圓|歐元|人)?',
               lambda m: num_to_zh(m.group(1)) + m.group(2) + (m.group(3) or ''), t)
    t = re.sub(r'(?<![\d.])(\d{1,3}(?:,\d{3})+|\d{4,})(?!\s*年)(?![\d.])',
               lambda m: num_to_zh(m.group(1)), t)
    t = re.sub(r'(?<=[一-鿿，。、！？：；])\s+(?=[一-鿿])', '', t)  # 轉完國字後殘留的空格
    return t


def hard_split(part, keep, cjk_px, latin_px, maxw):
    toks = re.findall(r'《?[A-Za-z0-9.%\-]+(?: [A-Za-z0-9.%\-]+)*》?|\s+|.', part)
    n = -(-width(part, cjk_px, latin_px) // maxw)
    target = width(part, cjk_px, latin_px) / n
    cum, acc, ends, pos = [], 0, [], 0
    for t in toks:
        acc += width(t, cjk_px, latin_px)
        cum.append(acc)
        pos += len(t)
        ends.append(pos)
    protected = [(m.start(), m.end()) for m in re.finditer(keep, part)] if keep else []
    cuts, last = [], 0
    for k in range(1, n):
        best = None
        for i in range(len(toks) - 1):
            if cum[i] <= last or re.match(r'[，。？！、：；」》）\s]', toks[i + 1]) or any(a < ends[i] < b for a, b in protected):
                continue
            score = abs(cum[i] - target * k) - (80 if toks[i] in PARTICLES else 0)
            if best is None or score < best[0]:
                best = (score, i)
        if best:
            cuts.append(best[1])
            last = cum[best[1]]
    out, prev = [], 0
    for c in cuts + [len(toks) - 1]:
        out.append(''.join(toks[prev:c + 1]).strip())
        prev = c + 1
    return [o for o in out if o]


def split_line(sent, a):
    w = lambda s: width(s, a.cjk_px, a.latin_px)  # noqa: E731
    if units(sent) <= a.max_units and w(sent) <= a.max_width:
        return [sent]
    parts = re.findall(r'[^，：；]+[，：；]?', sent)
    out = []
    for p in parts:
        if out and w(out[-1] + p) <= a.max_width and (units(out[-1] + p) <= a.max_units or units(p) < a.min_units):
            out[-1] += p
        else:
            out.append(p)
    if len(out) > 1 and units(out[0]) < a.min_units:
        out[1] = out[0] + out[1]
        out.pop(0)
    return [q for o in out for q in (hard_split(o, a.keep, a.cjk_px, a.latin_px, a.max_width) if w(o) > a.max_width else [o])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script')
    ap.add_argument('beats_out')
    ap.add_argument('narration_out')
    ap.add_argument('--keep', default=r'\d[\d,.]*\s*(?:萬|億|兆|年|%)?', help='不能被切開的詞（正規表示式），例如人名、公司名；預設只保護帶單位的數字')
    ap.add_argument('--max-units', type=int, default=20, help='一行字幕最多幾個字（中文一字、英數一詞算一個）')
    ap.add_argument('--min-units', type=int, default=6, help='短於這個的片段併回前一行')
    ap.add_argument('--max-width', type=int, default=1500, help='字幕框實際寬度（像素）')
    ap.add_argument('--cjk-px', type=int, default=48, help='一個中文字的寬度（像素），依字幕元件的字級')
    ap.add_argument('--latin-px', type=int, default=27, help='一個英數字元的寬度（像素）')
    ap.add_argument('--no-spoken-numbers', action='store_true', help='narration.txt 不把數字轉國字')
    a = ap.parse_args()
    if a.keep:
        a.keep = re.compile(a.keep)

    text = open(a.script, encoding='utf-8').read()
    blocks = re.split(r'(?m)^## ', text)
    if len(blocks) < 2:
        sys.exit('稿子要用 `## 標題` 分章，至少一章')
    beats, paras = [], []
    for block in blocks[1:]:
        head, _, body = block.partition('\n')
        section = re.sub(r'\s*\[\S+?\]\s*$', '', head.strip())
        body = '\n'.join(l for l in body.splitlines() if l.strip() and not l.lstrip().startswith('>'))
        body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
        body = re.sub(r'\s*\[c[\d, c]*\]', '', body)
        body = re.sub(r'\s*\n\s*', '', body).strip()
        if not body:
            continue
        paras.append(body)
        for sent in re.findall(r'[^。？！]+[。？！]?」?', body.replace('⏸', '')):
            for line in split_line(sent, a):
                line = line.strip()
                if line:
                    beats.append({'id': f'b{len(beats) + 1:03d}', 'section': section, 'text': line})
    for outp in (a.beats_out, a.narration_out):
        pathlib.Path(outp).parent.mkdir(parents=True, exist_ok=True)
    json.dump({'beats': beats}, open(a.beats_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    narration = '\n\n'.join(paras)
    if not a.no_spoken_numbers:
        narration = spoken(narration)
    open(a.narration_out, 'w', encoding='utf-8').write(narration + '\n')
    wide = [b['text'] for b in beats if width(b['text'], a.cjk_px, a.latin_px) > a.max_width]
    print(f'{len(beats)} 拍，{len(paras)} 章；超過字幕寬度的行：{wide or "無"}')


if __name__ == '__main__':
    main()
