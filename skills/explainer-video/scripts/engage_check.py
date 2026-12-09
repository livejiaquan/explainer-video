#!/usr/bin/env python3
"""檢查旁白稿「讓人看下去」的幾個硬指標（references/engagement.md）。
用法：python3 engage_check.py script.md [--rate 4.5]

時間用「字數 ÷ 每秒字數」估算。只是提醒，不是規則。
"""
import argparse
import re

TURN = re.compile(r'問題來了|但這裡|但要注意|要注意|反而|但其實|其實|奇怪的是|吊詭|問題(就)?在於|可是|不過|然而|反過來|你可能會想|你可能以為|你以為|明明|沒想到|但問題是')
CONVERT = re.compile(r'等於|相當於|換算|也就是|差不多|大約是|倍|每一?(個|位|人|天|月|年|秒|分鐘|小時)|平均|比.{0,6}(多|少|高|低)|將近|超過|一半|三分之|四分之|百分之')
BIG = re.compile(r'\d[\d,.]*\s*(億|兆|萬|%)|百分之\d+|\d{3,}')
DATE = re.compile(r'\d{1,2}\s*月\s*\d{1,2}\s*[日號]|\d{4}[./-]\d{1,2}[./-]\d{1,2}')


def units(s):
    return len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[A-Za-z0-9]+', s))


def clean(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    return re.sub(r'\s*\[c[\d, c\]\[]*\]|⏸', '', s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script')
    ap.add_argument('--rate', type=float, default=4.5)
    a = ap.parse_args()
    text = clean(open(a.script, encoding='utf-8').read())
    sections = []
    for block in re.split(r'^##\s+', text, flags=re.M)[1:]:
        head, _, body = block.partition('\n')
        body = ''.join(l.strip() for l in body.splitlines() if l.strip() and not l.lstrip().startswith(('>', '#')))
        sents = [s for s in re.findall(r'[^。？！?!]+[。？！?!]?」?', body) if s.strip()]
        sections.append((head.strip(), sents))
    allsents = [(h, s) for h, ss in sections for s in ss]
    t, timeline = 0.0, []
    for h, s in allsents:
        timeline.append((t, h, s))
        t += units(s) / a.rate
    total = t
    warn, ok = [], []

    first_q = next((tt for tt, _, s in timeline if re.search(r'[？?]', s)), None)
    (ok if first_q is not None and first_q <= 60 else warn).append(f'第一個問句在 {first_q:.0f} 秒' if first_q is not None else '整份稿子沒有問句')
    qs60 = sum(1 for tt, _, s in timeline if tt <= 75 and re.search(r'[？?]', s))
    (ok if qs60 >= 2 else warn).append(f'前 75 秒有 {qs60} 個問句（建議 2～3 個連發）')

    first = timeline[0][2] if timeline else ''
    vague = re.search(r'近年來|引發關注|備受關注|眾所周知|大家都知道', first)
    (warn if vague else ok).append(f'第一句：「{first[:30]}」' + ('：太空泛，改成具體的結果、數字或物件' if vague else ''))

    for i, (h, ss) in enumerate(sections[1:-1], 1):
        if ss and not re.search(r'[？?]|——|呢。|嗎。|是誰|是什麼|下一', ss[-1]):
            warn.append(f'章尾沒有橋：「{h[:14]}」最後一句「{ss[-1][:24]}」')

    flat = [s for _, s in allsents]
    nobig = []
    for i, s in enumerate(flat):
        s_nodate = re.sub(r'\d{4}\s*年|\d{1,2}\s*月\s*\d{1,2}\s*[日號]|\d{4}[./-]\d+[./-]\d+|\d+\s*(年|月|號|日|點|歲|次|席|位|人|件|條|頁)', '', s)
        if BIG.search(s_nodate) and not CONVERT.search(''.join(flat[i:i + 3])):
            nobig.append(s[:28])
    (warn if nobig else ok).append(f'大數字後兩句內沒換算：{len(nobig)} 處' + (f'，例：{"／".join(nobig[:3])}' if nobig else ''))

    turns = [tt for tt, _, s in timeline if TURN.search(s)]
    gaps = [b - a_ for a_, b in zip([0.0] + turns, turns + [total])]
    longest = max(gaps) if gaps else total
    (warn if longest > 120 else ok).append(f'翻轉／轉折 {len(turns)} 處，最長空窗 {longest:.0f} 秒（建議 ≤ 90）')

    last_h, last = sections[-1] if sections else ('', [])
    end = ''.join(last)
    dates = len(DATE.findall(end))
    (ok if dates >= 2 else warn).append(f'收尾段的日期 {dates} 個（建議 3 個有日期的觀察點）')
    (ok if re.search(r'還是.{0,20}[？?]', end) else warn).append('收尾有二選一留言題' if re.search(r'還是.{0,20}[？?]', end) else '收尾沒有二選一留言題（「A，還是 B？」比開放題好答）')

    print(f'估計長度 {total / 60:.1f} 分鐘（每秒 {a.rate} 字）\n')
    print('## 通過'); print('\n'.join(f'- {x}' for x in ok) or '- 無')
    print('\n## 提醒'); print('\n'.join(f'- {x}' for x in warn) or '- 無')


if __name__ == '__main__':
    main()
