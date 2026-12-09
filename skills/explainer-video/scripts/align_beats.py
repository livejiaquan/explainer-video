#!/usr/bin/env python3
"""把分鏡（beats.json）對齊到配音的逐字時間（words.json），產生 Remotion 用的時間軸。

用法：
  python3 align_beats.py beats.json words.json --out src/timeline.ts [--json timeline.json]

每個 beat 會得到：
  start   這句開始念的幀（字幕從這裡開始）
  trigger 主要變化的幀。預設 = 句首（實測參考影片 17 拍有 15 拍在句首變化）；
          beats.json 有填 trigger 詞時，改成該詞開始念的幀
  cues    beats.json 的 cues（[{"name": "cross", "word": "前提下"}]）各自對到的幀，
          用在同一句裡的第二個變化
  end     下一句開始的幀
  cut     beat 的 move 含 M11 時為 true（清場，字幕框從中間展開）

對齊方式：把逐字時間攤成「每個字一個時間點」，依序在裡面找每句旁白。
簡繁、標點、空白、英文大小寫都會先正規化；找不到完全相同的字串時用模糊比對，並印出警告。
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys

PUNCT = re.compile(r'[\s\{\}\[\]【】《》〈〉，。、！？!?,.:;：；「」『』“”"\'（）()…—\-~～·]')


def make_s2tw():
    if not shutil.which('opencc'):
        return lambda s: s
    cache = {}

    def conv(s):
        if s not in cache:
            r = subprocess.run(['opencc', '-c', 's2tw'], input=s, capture_output=True, text=True)
            cache[s] = r.stdout.rstrip('\n') if r.returncode == 0 else s
        return cache[s]
    return conv


def norm(s, s2tw):
    return PUNCT.sub('', s2tw(s)).lower()


def char_stream(words, s2tw):
    """每個字一個 (字, 開始秒, 結束秒)。一個 token 有多個字時平均分配時間。"""
    out = []
    for w in words:
        t = norm(w['text'], s2tw)
        if not t:
            continue
        span = (w['end'] - w['start']) / len(t)
        for i, ch in enumerate(t):
            out.append((ch, w['start'] + i * span, w['start'] + (i + 1) * span))
    return out


def locate(needle, hay, cursor, window_factor=3):
    """在 hay[cursor:] 找 needle，回傳 (起點, 終點, 是否完全吻合)。"""
    span = max(len(needle) * window_factor, 20)
    # 只在游標附近找：同一句話在後面再出現（「聲音」「它」這種常見字串）不能讓游標跳過去
    idx = hay.find(needle, cursor, cursor + span + len(needle))
    if idx >= 0:
        return idx, idx + len(needle), True
    window = hay[cursor:cursor + span]
    sm = difflib.SequenceMatcher(None, window, needle, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size > 0]
    if not blocks:
        return None
    s = blocks[0].a - blocks[0].b
    e = blocks[-1].a + blocks[-1].size + (len(needle) - blocks[-1].b - blocks[-1].size)
    s = max(0, s)
    # 句尾的字聽錯時（聲音→聲韻），最後一個吻合塊可能落在後面別句的同一個字上，終點會一路往後跳；
    # 配音和原稿長度差不多，終點不超過原句長度的 1.25 倍
    e = min(len(window), max(e, s + 1), s + int(len(needle) * 1.25) + 2)
    return cursor + s, cursor + e, False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('beats')
    ap.add_argument('words')
    ap.add_argument('--out', required=True, help='輸出的 timeline.ts')
    ap.add_argument('--json', help='另存一份 timeline.json（beat_stills.py 用）')
    ap.add_argument('--fps', type=int, help='預設用 beats.json 的 fps，沒有就 30')
    ap.add_argument('--trigger-offset', type=int, default=-1, help='畫面變化相對觸發詞發音的幀偏移（預設提早 1 幀）')
    ap.add_argument('--tail', type=float, default=1.0, help='最後一句念完後保留的秒數')
    ap.add_argument('--import-path', default='./stage', help='timeline.ts 裡 Timeline 型別的匯入路徑')
    args = ap.parse_args()

    spec = json.load(open(args.beats))
    fps = args.fps or spec.get('fps', 30)
    words = json.load(open(args.words))['words']
    s2tw = make_s2tw()
    stream = char_stream(words, s2tw)
    hay = ''.join(c for c, _, _ in stream)
    if not hay:
        sys.exit('words.json 沒有內容')

    # 整份稿子一次對整段配音做全域比對，再把每句的頭尾換算到配音位置。
    # 逐句往前找的舊做法遇到一句對錯位置，後面全部跟著漂走（柯文哲案那支片 193 句有 78 句找不到）。
    texts = [norm(b['text'], s2tw) for b in spec['beats']]
    script, offs = '', []
    for t in texts:
        offs.append(len(script))
        script += t
    offs.append(len(script))
    blocks = [m for m in difflib.SequenceMatcher(None, script, hay, autojunk=False).get_matching_blocks() if m.size]

    def to_hay(i):
        prev = None
        for m in blocks:
            if m.a <= i < m.a + m.size:
                return m.b + (i - m.a)
            if m.a > i:
                if prev is None:
                    return max(0, m.b - (m.a - i))
                pa, pb = prev.a + prev.size, prev.b + prev.size
                k = (i - pa) / max(1, m.a - pa)
                return int(pb + k * (m.b - pb))
            prev = m
        if prev is None:
            return 0
        return min(len(hay) - 1, prev.b + prev.size + (i - prev.a - prev.size))

    beats, warnings = [], []
    for bi, b in enumerate(spec['beats']):
        text_n = texts[bi]
        if text_n:
            s0, e0 = to_hay(offs[bi]), to_hay(offs[bi + 1] - 1) + 1
            s0 = min(max(0, s0), len(hay) - 1)
            e0 = min(max(s0 + 1, e0), len(hay))
            exact = hay[s0:e0] == text_n
            if not exact and difflib.SequenceMatcher(None, hay[s0:e0], text_n, autojunk=False).ratio() < 0.5:
                warnings.append(f'{b["id"]}：「{b["text"]}」與配音「{hay[s0:e0]}」差很多，請人工確認這句的時間')
            hit = (s0, e0, True)
        else:
            hit = None
        if not hit:
            warnings.append(f'{b["id"]}：在配音裡找不到「{b["text"]}」，改用前一句結尾估計')
            t0 = beats[-1]['t_start'] if beats else 0.0
            beats.append({'id': b['id'], 'text': b['text'], 't_start': t0, 't_trigger': t0, 't_cues': {},
                          'move': b.get('move', '')})
            continue
        s, e, exact = hit
        if not exact:
            warnings.append(f'{b["id"]}：「{b["text"]}」與配音「{hay[s:e]}」不完全相同（模糊比對）')
        def find_word(word, label):
            w = norm(word or '', s2tw)
            if not w:
                return s
            i = hay.find(w, s, e + 2)
            if i < 0:
                warnings.append(f'{b["id"]}：{label}「{word}」不在這句配音裡，改用句首')
                return s
            return i
        ti = find_word(b.get('trigger'), '觸發詞')
        cues = {c['name']: stream[find_word(c['word'], f'cue {c["name"]}')][1] for c in b.get('cues', [])}
        beats.append({'id': b['id'], 'text': b['text'], 't_start': stream[s][1], 't_trigger': stream[ti][1],
                      't_cues': cues, 'move': b.get('move', ''), 'section': b.get('section', '')})

    last_end = stream[-1][2]
    out = []
    for i, b in enumerate(beats):
        start = round(b['t_start'] * fps)
        trigger = max(0, round(b['t_trigger'] * fps) + args.trigger_offset)
        nxt = round(beats[i + 1]['t_start'] * fps) if i + 1 < len(beats) else round(last_end * fps)
        item = {'id': b['id'], 'text': b['text'], 'start': start, 'trigger': trigger, 'end': max(nxt, start + 1)}
        if b.get('section'):
            item['section'] = b['section']
        if b['t_cues']:
            item['cues'] = {k: max(0, round(v * fps) + args.trigger_offset) for k, v in b['t_cues'].items()}
        if 'M11' in (b['move'] or ''):
            item['cut'] = True
        out.append(item)
    duration = round((last_end + args.tail) * fps)
    tl = {'fps': fps, 'durationInFrames': duration, 'beats': out}

    ts = ["import type {Timeline} from '%s';" % args.import_path, '',
          '// 由 align_beats.py 產生，不要手改；改分鏡或配音後重新產生', 'export const TIMELINE: Timeline = ' +
          json.dumps(tl, ensure_ascii=False, indent=2) + ';', '']
    with open(args.out, 'w') as f:
        f.write('\n'.join(ts))
    if args.json:
        with open(args.json, 'w') as f:
            json.dump(tl, f, ensure_ascii=False, indent=2)

    for w in warnings:
        print('警告：' + w, file=sys.stderr)
    print(f'{len(out)} 拍，總長 {duration} 幀（{duration / fps:.1f} 秒）→ {args.out}')
    for b in out:
        cues = '  ' + ' '.join(f'{k}@{v}' for k, v in b.get('cues', {}).items()) if b.get('cues') else ''
        print(f'  {b["id"]}  start {b["start"]:>5}  trigger {b["trigger"]:>5}  {b["text"]}{cues}')


if __name__ == '__main__':
    main()
