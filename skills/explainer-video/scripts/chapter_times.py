#!/usr/bin/env python3
"""從 timeline.json 算出每章開始的時間，印成 YouTube 說明欄用的章節時間。

用法：python3 chapter_times.py timeline.json [--beats beats.json]

章名來自每拍的 section 欄（make_beats.py 產出的 beats.json 有；align_beats.py 會把它帶進 timeline.json）。
timeline.json 沒有 section 時，用 --beats 指回原始的 beats.json。第一章一定印成 00:00，YouTube 才會顯示章節。
"""
import argparse
import json


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('timeline')
    ap.add_argument('--beats', help='原始 beats.json（timeline 裡沒有 section 欄時用）')
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding='utf-8'))
    fps = tl.get('fps', 30)
    sections = {}
    if a.beats:
        sections = {b['id']: b.get('section', '') for b in json.load(open(a.beats, encoding='utf-8'))['beats']}
    last = None
    for i, b in enumerate(tl['beats']):
        sec = b.get('section') or sections.get(b['id'], '')
        if sec and sec != last:
            s = 0 if last is None else int(b['start'] / fps)
            print(f'{s // 60:02d}:{s % 60:02d} {sec}')
            last = sec
    if last is None:
        raise SystemExit('沒有章節資訊：timeline.json 的拍沒有 section 欄，請用 --beats 指回 beats.json')


if __name__ == '__main__':
    main()
