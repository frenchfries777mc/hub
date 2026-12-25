#!/usr/bin/env python3
"""help/index.html 의 QA 목록 -> JS 없이 읽히는 help/faq/index.html. 질문을 고친 뒤 `python3 help/build-faq.py` 를 돌려 같이 커밋."""
import re, os, json, subprocess, tempfile, html
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
i = src.index('var QA=['); j = src.index('\n];', i) + 3
tmp = tempfile.mkdtemp(); out = os.path.join(tmp, 'qa.json')
open(os.path.join(tmp, 'qa.js'), 'w', encoding='utf-8').write(src[i:j] + '\nrequire("fs").writeFileSync(%s,JSON.stringify(QA));' % json.dumps(out))
subprocess.check_call(['node', os.path.join(tmp, 'qa.js')])
qa = json.load(open(out, encoding='utf-8'))
bs = open(os.path.join(HERE, '..', 'wiki', 'build-static.py'), encoding='utf-8').read()
m = re.search(r"HEAD = \'\'\'(.*?)\'\'\'\nFOOT = \'\'\'(.*?)\'\'\'", bs, re.S)
HEAD, FOOT = m.group(1), m.group(2)
e = html.escape
body = '    <h1>자주 묻는 질문</h1>\n    <p class="lead">Frenchfries777을 처음 쓰는 사람이 가장 많이 묻는 질문 %d개와 답이에요. 계정, 허브 코인, 게임, 도구에 대해 정리했어요. 답을 못 찾으면 <a href="/help/">질문 남기기</a>를 써 주세요.</p>\n' % len(qa)
cat = None
for c, id_, q, a in qa:
    if c != cat: body += '    <h2>%s</h2>\n' % e(c); cat = c
    body += '    <h3 id="%s">%s</h3>\n    %s\n' % (id_, e(q), a)
d = '/help/faq/'
s = HEAD % dict(title='자주 묻는 질문 - Frenchfries777', desc='Frenchfries777 계정, 허브 코인, 게임, 도구에 대해 자주 묻는 질문과 답이에요.', path=d)
os.makedirs(os.path.join(HERE, 'faq'), exist_ok=True)
open(os.path.join(HERE, 'faq', 'index.html'), 'w', encoding='utf-8').write(s + body + FOOT)
print('faq', len(qa))
