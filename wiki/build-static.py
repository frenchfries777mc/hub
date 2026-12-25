#!/usr/bin/env python3
"""pages.json -> 글만 있는 정적 위키 문서(wiki/p/<game>/<slug>/index.html + wiki/p/index.html).
JS 없이 크롤러가 읽는 용도. pages.json을 고친 뒤 `python3 wiki/build-static.py` 한 번 돌려서 같이 커밋."""
import json, re, html, os, shutil
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'p')
NAMES = [('stickseum','스틱세움 (Stickseum)'),('seumarena','세움아레나 (SeumArena)'),('crownenvoy','Crown Envoy'),('beaconfall','Beaconfall'),
 ('isleport','Isleport'),('vowkeep','Vowkeep'),('tumblecrown','Tumble Crown'),('dummyparty','Dummy Party'),('gatecrash','Gatecrash'),
 ('tools','Tools'),('educations','Educations'),('account','커뮤니티 · 계정'),('hub','Hub')]
NM = dict(NAMES)
esc = lambda s: html.escape(str(s), quote=True)
def inl(s):
    cs = []
    s = esc(s)
    s = re.sub(r'`([^`]+)`', lambda m: (cs.append(m.group(1)), '\x01%d\x01' % (len(cs)-1))[1], s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
    return re.sub('\x01(\\d+)\x01', lambda m: '<code>%s</code>' % cs[int(m.group(1))], s)
def render(text):
    out = []; lst = None; para = []; info = []; fence = None
    def fp():
        nonlocal para
        if para: out.append('<p>' + '<br>'.join(para) + '</p>'); para = []
    def fl():
        nonlocal lst
        if lst: out.append('</%s>' % lst); lst = None
    for raw in str(text or '').replace('\r', '').split('\n'):
        l = raw.rstrip()
        if fence is not None:
            if l.startswith('```'): out.append('<pre><code>%s</code></pre>' % esc('\n'.join(fence))); fence = None
            else: fence.append(l)
            continue
        if l.startswith('```'): fp(); fl(); fence = []; continue
        m = re.match(r'^::\s*([^=]+?)\s*=\s*(.*)$', l)
        if m: info.append((m.group(1), m.group(2))); continue
        m = re.match(r'^!(img/[a-z0-9_-]+\.(?:webp|png|jpg))$', l)
        if m: fp(); fl(); out.append('<img src="/wiki/%s" alt="" loading="lazy" style="max-width:100%%;height:auto;border-radius:10px">' % m.group(1)); continue
        if re.match(r'^#{2,3}\s+', l): fp(); fl(); out.append('<h2>%s</h2>' % inl(re.sub(r'^#{2,3}\s+', '', l))); continue
        m = re.match(r'^\s*[-•]\s+(.*)$', l)
        if m:
            fp()
            if lst != 'ul': fl(); out.append('<ul>'); lst = 'ul'
            out.append('<li>%s</li>' % inl(m.group(1))); continue
        m = re.match(r'^\s*\d+[.)]\s+(.*)$', l)
        if m:
            fp()
            if lst != 'ol': fl(); out.append('<ol>'); lst = 'ol'
            out.append('<li>%s</li>' % inl(m.group(1))); continue
        if not l.strip(): fp(); fl(); continue
        fl(); para.append(inl(l))
    if fence is not None: out.append('<pre><code>%s</code></pre>' % esc('\n'.join(fence)))
    fp(); fl()
    rows = [(k, v) for k, v in info if k.lower() != 'image']
    pics = [v.strip() for k, v in info if k.lower() == 'image' and re.match(r'^img/[a-z0-9_-]+\.(webp|png|jpg)$', v.strip())]
    box = ''
    if rows:
        box = '<table class="info">' + ''.join('<tr><th>%s</th><td>%s</td></tr>' % (inl(k), inl(v)) for k, v in rows) + '</table>'
    box += ''.join('<img src="/wiki/%s" alt="" loading="lazy" style="max-width:320px;height:auto;border-radius:10px">' % p for p in pics)
    return box + ''.join(out)
def snip(body,n=260):
    t=[]
    for l in str(body).replace('\r','').split('\n'):
        l=l.strip()
        if not l or re.match(r'^::|^```|^!img',l): continue
        l=re.sub(r'\*\*|^#{2,3}\s+|^[-•]\s+|^\d+[.)]\s+','',l); t.append(l)
        if sum(map(len,t))>n: break
    r=' '.join(t); return r[:n]+('…' if len(r)>n else '')
def desc(body):
    for l in str(body).replace('\r', '').split('\n'):
        l = l.strip()
        if not l or re.match(r'^#{2,3}\s|^::|^```|^!img', l): continue
        l = re.sub(r'\*\*', '', l); l = re.sub(r'^[-•]\s+|^\d+[.)]\s+', '', l)
        return l[:140]
    return ''
HEAD = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="copyright" content="© 2026 Frenchfries777. CC BY-NC-ND 4.0 (https://creativecommons.org/licenses/by-nc-nd/4.0/)">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="https://frenchfries777.com%(path)s">
<meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s"><meta property="og:type" content="article"><meta property="og:url" content="https://frenchfries777.com%(path)s"><meta property="og:site_name" content="Frenchfries777">
<meta name="theme-color" content="#0e0e0e">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-7437884243343500"
     crossorigin="anonymous"></script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script src="/store/theme.js?v=1"></script>
<link rel="stylesheet" href="/store/store.css?v=2">
<style>.info{border-collapse:collapse;margin:0 0 14px}.info th{text-align:left;padding:4px 14px 4px 0;color:var(--dim,#a39c8c);vertical-align:top}.info td{padding:4px 0}pre{overflow:auto;padding:12px;border-radius:10px;background:rgba(127,127,127,.12)}.wl{columns:2 260px;gap:24px}.wl a{display:block;margin:2px 0}.crumb{font-size:14px;opacity:.8}.pn{display:flex;justify-content:space-between;gap:12px;margin-top:22px;flex-wrap:wrap}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <a class="logo" href="/"><img src="/favicon.svg" alt="" width="30" height="30"><span>FRENCHFRIES<b>777</b></span></a>
    <nav class="nav"><a href="/">Hub</a><a href="/games/">Games</a><a href="/educations/">Educations</a><a href="/tools/">Tools</a><a href="/wiki/p/">Wiki</a></nav>
  </header>
  <main>
'''
FOOT = '''  </main>
  <footer class="foot">
    <span>Created by Frenchfries777 · <a href="/">허브로 가기</a> · <a href="/about/">소개</a> · <a href="/privacy/">개인정보처리방침</a> · <a href="/contact/">문의</a></span>
    <span class="ff-copy">© 2026 Frenchfries777 · <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.ko" target="_blank" rel="noopener">CC BY-NC-ND 4.0</a></span>
  </footer>
</div>
</body>
</html>
'''
def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(s)
def main():
    pages = json.load(open(os.path.join(HERE, 'pages.json'), encoding='utf-8'))
    by = {}
    for p in pages: by.setdefault(p['game'], []).append(p)
    for g in by: by[g].sort(key=lambda p: (p.get('sort') or 0, str(p['title'])))
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    idx = []
    for g, gname in NAMES:
        ps = by.get(g, [])
        if not ps: continue
        ov = HEAD % dict(title=esc('%s 위키 문서 모음 - Frenchfries777' % gname), desc=esc('%s 의 캐릭터, 규칙, 조작법, 공략 문서 %d개를 글로 모았어요.' % (gname, len(ps))), path='/wiki/p/%s/' % g)
        ov += '    <p class="crumb"><a href="/wiki/p/">위키</a> › %s</p>\n    <h1>%s 위키 문서 모음</h1>\n    <p class="lead">%s 문서 %d개예요. 제목을 누르면 전체 글을 읽어요.</p>\n' % (esc(gname), esc(gname), esc(gname), len(ps))
        for p in ps:
            ov += '    <h2><a href="/wiki/p/%s/%s/">%s</a></h2>\n    <p>%s</p>\n' % (g, p['slug'], esc(p['title']), esc(snip(p['body'])))
        write(os.path.join(OUT, g, 'index.html'), ov + FOOT)
        idx.append('<h2><a href="/wiki/p/%s/">%s</a></h2><div class="wl">%s</div>' % (g, esc(gname), ''.join('<a href="/wiki/p/%s/%s/">%s</a>' % (g, p['slug'], esc(p['title'])) for p in ps)))
        _unused = ('<h2>%s</h2><div class="wl">%s</div>' % (esc(gname), ''.join('<a href="/wiki/p/%s/%s/">%s</a>' % (g, p['slug'], esc(p['title'])) for p in ps)))
        for i, p in enumerate(ps):
            path = '/wiki/p/%s/%s/' % (g, p['slug'])
            d = desc(p['body']) or ('%s 위키 문서' % gname)
            nav = '<div class="pn">%s%s</div>' % (
                ('<a href="/wiki/p/%s/%s/">← %s</a>' % (g, ps[i-1]['slug'], esc(ps[i-1]['title']))) if i else '<span></span>',
                ('<a href="/wiki/p/%s/%s/">%s →</a>' % (g, ps[i+1]['slug'], esc(ps[i+1]['title']))) if i+1 < len(ps) else '<span></span>')
            s = HEAD % dict(title=esc('%s - %s 위키 · Frenchfries777' % (p['title'], gname)), desc=esc(d), path=path)
            s += '    <p class="crumb"><a href="/wiki/p/">위키</a> › %s</p>\n    <h1>%s</h1>\n    %s\n    %s\n' % (esc(gname), esc(p['title']), render(p['body']), nav)
            s += '    <p class="crumb"><a href="/wiki/#%s/%s">대화형 위키에서 열기 (고치기 · 번역 · 기록)</a></p>\n' % (g, p['slug'])
            write(os.path.join(OUT, g, p['slug'], 'index.html'), s + FOOT)
    s = HEAD % dict(title='위키 문서 목록 - Frenchfries777', desc='스틱세움, 세움아레나, Crown Envoy, Beaconfall, Isleport, Vowkeep, Tumble Crown, Dummy Party, Gatecrash 공략과 Tools · Educations 사용법 문서 전체 목록.', path='/wiki/p/')
    s += '    <h1>위키 문서 목록</h1>\n    <p>Frenchfries777의 게임 9개와 교육·도구 프로그램을 설명하는 문서 %d개예요. 캐릭터와 기술, 건물과 자원, 조작법, 규칙, 팁, 사용 방법을 글로 정리했어요. 고치거나 번역을 보려면 <a href="/wiki/">대화형 위키</a>를 쓰세요.</p>\n    %s\n' % (len(pages), ''.join(idx))
    write(os.path.join(OUT, 'index.html'), s + FOOT)
    print('wrote', len(pages), 'pages')
main()
