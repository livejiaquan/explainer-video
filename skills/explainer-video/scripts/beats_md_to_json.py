#!/usr/bin/env python3
"""beats.md（表格）→ beats.json。

用法：
  python3 beats_md_to_json.py beats.md beats.json [--fps 30]

依表頭名稱找欄位（順序可以不同）：id、旁白、時間點、推導步驟、概念、招式。
段落取自表格上方最近的 `## ` 標題。

檢查：id 連號（b01 起）、時間點指定的詞在旁白裡、推導步驟是合法代號。
"""
import argparse
import json
import re
import sys

STEPS = {'鉤子', '登場', '定位', '問題', '推翻', '疑慮', '延伸', '對照', '命名', '機制', '定義',
         '組裝', '串流', '階梯', '收尾', '—', '',
         # 舊版代號，仍然接受
         '標題', '提問', '自答', '直覺', '類比', '白話', '質疑', '糾錯'}
HEADER_KEYS = [('id', ('id',)), ('text', ('旁白', '字幕')), ('when', ('時間點', '對準')), ('step', ('推導步驟', '步驟')),
               ('concept', ('概念',)), ('move', ('招式',))]


def map_header(cells):
    cols = {}
    for i, c in enumerate(cells):
        for key, names in HEADER_KEYS:
            if key not in cols and any(n in c for n in names):
                cols[key] = i
                break
    return cols


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--fps', type=int, default=30)
    args = ap.parse_args()

    beats, errors = [], []
    section, cols = '', None
    for raw in open(args.src, encoding='utf-8'):
        line = raw.rstrip('\n')
        if line.startswith('## '):
            section = line[3:].strip()
            cols = None
            continue
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if re.fullmatch(r'[-:\s|]+', line.strip().strip('|')):
            continue
        if cols is None or (cells and cells[0].lower() == 'id'):
            cols = map_header(cells)
            if 'id' not in cols or 'text' not in cols:
                cols = None
            continue
        bid = cells[cols['id']] if cols['id'] < len(cells) else ''
        if not re.fullmatch(r'b\d+', bid):
            continue

        def get(key):
            i = cols.get(key)
            return cells[i] if i is not None and i < len(cells) else ''

        b = {'id': bid, 'text': get('text'), 'section': section}
        step = get('step')
        if step not in STEPS:
            errors.append(f'{bid}：推導步驟「{step}」不是合法代號')
        if step and step != '—':
            b['step'] = step
        concept = get('concept')
        if concept and concept != '—':
            b['concept'] = concept
        move = get('move')
        if move and move != '—':
            b['move'] = move
        for part in re.split(r'[／/]', get('when')):
            part = part.strip()
            if part in ('', '句首', '—'):
                continue
            if '@' in part:
                name, word = part.split('@', 1)
                b.setdefault('cues', []).append({'name': name.strip(), 'word': word.strip()})
            else:
                b['trigger'] = part
        beats.append(b)

    if not beats:
        sys.exit('沒有讀到任何 beat；確認表頭有「id」和「旁白」欄')
    ids = [b['id'] for b in beats]
    expect = [f'b{i:02d}' for i in range(1, len(ids) + 1)]
    if ids != expect:
        bad = next(i for i, (a, e) in enumerate(zip(ids, expect)) if a != e) if any(a != e for a, e in zip(ids, expect)) else len(expect)
        errors.append(f'id 沒有從 b01 連號，第一個不對的位置在 {ids[bad] if bad < len(ids) else "結尾"}（應為 {expect[bad] if bad < len(expect) else "?"}）')
    for b in beats:
        plain = re.sub(r'[{}]', '', b['text'])
        for w in [b.get('trigger')] + [c['word'] for c in b.get('cues', [])]:
            if w and w not in plain:
                errors.append(f'{b["id"]}：指定的詞「{w}」不在旁白「{plain}」裡')
    if errors:
        print('\n'.join('錯誤：' + e for e in errors), file=sys.stderr)
        sys.exit(1)
    with open(args.dst, 'w', encoding='utf-8') as f:
        json.dump({'fps': args.fps, 'beats': beats}, f, ensure_ascii=False, indent=1)
    print(f'{len(beats)} 拍 → {args.dst}')


if __name__ == '__main__':
    main()
