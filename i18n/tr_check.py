#!/usr/bin/env python3
"""번역 검사. 원문과 번역의 줄 구조, 숫자, 길이를 비교해 UI 칸을 넘길 만한 긴 번역과 빠진 번역을 찾아요.

  python3 i18n/tr_check.py wiki                       # 위키 tr/<lang>.json 전체
  python3 i18n/tr_check.py wiki tumblecrown/classes   # 문서 몇 개만
  python3 i18n/tr_check.py notes <patchnotes.json>... # 패치노트 tr (게임 저장소 파일도 됨)

검사하는 것
  - 빠짐/낡음: 위키 번역이 없거나, 원문이 바뀌어 해시가 안 맞음
  - 구조: 제목(##)·목록·표·:: 줄의 순서와 수가 원문과 같은지
  - 숫자: 원문의 숫자가 번역에 다 있는지 (1,000 / 1.000 / 0,65 같은 표기 차이는 같게 봐요)
  - 길이: 언어별 길이 비율, 원문보다 훨씬 긴 한 줄, 너무 긴 제목 (UI 칸을 넘기 쉬운 것)
  - 한글 남음: 번역에 한글이 남았는지 (gk는 빼요)
고칠 것은 CHECK, 한번 볼 것(숫자 표기·짧은 번역)은 참고로 보여 줘요. CHECK가 있으면 종료 코드 1이에요.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANGS = json.load(open(os.path.join(HERE, 'languages.json'), encoding='utf-8'))
# 한국어 대비 글자 수 비율 (낮음, 높음). 범위를 넘으면 빠진 문장이나 지나치게 긴 번역일 수 있어요.
RATIO = {'en': (1.3, 4.2), 'de': (1.5, 5.0), 'fr': (1.5, 5.0), 'es': (1.5, 5.0), 'ja': (0.7, 2.6),
         'pt': (1.5, 5.0), 'ru': (1.4, 5.0), 'tr': (1.3, 4.6), 'it': (1.5, 5.0), 'pl': (1.4, 5.0), 'ar': (1.1, 4.2), 'nw': (0.8, 4.2)}
TITLE_MAX = {'ja': 40}          # 그 밖의 언어는 TITLE_MAX_DEFAULT
TITLE_MAX_DEFAULT = 80

def fnv(s):
    h = 0x811c9dc5
    b = s.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xffffffff
    return '%08x' % h

def kinds(t):
    out = []
    for l in t.split('\n'):
        s = l.lstrip()
        if s.startswith('## '): out.append('h2')
        elif s.startswith('### '): out.append('h3')
        elif s.startswith('::'): out.append('kv')
        elif s.startswith('|'): out.append('tb')
        elif re.match(r'^(- |\* |\d+\. )', s): out.append('li')
        elif s == '': out.append('')
        else: out.append('p')
    return out

def nums(t):
    t = re.sub(r'(?<=\d)[,.  ](?=\d{3}(?!\d))', '', t)
    return sorted(x.replace(',', '.') for x in re.findall(r'\d+(?:[.,]\d+)?', t))

def compare(src, tr, lang, title_src=None, title_tr=None, structure=True):
    """(errs, hints): errs는 고쳐야 할 것, hints는 사람이 한번 볼 것(숫자 표기·길이 비율)."""
    errs, hints = [], []
    if structure:
        ks, kt = [k for k in kinds(src) if k], [k for k in kinds(tr) if k]      # 빈 줄 차이는 보지 않아요
        if ks != kt:
            for i, (a, b) in enumerate(zip(ks, kt)):
                if a != b:
                    errs.append('%d번째 덩어리 종류 %s / %s' % (i + 1, a, b)); break
            if len(ks) != len(kt): errs.append('덩어리 수 %d / %d' % (len(ks), len(kt)))
    ns, nt = nums(src), nums(tr)
    # 0~9 같은 작은 정수는 번역에서 낱말(one, deux, 一つ)로 쓰일 수 있어 빼요
    miss = sorted(n for n in set(ns) if ns.count(n) > nt.count(n) and (len(n) > 1))
    if miss: hints.append('숫자 확인: ' + ' '.join(miss[:12]))
    lo, hi = RATIO.get(lang, (0.7, 5.0))
    nocode = lambda x: re.sub(r'```[\s\S]*?```|`[^`]*`', '', x)
    ls, lt = len(nocode(src)), len(nocode(tr))
    if ls >= 40:
        r = lt / max(1, ls)
        if r > hi: errs.append('길이 비율 %.2f (최대 %.1f)' % (r, hi))
        elif r < lo: hints.append('길이 비율 %.2f (보통 %.1f 이상)' % (r, lo))
    for a, b in zip([x for x in src.split('\n') if x.strip()], [x for x in tr.split('\n') if x.strip()]):
        if len(a) > 8 and len(b) / len(a) > hi * 1.8:
            errs.append('한 줄이 원문보다 훨씬 김: ' + b[:60]); break
    if title_tr is not None:
        mx = TITLE_MAX.get(lang, TITLE_MAX_DEFAULT)
        if len(title_tr) > mx: hints.append('제목이 %d자 (보통 %d자 안)' % (len(title_tr), mx))
    if lang != 'gk':
        plain = re.sub(r'`[^`]*`', '', (title_tr or '') + '\n' + tr)      # 코드 안의 한글은 그대로 둬요
        plain = re.sub(r'[가-힣][가-힣 ]*\s*[(（][^)）]*[)）]', '', plain)     # 「합계 (sum)」처럼 뜻을 단 한국어 예시도요
        left = re.findall(r'[가-힣]+', plain)
        if left: errs.append('한글 남음: ' + ' '.join(left[:8]))
    return errs, hints

def report(name, errs, hints):
    if errs: print(name, 'CHECK: ' + ' | '.join(errs + hints)); return 1
    if hints: print(name, '참고: ' + ' | '.join(hints))
    return 0

def check_wiki(keys):
    P = json.load(open(os.path.join(ROOT, 'wiki/pages.json'), encoding='utf-8'))
    T = {}
    for l in LANGS['translated']:
        f = os.path.join(ROOT, 'wiki/tr/%s.json' % l)
        T[l] = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    bad = 0; n = 0
    for p in P:
        k = p['game'] + '/' + p['slug']
        if keys and k not in keys: continue
        n += 1
        h = fnv(p['title'] + '\n' + p['body'])
        for l in LANGS['translated']:
            x = T[l].get(k)
            if not x: print(k, l, 'CHECK: 번역 없음'); bad += 1; continue
            e, hn = compare(p['body'], x.get('b', ''), l, p['title'], x.get('t', ''))
            if x.get('h') != h: e.insert(0, '원문이 바뀌어 낡음')
            bad += report('%s %s' % (k, l), e, hn)
    print('위키 문서 %d개 × %d개 언어 검사, 문제 %d건' % (n, len(LANGS['translated']), bad))
    return bad

def check_notes(files):
    bad = 0; n = 0
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        notes = d['notes'] if isinstance(d, dict) else d
        for x in notes:
            n += 1; name = '%s %s %s' % (os.path.relpath(f), x.get('date', ''), x.get('build', ''))
            tr = x.get('tr')
            if not tr: print(name, 'CHECK: 번역 없음'); bad += 1; continue
            for l in LANGS['translated']:
                y = tr.get(l)
                if not y: print(name, l, 'CHECK: 이 언어 번역 없음'); bad += 1; continue
                items_s, items_t = x.get('items', []), y.get('items', [])
                e, hn = compare('\n'.join(items_s), '\n'.join(items_t), l, x.get('title', ''), y.get('title', ''), structure=False)
                if len(items_s) != len(items_t): e.insert(0, '항목 수 %d / %d' % (len(items_s), len(items_t)))
                bad += report('%s %s' % (name, l), e, hn)
    print('패치노트 %d개 검사, 문제 %d건' % (n, bad))
    return bad

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('wiki', 'notes'):
        print(__doc__); sys.exit(2)
    bad = check_wiki(set(a[1:])) if a[0] == 'wiki' else check_notes(a[1:])
    sys.exit(1 if bad else 0)
