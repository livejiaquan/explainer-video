#!/usr/bin/env python3
"""稿子和 claims.md 對帳。

用法：python3 claims_check.py script.md claims.md

script.md：句尾用 [c3] 或 [c3,c5] 標出這句用到的說法。<!-- --> 註解和 > 引言行不檢查。
claims.md：markdown 表格，前四欄依序是 id、說法、狀態、來源（見 references/claims-and-sourcing.md）。

檢查：
  錯誤：句子標了 claims.md 裡沒有的編號。
  錯誤：用到「單一報導／指控／傳聞」的句子，沒有講出處（據、根據、報導、說、指出、引述、統計、流傳……）。
  警告：句子裡有數字、金額、日期或指控字眼，卻沒有標任何編號（可能是沒來源的事實句）。
  警告：用到「本片分析」的句子，沒有判斷語氣（我覺得、看起來、可能、從這個角度……）。
  資訊：claims.md 裡沒被用到的說法。
"""
import re
import sys

SOURCE_WORDS = re.compile(r'據|根據|报导|報導|報道|說|指出|引述|統計|表示|聲明|起訴書|流傳|宣布|公布|寫道|回應|認為|主張|質疑|反問|上訴理由|指控|起訴|引用')
JUDGE_WORDS = re.compile(r'算一下|算起來|換算|換句話說|大約|差不多|我覺得|我認為|看起來|可能|或許|從這個角度|如果把|換句話說|推測|估計|恐怕|似乎|不一定')
FACTY = re.compile(r'\d|[一二三四五六七八九十百千萬億兆]+(?:億|萬|兆|%|美元|元|倍|席|次|號|日|月|年)|間諜|起訴|指控|詐騙|竊|洩漏|調查|監控|違法|涉嫌')
NEED_SOURCE = {'單一報導', '指控', '傳聞'}


def load_claims(path):
    claims = {}
    for line in open(path, encoding='utf-8'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 3 and re.fullmatch(r'c\d+', cells[0]):
            claims[cells[0]] = {'text': cells[1], 'status': cells[2]}
    return claims


def sentences(path):
    text = open(path, encoding='utf-8').read()
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    out, section = [], ''
    for line in text.splitlines():
        if line.startswith('#'):
            section = line.lstrip('#').strip()
            continue
        if not line.strip() or line.lstrip().startswith('>'):
            continue
        for s in re.findall(r'[^。？！?!]+[。？！?!]?(?:\s*\[[^\]]*\])*', line.replace('⏸', '')):
            if s.strip():
                out.append((section, s.strip()))
    return out


def main(script, claims_path):
    claims = load_claims(claims_path)
    used, errors, warns = set(), [], []
    for section, s in sentences(script):
        ids = re.findall(r'c\d+', ' '.join(re.findall(r'\[([^\]]*)\]', s)))
        body = re.sub(r'\[[^\]]*\]', '', s)
        short = f'[{section[:10]}] {body[:60]}'
        for i in ids:
            used.add(i)
            c = claims.get(i)
            if not c:
                errors.append(f'{short}：標了 {i}，claims.md 裡沒有')
                continue
            if c['status'] in NEED_SOURCE and not SOURCE_WORDS.search(body):
                errors.append(f'{short}：{i} 是「{c["status"]}」，句子裡沒有講出處')
            if c['status'] == '本片分析' and not JUDGE_WORDS.search(body):
                warns.append(f'{short}：{i} 是本片分析，句子聽起來像事實，考慮加判斷語氣')
        if not ids and FACTY.search(body):
            warns.append(f'{short}：有數字或指控字眼，但沒有標來源')
    unused = sorted(set(claims) - used, key=lambda x: int(x[1:]))

    print(f'claims.md：{len(claims)} 條；稿子用到 {len(used)} 條\n')
    print(f'## 錯誤（{len(errors)}）')
    print('\n'.join(f'- {e}' for e in errors) or '- 無')
    print(f'\n## 警告（{len(warns)}）')
    print('\n'.join(f'- {w}' for w in warns) or '- 無')
    print(f'\n## 沒用到的說法（{len(unused)}）')
    print('- ' + '、'.join(unused) if unused else '- 無')
    return 1 if errors else 0


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:3]))
