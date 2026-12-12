#!/usr/bin/env python3
"""허브 main에서 위키를 바꾼 커밋을 뽑아요. 번역 루틴을 돌리기 전에 먼저 실행해요.

  python3 i18n/wiki_commits.py                 # 마지막 번역 커밋(wiki/tr을 바꾼 커밋) 뒤부터
  python3 i18n/wiki_commits.py --since 4c0e4b5 # 이 커밋 뒤부터
  python3 i18n/wiki_commits.py --since 2026-12-08
  python3 i18n/wiki_commits.py --json          # 기계가 읽을 형태

커밋마다 원문(pages.json)에서 바뀐 문서 키(game/slug)와, 그 커밋이 번역 파일을 바꿨는지 보여 줘요.
아무 커밋도 없으면 "위키 변경 없음"을 기록으로 말할 수 있어요.
"""
import json, re, subprocess, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def git(*a):
    return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, check=True).stdout

def pages_at(rev):
    try:
        raw = git('show', f'{rev}:wiki/pages.json')
    except subprocess.CalledProcessError:
        return {}
    return {p['game'] + '/' + p['slug']: (p.get('title', ''), p.get('body', '')) for p in json.loads(raw)}

def main():
    args = sys.argv[1:]
    as_json = '--json' in args
    since = None
    if '--since' in args:
        since = args[args.index('--since') + 1]
    ref = 'origin/main'
    try:
        git('rev-parse', '--verify', ref)
    except subprocess.CalledProcessError:
        ref = 'HEAD'
    if since is None:
        since = git('log', '-1', '--format=%H', ref, '--', 'wiki/tr').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', since):
        rng = ['--since', since, ref]
    else:
        rng = [f'{since}..{ref}']
    log = git('log', '--reverse', '--format=%H%x09%ad%x09%s', '--date=short', *rng, '--', 'wiki/').strip()
    out = []
    for line in filter(None, log.split('\n')):
        sha, date, subj = line.split('\t', 2)
        files = git('show', '--name-only', '--format=', sha).split()
        changed = []
        if 'wiki/pages.json' in files:
            a, b = pages_at(sha + '^'), pages_at(sha)
            for k in sorted(set(a) | set(b)):
                if a.get(k) != b.get(k):
                    changed.append(k + ('' if k in a and k in b else (' (새 문서)' if k in b else ' (지움)')))
        tr = sorted(f for f in files if f.startswith('wiki/tr/'))
        out.append({'sha': sha[:7], 'date': date, 'subject': subj, 'pages': changed, 'tr_files': tr,
                    'other_files': sorted(f for f in files if f.startswith('wiki/') and f != 'wiki/pages.json' and not f.startswith('wiki/tr/'))})
    if as_json:
        print(json.dumps({'since': since, 'ref': ref, 'commits': out}, ensure_ascii=False, indent=1))
        return
    print(f'기준: {since[:12]} 이후 {ref}의 위키 커밋 {len(out)}개')
    if not out:
        print('위키 변경 없음')
    for c in out:
        print(f"- {c['date']} {c['sha']} {c['subject']}")
        if c['pages']:
            print('    원문 바뀐 문서: ' + ', '.join(c['pages']))
        if c['tr_files']:
            print('    번역 파일: ' + ', '.join(c['tr_files']))
        if c['other_files']:
            print('    그 밖의 파일: ' + ', '.join(c['other_files']))

if __name__ == '__main__':
    main()
