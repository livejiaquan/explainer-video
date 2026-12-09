#!/usr/bin/env python3
"""內容檢查：分鏡有沒有照推導引擎走，以及有沒有落入兩種失敗（名詞巡禮、公式腔）。

用法：
  python3 narrative_check.py beats.json [--timeline timeline.json] [--title "X 是什麼？和 Y 是什麼關係"]
  python3 narrative_check.py script.md [--title ...]     # Phase 2：口語段落稿，還沒切字幕行時就先檢查

script.md 模式：每個 `## ` 標題是一個段落，標題開頭用骨架名稱（鉤子、主角登場、推導、組裝、串流、收尾…）；
推導段寫成 `## 推導一：概念名稱 [推翻]`，方括號是出場方式（問題／推翻／疑慮／延伸／對照／命名）。
笑點用 `<!-- 笑點：類型 -->` 標在句子後面，會列出時間點並檢查間隔；`> ` 開頭的行和 HTML 註解不算旁白。
這個模式不檢查定義句（要切成字幕行、標了 step 才知道），其他項目和 beats.json 模式相同。

需要 beats.json 每拍的 section、step、concept（beats_md_to_json.py 會帶上）。
step 只需要標關鍵的幾拍：概念的第一句（問題／推翻／疑慮／延伸／對照／命名）、機制、定義、骨架段落。
有 timeline.json（align_beats.py --json）時用真實時間；沒有就用每秒 5.4 字估算。

輸出：
  骨架：各段落佔比、組裝揭曉的位置
  概念表：出場方式、秒數
  句型密度：和蒸餾來源的實際頻率比較（每 10 分鐘），超過就是公式腔
  類比清單：一眼看出是不是每段換一個比喻（寬鬆算法：就像／好比／類似／有點像／像是／跟…一樣／如同／想像成／當成）
  錯誤（必須修）與警告（要有理由才保留）
"""
import argparse
import json
import re
import sys

SKELETON = [('鉤子', ('鉤子',)), ('登場', ('登場', '主角登場')), ('定位', ('定位',)), ('推導', ('推導',)),
            ('組裝', ('組裝',)), ('歷史', ('歷史',)), ('串流', ('串流',)), ('關係', ('關係', '階梯')), ('收尾', ('收尾',))]
PROBLEM_LIKE = {'問題': '解決問題', '推翻': '推翻上一步', '疑慮': '回應疑慮',
                '提問': '解決問題', '直覺': '解決問題', '質疑': '回應疑慮'}  # 後三個是舊版代號
OTHER_ENTRY = {'延伸': '延伸', '對照': '對照', '命名': '合起來命名'}
SKIP_STEPS = {'—', '標題', '自答', '類比', '白話', '糾錯'}
RATE = 5.4  # 字／秒（中文字＋英文詞）

# 類比用寬鬆算法：只數「就像／好比／類似於」時，寫稿的人會改用「有點像」「跟 git 一樣」繞過去（iteration-1 評估實測）。
# 蒸餾來源 10 部影片（約 89 分鐘）用這組寬鬆算法算出來是每 10 分鐘 4.4 次，和上限 4.5 一致；只數「就像／好比／類似於」是 2.3 次。
ANALOGY_RX = r'就像|好比|類似|有點像|像是|跟[^，。、不都]{1,12}一樣|如同|想像成|當成'  # 「跟 git commit 一樣」算；「跟 A 不一樣」「都一樣」不算

# 每 10 分鐘的上限：蒸餾來源 10 部影片的實際頻率（見 narrative-engine.md 第 4 節）
BUDGET = [
    ('轉折宣告（問題又來了／這還不夠）', r'問題[又就]*[又]*來了|这还不够|這還不夠|新問題', 4),
    ('反問（怎麼辦／有辦法嗎）', r'怎麼辦|怎么办|有辦法.{0,10}[嗎？?]|有解法|有沒有更好|有更好的', 3.5),
    ('自問自答（有。／好辦／很簡單）', r'(^|[，。？?])\s*(有[。，！]|好辦|很簡單|當然有)', 2.5),  # 10 部嚴格計數約 1／10 分，28 部寬鬆算法中位約 2.6；voice.md 要「問了就答」，取 2.5
    ('直覺做法（很容易想到／最直覺）', r'很容易想到|最直覺|最簡單的想法|最簡單的做法', 1),
    ('類比（就像／好比／有點像／跟…一樣）', ANALOGY_RX, 4.5),
    ('白話壓縮（說白了／本質上）', r'說白了|本質上', 3),
    ('糾錯（注意，）', r'注意[，,]', 2.5),
]


# 正則數不到、但可能是同一種句型的說法：列出來給人判斷，不計入上限（上限是用上面的窄定義從蒸餾來源算出來的）
CANDIDATES = [
    ('糾錯', r'很多人以為|常聽人說|常聽到|網路上常說|網上很多說|其實不是|並不是|並沒有'),
    ('類比', r'好像|就好比|寫成.{0,8}就是|可以想成|比喻'),
]
JOKE = re.compile(r'<!--\s*笑點[：:]?\s*(.*?)\s*-->')
OK_IN_DERIVATION = ('痛點', '動機', '轉場', '例子')  # 推導段裡允許的笑點類型
MAX_JOKE_GAP = 120  # 秒；telling-it-well.md：超過兩分鐘沒有會心一笑的地方


def load_script(path):
    """script.md → 和 beats.json 同樣形狀的句子清單；另外回傳笑點（句子索引、類型）。"""
    beats, jokes = [], []
    src = open(path, encoding='utf-8').read()
    # 稿子若接著附了字幕行或自我檢查（`# 第二部分：字幕行`、`# 自我檢查`），只檢查第一遍旁白，不然片長和密度會算成兩倍
    m = re.search(r'^# [^\n]*(第二部分|字幕行|自我檢查|長度估算)[^\n]*$', src, flags=re.M)
    if m and m.start() > 0:
        src = src[:m.start()]
    for block in src.split('\n## ')[1:]:
        head, _, body = block.partition('\n')
        head = head.strip()
        m = re.search(r'\[(\S+?)\]\s*$', head)
        entry = m.group(1) if m else None
        head = re.sub(r'\s*\[\S+?\]\s*$', '', head)
        concept = head.split('：', 1)[1].strip() if head.startswith('推導') and '：' in head else None
        body = '\n'.join(l for l in body.splitlines() if not l.lstrip().startswith('>'))
        first = True
        for sent in re.findall(r'[^。？！]+[。？！」]*(?:\s*<!--.*?-->)?', body, flags=re.S):
            for j in JOKE.findall(sent):
                jokes.append((len(beats) - (0 if re.sub(JOKE, '', sent).strip() else 1), j or '未標類型'))
            text = re.sub(r'<!--.*?-->', '', sent, flags=re.S).strip()
            if not text:
                continue
            b = {'id': f's{len(beats) + 1:03d}', 'section': head, 'text': text}
            if concept:
                b['concept'] = concept
                if first and entry:
                    b['step'] = entry
            first = False
            beats.append(b)
    return beats, jokes


def units(text):
    t = re.sub(r'[{}]', '', text)
    return len(re.findall(r'[一-鿿]', t)) + len(re.findall(r'[A-Za-z0-9]+', t))


def skeleton_of(section):
    for name, keys in SKELETON:
        if any(section.startswith(k) for k in keys):
            return name
    return '其他'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('beats')
    ap.add_argument('--timeline')
    ap.add_argument('--title', default='', help='影片標題；問到「關係」「為什麼離不開」「差別」這類關係題時，會檢查有沒有關係段落')
    ap.add_argument('--min-problem-ratio', type=float, default=0.6)
    ap.add_argument('--min-concept-seconds', type=float, default=20)
    args = ap.parse_args()

    script_mode = args.beats.endswith('.md')
    jokes = []
    if script_mode:
        beats, jokes = load_script(args.beats)
    else:
        beats = json.load(open(args.beats))['beats']
    dur = {}
    if args.timeline:
        tl = json.load(open(args.timeline))
        for b in tl['beats']:
            dur[b['id']] = max(0, b['end'] - b['start']) / tl['fps']
    for b in beats:
        if b['id'] not in dur:
            dur[b['id']] = units(b['text']) / RATE
    total = sum(dur[b['id']] for b in beats) or 1
    errors, warns = [], []

    if not script_mode and not any('step' in b or 'concept' in b for b in beats):
        sys.exit('beats.json 沒有 step／concept 欄位。請用新版 beats.md 格式，並用 beats_md_to_json.py 轉換。')

    # 骨架
    sec_time, sec_first = {}, {}
    t = 0.0
    for b in beats:
        sk = skeleton_of(b.get('section', ''))
        if b.get('step') in ('組裝', '串流', '階梯', '收尾', '鉤子', '登場', '定位'):
            sk = {'階梯': '關係'}.get(b['step'], b['step'])
        sec_time[sk] = sec_time.get(sk, 0) + dur[b['id']]
        sec_first.setdefault(sk, t)
        t += dur[b['id']]
    for need in ('鉤子', '推導', '組裝', '收尾'):
        if need not in sec_time:
            errors.append(f'缺少骨架段落「{need}」')
    if re.search(r'關係|離不開|為什麼(還)?(要|需要|用|有)|和.+(怎麼|如何)|跟.+(怎麼|如何)|差別|區別|比較', args.title) and '關係' not in sec_time:
        warns.append('標題在問 X 和 Y 怎麼搭、為什麼需要（關係題），但沒有關係／階梯／對照段落')
    if '鉤子' in sec_time and sec_time['鉤子'] / total > 0.15:
        warns.append(f'鉤子佔 {sec_time["鉤子"] / total * 100:.0f}%，超過 15%')
    if '組裝' in sec_first:
        p = sec_first['組裝'] / total * 100
        if not 50 <= p <= 92:
            warns.append(f'組裝揭曉在片長 {p:.0f}%，通常在 55～90%')

    # 概念
    order, info = [], {}
    for b in beats:
        c = b.get('concept')
        if not c:
            continue
        if c not in info:
            order.append(c)
            info[c] = {'steps': [], 'seconds': 0.0}
        info[c]['steps'].append(b.get('step', '—'))
        info[c]['seconds'] += dur[b['id']]
    rows, problem_like = [], 0
    for c in order:
        st = [s for s in info[c]['steps'] if s not in SKIP_STEPS]
        first = st[0] if st else '—'
        if first in PROBLEM_LIKE:
            entry = PROBLEM_LIKE[first]
            problem_like += 1
        elif first in OTHER_ENTRY:
            entry = OTHER_ENTRY[first]
        else:
            entry = f'未標出場方式（以「{first}」開始）'
            if script_mode and first == '—':
                warns.append(f'「{c}」的標題沒有標出場方式（例如 `## 推導二：{c} [推翻]`）')
            else:
                warns.append(f'「{c}」的第一句不是問題、推翻、疑慮、延伸、對照或命名，而是「{first}」：可能是名詞巡禮')
        if script_mode:
            pass  # 口語段落稿不檢查定義句
        elif '定義' not in st:
            errors.append(f'「{c}」沒有定義句')
        else:
            # 每個定義句之前（同一概念內）都要已經講過機制
            seen_mech = False
            for s in st:
                if s == '機制':
                    seen_mech = True
                elif s == '定義' and not seen_mech and '機制' in st:
                    warns.append(f'「{c}」有定義句出現在機制之前（應該先講機制再命名）')
                    break
        if info[c]['seconds'] < args.min_concept_seconds:
            warns.append(f'「{c}」只有 {info[c]["seconds"]:.0f} 秒（少於 {args.min_concept_seconds:g} 秒，通常是名詞巡禮）')
        rows.append((c, entry, info[c]['seconds']))
    ratio = problem_like / len(order) if order else 0
    tagged = any(b.get('step') for b in beats if b.get('concept'))
    if order and ratio < args.min_problem_ratio and (tagged or not script_mode):
        errors.append(f'以問題、推翻或疑慮出場的概念只有 {ratio * 100:.0f}%（至少 {args.min_problem_ratio * 100:.0f}%）：比較像在介紹名詞，不是推導')
    if not order:
        errors.append('沒有任何概念（concept 欄位都是空的）')

    # 句型密度（公式腔）
    text = '\n'.join(re.sub(r'[{}【】]', '', b['text']) for b in beats)
    per10 = 600 / total
    density = []
    for name, rx, cap in BUDGET:
        n = len(re.findall(rx, text, flags=re.M))
        rate = n * per10
        density.append((name, n, rate, cap))
        if rate > cap and n >= 3:
            warns.append(f'公式腔：{name} 每 10 分鐘 {rate:.1f} 次，超過上限 {cap:g}')
    analogies = [b['text'] for b in beats if re.search(ANALOGY_RX, b['text'])]

    cands = []
    for b in beats:
        for name, rx in CANDIDATES:
            if re.search(rx, b['text']) and not re.search(ANALOGY_RX + r'|注意[，,]', b['text']):
                cands.append((name, b['text']))

    # 笑點時間點與間隔（只有 script.md 模式有標記）
    start, t = {}, 0.0
    for b in beats:
        start[b['id']] = t
        t += dur[b['id']]
    joke_rows = []
    for idx, kind in jokes:
        b = beats[max(0, min(idx, len(beats) - 1))]
        joke_rows.append((round(start[b['id']] + dur[b['id']]), b.get('section', ''), kind, b['text']))
    if script_mode:
        if not joke_rows:
            warns.append('沒有標任何笑點（`<!-- 笑點：類型 -->`）。整支片太正經，回到 lesson.md 的痛點清單找')
        else:
            points = [0.0] + [r[0] for r in joke_rows] + [round(total)]
            for a, b2 in zip(points, points[1:]):
                if b2 - a > MAX_JOKE_GAP:
                    warns.append(f'{a // 60:.0f}:{a % 60:02.0f}～{b2 // 60:.0f}:{b2 % 60:02.0f} 有 {b2 - a:.0f} 秒沒有笑點（超過 {MAX_JOKE_GAP} 秒）：回痛點清單找；找不到真的好笑的，就保持正經，不要硬補（只超過十幾秒可以直接保留這條警告）')
            if not any(skeleton_of(r[1]) == '鉤子' for r in joke_rows):
                warns.append('鉤子沒有笑點：開場幾乎每支參考影片都有')
            for r in joke_rows:
                if skeleton_of(r[1]) == '推導' and not any(k in r[2] for k in OK_IN_DERIVATION):
                    warns.append(f'推導段有笑點（{r[1]}，類型「{r[2]}」）：機制說明裡不放笑點；在痛點、動機、轉場的話，類型要標出來')

    # 輸出
    src = 'timeline' if args.timeline else f'估算（{RATE} 字／秒）'
    out = [f'# 內容檢查：{len(beats)} 拍，約 {total:.0f} 秒（時間來源：{src}）', '']
    out += ['## 骨架', '', '| 段落 | 秒數 | 佔比 | 開始於 |', '|---|---|---|---|']
    for name, _ in SKELETON + [('其他', ())]:
        if name in sec_time:
            out.append(f'| {name} | {sec_time[name]:.0f} | {sec_time[name] / total * 100:.0f}% | {sec_first[name] / total * 100:.0f}% |')
    out += ['', f'## 概念（{len(order)} 個，以問題／推翻／疑慮出場 {problem_like} 個，{ratio * 100:.0f}%）', '',
            '| 概念 | 出場方式 | 秒數 |', '|---|---|---|']
    out += [f'| {c} | {e} | {s:.0f} |' for c, e, s in rows]
    if rows:
        out += ['', f'每個概念平均 {sum(r[2] for r in rows) / len(rows):.0f} 秒（參考 40～60 秒；低於 20 秒通常是名詞巡禮）。']
    out += ['', '## 句型密度（每 10 分鐘，上限來自蒸餾來源的實際頻率）', '', '| 句型 | 次數 | 每 10 分鐘 | 上限 |', '|---|---|---|---|']
    out += [f'| {n} | {c} | {r:.1f} | {cap:g} |' for n, c, r, cap in density]
    out += ['', f'## 類比清單（{len(analogies)} 個；最好都在同一個比喻世界裡）', '']
    out += [f'- {a}' for a in analogies] or ['- 無']
    out += ['', f'## 可能的糾錯／類比（正則外，{len(cands)} 句；不計入上限，請人工判斷）', '']
    out += [f'- {n}：{t}' for n, t in cands] or ['- 無']
    if script_mode:
        out += ['', f'## 笑點（{len(joke_rows)} 個）', '', '| 時間 | 段落 | 類型 | 句子 |', '|---|---|---|---|']
        out += [f'| {tt // 60:.0f}:{tt % 60:02.0f} | {sec} | {k} | {txt[:24]} |' for tt, sec, k, txt in joke_rows] or ['| — | — | — | 無 |']
    out += ['', '## 錯誤', ''] + ([f'- {e}' for e in errors] or ['- 無'])
    out += ['', '## 警告', ''] + ([f'- {w}' for w in warns] or ['- 無'])
    print('\n'.join(out))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
