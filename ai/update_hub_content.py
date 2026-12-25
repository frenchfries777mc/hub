#!/usr/bin/env python3
"""hub-content.json 을 사이트(각 저장소 main)와 맞춰요.
쓰는 법:  python3 ai/update_hub_content.py [--check]
 - 허브, games, educations, tools, prototypes, chat 저장소의 main 을 새로 받아서 항목을 다시 만들고,
   ai/hub-content.json 과 항목별로 비교해 바뀐 것만 고쳐요 (바뀐 항목은 날짜를 오늘로, 없어진 항목은 지우고, 새 항목은 더해요).
 - 사이트가 기준이에요: 사이트와 다르면 파일을 사이트에 맞춰요.
 - --check 이면 파일을 쓰지 않고 차이만 보여 줘요.
"""
import json,re,subprocess,sys,os,html,datetime,tempfile,collections
from html.parser import HTMLParser
SKIP={'script','style','noscript','template','svg','head','title'}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.out=[]; s.stack=[]; s.title=''; s.desc=''; s.intitle=False; s.hidden=0
    def handle_starttag(s,t,a):
        a=dict(a)
        if t=='title': s.intitle=True
        if t=='meta' and a.get('name')=='description': s.desc=a.get('content','')
        if t in SKIP and t not in ('title','head'): s.stack.append(t)
        elif t not in ('br','img','meta','link','input','hr','source','path','circle','rect'):
            if 'hidden' in a or a.get('aria-hidden')=='true' or 'display:none' in (a.get('style') or '').replace(' ',''): s.stack.append('H:'+t)
            else: s.stack.append('x:'+t)
        if t in ('p','div','li','h1','h2','h3','h4','tr','section','article','br','dt','dd','details','summary','main','header','footer'): s.out.append('\n')
    def handle_endtag(s,t):
        if t=='title': s.intitle=False
        if s.stack:
            for i in range(len(s.stack)-1,-1,-1):
                if s.stack[i].split(':')[-1]==t: del s.stack[i:]; break
        if t in ('p','li','h1','h2','h3','h4','tr','section','article','details'): s.out.append('\n')
    def handle_data(s,d):
        if s.intitle: s.title+=d; return
        if any(x in SKIP or x.startswith('H:') for x in s.stack): return
        s.out.append(d)
def extract(path):
    t=open(path,encoding='utf-8',errors='replace').read()
    p=P(); p.feed(t)
    txt=''.join(p.out); txt=re.sub(r'[ \t ]+',' ',txt); txt=re.sub(r'\n\s*\n+','\n',txt).strip()
    return html.unescape(p.title).strip(), html.unescape(p.desc).strip(), txt

H='';TODAY=''
def build():
    items=[]
    def gdate(repo,path): return TODAY   # 새로 만든 항목의 날짜는 일단 오늘이에요. 바뀌지 않은 항목은 기존 날짜를 그대로 둬요
    NAV={'Hub','Games','Educations','Tools','Wiki','Community','Lounge','Prototypes','Settings','위키','커뮤니티','라운지','설정','🔍','건너뛰기 ✕','패치노트','음악','피드백','GitHub','도움말'}
    def clean(tx,cap=3500):
        out=[]
        for l in tx.split('\n'):
            l=l.strip()
            if not l or l in NAV or l=='🍟' or l.startswith('🍟FRENCH') or l.startswith('HubGames') or l.startswith('FRENCHFRIES777') or 'Created by Frenchfries777' in l or l.startswith('Made by Frenchfries777') or l.startswith('© 2026'): continue
            if out and out[-1]==l: continue
            out.append(l)
        s='\n'.join(out)
        if len(s)>cap:
            s=s[:cap]; s=s[:s.rfind('\n')] if '\n' in s else s
        return s
    def add(id_,cat,title,url,text,updated,lang='ko'):
        text=text.strip()
        if not text: return
        items.append({'id':id_,'category':cat,'title':title,'url':url,'lang':lang,'text':text,'updated':updated})
    # ---------- wiki
    pages=json.load(open(H+'hub/wiki/pages.json',encoding='utf-8'))
    tr={l:json.load(open(H+'hub/wiki/tr/%s.json'%l,encoding='utf-8')) for l in ['en','fr','de','es','ja']}
    for p in pages:
        key=p['game']+'/'+p['slug']; url=BASE+'/wiki/#'+key; d=(p.get('updated_at') or '')[:10] or '2026-11-29'
        add('wiki/'+key,'위키',p['title'],url,p['body'],d,'ko')
        for l,t in tr.items():
            x=t.get(key)
            if x and x.get('b'): add('wiki/%s@%s'%(key,l),'위키',x.get('t') or p['title'],url,x['b'],d,l)
    # ---------- 추가 캐릭터 문서는 지금(최신) 버전에서 새로 들어온 캐릭터만 남겨요 (오너 요청 12-24)
    try:
        vj=json.load(open(H+'games/stickseum/versions.json',encoding='utf-8'))
        sm=next((l for l in vj['versions'][0]['summary'].split('\n') if l.startswith('새 캐릭터')),'')
        n=len([x for x in re.split(r'[·,、]',sm[len('새 캐릭터'):]) if x.strip()])
    except Exception: n=0
    if n:
        for it in items:
            if not it['id'].startswith('wiki/stickseum/new-characters'): continue
            parts=re.split(r'(?m)^(?=## )',it['text'])
            if len(parts)-1<=n: continue
            head,secs=parts[0],parts[1:][-n:]
            hl=head.split('\n')
            for i,l in enumerate(hl):
                if l.startswith(':: ') and ' = ' in l and i==0:
                    k,v=l.split(' = ',1); hl[i]=k+' = '+', '.join([x.strip() for x in re.split(r'[,、]',v) if x.strip()][-n:]) if ',' in v else k+' = '+'、'.join([x.strip() for x in v.split('、') if x.strip()][-n:])
            hl=[l for l in hl if l.startswith('::') or not l.strip()]
            hl=[re.sub(r'\s*[（(][^）)]*18\.5[^）)]*[）)]','',l) for l in hl]   # 크레온 1세 쿨타임 설명은 4명에 해당 없음
            it['text']=('\n'.join(hl).strip()+'\n\n'+''.join(secs)).strip()
            it['title']=re.sub(r'9',str(n),it['title'],count=1)
    # ---------- cards (programs)
    def cards(repo,file,cat_of,base_url,dirmap):
        s=open(H+repo+'/'+file,encoding='utf-8').read(); d=gdate(repo,file)
        for m in re.finditer(r'<article class="(?:game|card|tool|edu)[^"]*"[^>]*>.*?</article>',s,re.S):
            a=m.group(0)
            h=re.search(r'<h2[^>]*>(.*?)</h2>',a,re.S); title=re.sub(r'<[^>]+>','',h.group(1)).strip() if h else ''
            href=re.search(r'class="(?:play|open|tryit)?[^"]*"[^>]*href="([^"]+)"',a)
            tags=[re.sub(r'<[^>]+>','',t).strip() for t in re.findall(r'<span[^>]*>(.*?)</span>',re.search(r'<div class="tags">(.*?)</div>',a,re.S).group(1),re.S)] if re.search(r'<div class="tags">',a) else []
            tags=[t for t in tags if t and '계정' not in t]
            dm=re.search(r'<div class="desc">(.*?)</div>\s*(?:<div class="acts"|</div>)',a,re.S)
            if not dm: dm=re.search(r'<div class="desc">(.*?)</div>',a,re.S)
            if not dm: continue
            raw=dm.group(1); intro=re.sub(r'<[^>]+>','',raw.split('<ul')[0]).strip()
            bl=[re.sub(r'<[^>]+>','',x).strip() for x in re.findall(r'<li>(.*?)</li>',raw,re.S)]
            txt=intro+('\n'+'\n'.join('- '+b for b in bl) if bl else '')
            if tags: txt+='\n태그: '+', '.join(tags)
            slug=dirmap(title,a)
            if not slug: continue
            add('%s/%s/card'%(repo,slug) if repo!='games' else 'game/%s/card'%slug, cat_of(title), re.sub(r'\s+',' ',title), (BASE+'/seumarena/site/' if slug=='seumarena' else base_url+slug+'/'), txt, d)
    import html
    def gslug(title,a):
        m=re.search(r'href="([^"]+)"',a); h=m.group(1) if m else ''
        h=re.sub(r'^https://frenchfries777.com','',h); h=re.sub(r'^/?(games/)?','',h).strip('/')
        return h.split('/')[0] if h else None
    cards('games','index.html',lambda t:'게임',BASE+'/games/',gslug)
    def eslug(title,a):
        m=re.search(r'href="([^"]+)"',a); h=m.group(1) if m else ''
        h=re.sub(r'^https://frenchfries777.com','',h); h=re.sub(r'^/?(educations/)?','',h).strip('/'); return h.split('/')[0] or None
    cards('educations','index.html',lambda t:'게임',BASE+'/educations/',eslug)
    def tslug(title,a):
        m=re.search(r'href="([^"]+)"',a); h=m.group(1) if m else ''
        h=re.sub(r'^https://frenchfries777.com','',h); h=re.sub(r'^/?(tools/)?','',h).strip('/'); return h.split('/')[0] or None
    cards('tools','index.html',lambda t:'사이트 안내',BASE+'/tools/',tslug)
    # ---------- pages
    DROP={'prototypes/ironline-web','prototypes/resonance','prototypes/ffscript'}
    def page(repo,path,id_,cat,title,url,cap=3500):
        if not os.path.exists(H+repo+'/'+path): return   # 사이트에서 없어진 페이지는 건너뛰어요
        ti,de,tx=extract(H+repo+'/'+path); body=clean(tx,cap)
        ds=de
        t=(ds+'\n' if ds and ds not in body else '')+body
        if id_ in DROP or len(body)<40 and len(t)<60: return
        add(id_,cat,title or ti,url,t,gdate(repo,path),'en' if id_.startswith('tools/claude-key/') and id_!='tools/claude-key' else 'ko')
    P=[
     ('hub','index.html','site/hub-home','사이트 안내','허브 홈',BASE+'/'),
     ('hub','lounge/index.html','site/lounge','사이트 안내','라운지',BASE+'/lounge/'),
     ('hub','community/index.html','site/community','사이트 안내','커뮤니티',BASE+'/community/'),
     ('hub','settings/index.html','site/settings','사이트 안내','설정',BASE+'/settings/'),
     ('hub','wiki/index.html','site/wiki','사이트 안내','위키 안내',BASE+'/wiki/'),
     ('hub','music/index.html','site/music','사이트 안내','음악 감상실',BASE+'/music/'),
     ('hub','patchnotes/index.html','site/patchnotes','사이트 안내','패치노트 안내',BASE+'/patchnotes/'),
     ('hub','help/index.html','site/help','사이트 안내','도움말',BASE+'/help/'),
     ('hub','log-in/index.html','site/log-in','사이트 안내','로그인과 가입',BASE+'/log-in/'),
     ('games','gallery/index.html','site/gallery','사이트 안내','갤러리',BASE+'/games/gallery/'),
     ('games','install/index.html','site/install','사이트 안내','설치',BASE+'/games/install/'),
     ('games','index.html','site/games','사이트 안내','Games 목록',BASE+'/games/'),
     ('educations','index.html','site/educations','사이트 안내','Educations 목록',BASE+'/educations/'),
     ('educations','make/index.html','educations/make','게임','문제 직접 만들기',BASE+'/educations/make/'),
     ('tools','index.html','site/tools','사이트 안내','Tools 목록',BASE+'/tools/'),
     ('tools','patchnotes/index.html','site/tools-patchnotes','사이트 안내','Tools 패치노트 안내',BASE+'/tools/patchnotes/'),
     ('tools','claude-key/index.html','tools/claude-key','사이트 안내','Claude와 연결하기',BASE+'/tools/claude-key/'),
     ('tools','claude-key/guide/index.html','tools/claude-key/guide','사이트 안내','Claude 연결 안내',BASE+'/tools/claude-key/guide/'),
     ('tools','claude-key/privacy/index.html','tools/claude-key/privacy','사이트 안내','Claude 연결 개인정보 안내',BASE+'/tools/claude-key/privacy/'),
     ('prototypes','site/index.html','site/prototypes','사이트 안내','Prototypes 목록',BASE+'/prototypes/'),
    ]
    for g in ['stickseum','crownenvoy','beaconfall','isleport','vowkeep','tumblecrown','dummyparty','gatecrash']:
        P.append(('games',g+'/index.html','game/'+g,'게임',None,BASE+'/games/'+g+'/'))
    P.append(('games','dummyparty/minigames/index.html','game/dummyparty/minigames','게임','Dummy Party 미니게임 42개',BASE+'/games/dummyparty/minigames/'))
    for e in ['planetsearch','speedcode','timeline','munjang','balance','proverb']:
        P.append(('educations',e+'/index.html','educations/'+e,'게임',None,BASE+'/educations/'+e+'/'))
    for t in ['ai-chat','blocks','code','docs','draw','lab','score','sheet','slides','teach','video']:
        P.append(('tools',t+'/index.html','tools/'+t,'사이트 안내',None,BASE+'/tools/'+t+'/'))
    for pr in ['boxtown','ffscript','ironline-web','kitchendefense','lodestar','resonance']:
        P.append(('prototypes',pr+'/index.html','prototypes/'+pr,'게임' if pr!='ffscript' else '사이트 안내',None,BASE+'/prototypes/'+pr+'/'))
    for repo,path,i,cat,title,url in P:
        page(repo,path,i,cat,title,url)

    def first(id_):
        for x in items:
            if x['id']==id_: return x['text'].split('\n')[0]
        return ''
    def lines(rows): return '\n'.join('- %s (%s): %s'%(t,u,d) for t,u,d in rows)
    T='2026-11-29'
    add('site/structure','사이트 안내','frenchfries777.com 사이트 구조',BASE+'/',
     '위쪽 메뉴: Hub(/), Games(/games/), Educations(/educations/), Tools(/tools/), Wiki(/wiki/), Community(/community/), Lounge(/lounge/), Prototypes(/prototypes/), Settings(/settings/).\n'
     '라운지 안: 패치노트(/patchnotes/), 갤러리(/games/gallery/), 음악(/music/), 프로토타입(/prototypes/), GitHub, AI 체험(/tools/ai-chat/), 도움말(/help/).\n'
     '계정: 로그인과 가입은 /log-in/ 에서 하고, 한 번 로그인하면 게임, 교육 게임, 도구 모두에서 같은 계정을 써요.\n'
     '각 섹션은 같은 이름의 서브도메인으로도 열려요: games., educations., tools., prototypes., wiki., lounge., community., settings. 뒤에 .frenchfries777.com 을 붙여요.',T)
    GAMES=[('stickseum','Stickseum'),('seumarena','SeumArena'),('crownenvoy','Crown Envoy'),('beaconfall','Beaconfall'),('isleport','Isleport'),('vowkeep','Vowkeep'),('tumblecrown','Tumble Crown'),('dummyparty','Dummy Party'),('gatecrash','Gatecrash')]
    add('site/structure/games','사이트 안내','Games 구조',BASE+'/games/',lines([(n,BASE+'/games/'+g+'/' if g!='seumarena' else BASE+'/seumarena/site/',first('game/%s/card'%g)) for g,n in GAMES]),T)
    ED=[('planetsearch','행성 탐사'),('speedcode','SpeedCode'),('timeline','Timeline Battle'),('munjang','문장 수리공'),('balance','평형 설계실'),('proverb','속담 탐정')]
    add('site/structure/educations','사이트 안내','Educations 구조',BASE+'/educations/',lines([(n,BASE+'/educations/'+g+'/',first('educations/%s/card'%g)) for g,n in ED])+'\n- 문제 직접 만들기 ('+BASE+'/educations/make/): '+first('educations/make'),T)
    TL=[('code','Fry Code'),('blocks','Fry Blocks'),('sheet','Fry Sheet'),('docs','Fry Docs'),('slides','Fry Slides'),('lab','Fry Lab'),('draw','Fry Draw'),('score','Fry Score'),('video','Fry Video')]
    add('site/structure/tools','사이트 안내','Tools 구조',BASE+'/tools/',lines([(n,BASE+'/tools/'+g+'/',first('tools/%s/card'%g)) for g,n in TL])+'\n- AI 체험 ('+BASE+'/tools/ai-chat/): Claude에게 사이트 기능과 사용법을 물어봐요.\n- Claude와 연결하기 ('+BASE+'/tools/claude-key/)',T)
    add('site/structure/wiki','사이트 안내','위키 구조',BASE+'/wiki/','위키 주소는 /wiki/#게임이름/글이름 모양이에요. 게임별 묶음: '+', '.join('%s %d개'%(g,n) for g,n in __import__('collections').Counter(p['game'] for p in pages).most_common())+'. 번역본: en, fr, de, es, ja.',T)

    # ---------- 변천사와 버전별 정보 (각 프로그램·사이트의 패치노트. 최신 정보를 맨 위에 표시)
    def hist(id_,cat,name,url,notes,cap=30000):
        notes=[n for n in notes if n.get('date') and n.get('title')]
        if not notes: return
        notes.sort(key=lambda n:n['date'],reverse=True)   # 날짜 최신순 (같은 날이면 파일 순서)
        top=notes[0]; ver=top.get('build') or ''
        out=['[최신] %s%s · %s'%(top['date'],' · '+ver if ver else '',top['title'])]
        out+=['- '+i for i in top.get('items',[])]
        out.append('\n## 최근 변경 (자세히)')
        for n in notes[1:8]:
            out.append('%s%s · %s'%(n['date'],' · '+n['build'] if n.get('build') else '',n['title']))
            out+=['- '+i for i in n.get('items',[])]
        out.append('\n## 전체 변천사 (최신순, 총 %d번)'%len(notes))
        for n in notes: out.append('%s%s · %s'%(n['date'],' · '+n['build'] if n.get('build') else '',n['title']))
        tx='\n'.join(out)
        while len(tx)>cap: tx=tx[:tx.rfind('\n')]
        add(id_,cat,name+' 변천사와 버전별 정보 (최신: '+(ver or top['date'])+')',url,tx,top['date'])
    def jnotes(path):
        try: return json.load(open(H+path,encoding='utf-8')).get('notes',[])
        except Exception: return []
    for g,n,path in [('stickseum','Stickseum','games/stickseum/patchnotes.json'),('crownenvoy','Crown Envoy','games/crownenvoy/patchnotes.json'),('beaconfall','Beaconfall','games/beaconfall/patchnotes.json'),('isleport','Isleport','games/isleport/patchnotes.json'),('vowkeep','Vowkeep','games/vowkeep/patchnotes.json'),('gatecrash','Gatecrash','games/gatecrash/play/patchnotes.json')]:
        hist('history/game/'+g,'게임',n,BASE+'/patchnotes/#'+g,jnotes(path))
    try:
        t=open(H+'games/dummyparty/play/index.html',encoding='utf-8').read(); cur=None; dn=[]
        for m in re.finditer(r'<b>([^<]+)</b>\s*<ul>(.*?)</ul>',t[t.find('<template id="patchnotes">'):],re.S):
            a=m.group(1).split(' · ')
            if len(a)<3 or not re.match(r'\d{4}-\d\d-\d\d',a[0]): continue
            bi=next((x for x in a[1:3] if re.match(r'b\d+',x)),'')
            dn.append({'date':a[0],'build':bi,'title':a[-1],'items':[re.sub(r'<[^>]+>','',i).strip() for i in re.findall(r'<li>(.*?)</li>',m.group(2),re.S)]})
        hist('history/game/dummyparty','게임','Dummy Party',BASE+'/patchnotes/#dummyparty',dn)
    except Exception: pass
    hist('history/site/games','사이트 안내','Games 사이트',BASE+'/games/',jnotes('games/patchnotes.json'))
    # 챗 사이트: 패치노트 파일이 없어서 chat 저장소 main 의 최근 변경 기록(커밋 제목)을 변천사로 써요
    try:
        lg=subprocess.run(['git','-C',H+'chat','log','-40','--format=%ad|%s','--date=format:%Y-%m-%d'],capture_output=True,text=True,check=True).stdout.splitlines()
        cn=[{'date':a.split('|',1)[0],'title':re.sub(r'\s*\(#\d+\)\s*$','',a.split('|',1)[1]).strip(),'items':[]} for a in lg if '|' in a]
        cn=[n for n in cn if 'claude.ai' not in n['title']]
        hist('history/site/chat','사이트 안내','챗 사이트',CHAT+'/',cn)
    except Exception: pass
    # 챗 소개: 챗 화면은 자바스크립트로 그려져서, 사이트 안의 챗 위키 글(채팅, 채팅 이모티콘)을 그대로 이어 붙여요
    ct=[extract(H+'chat/index.html')[1]]
    for sl in ('chat','chat-emotes'):
        w=next((q for q in pages if q['game']=='account' and q['slug']==sl),None)
        if w: ct.append('# '+w['title']+'\n'+w['body'])
    add('site/chat','사이트 안내','챗 (chat.frenchfries777.com)',CHAT+'/','\n\n'.join(ct)[:12000],TODAY)
    for t,n in [('site','Tools 사이트'),('python','Fry Code'),('blocks','Fry Blocks'),('sheet','Fry Sheet'),('docs','Fry Docs'),('slides','Fry Slides'),('draw','Fry Draw'),('lab','Fry Lab'),('score','Fry Score'),('video','Fry Video'),('ai','FF777 AI')]:
        hist('history/tools/'+t,'사이트 안내',n,BASE+'/tools/patchnotes/#'+t,jnotes('tools/patchnotes/%s.json'%t))

    return items

BASE='https://frenchfries777.com'
OWN='frenchfries777mc'
CHAT='https://chat.frenchfries777.com'
def clone_all(work):
    for r in ['hub','games','educations','tools','prototypes','chat']:
        d=os.path.join(work,r)
        subprocess.run(['git','clone','-q','--depth','80' if r=='chat' else '1','https://github.com/%s/%s.git'%(OWN,r),d],check=True)
    return work+'/'
def key(x): return (x['id'],x['lang'])
def main():
    check='--check' in sys.argv
    hubfile=None
    here=os.path.dirname(os.path.abspath(__file__))
    work=tempfile.mkdtemp(prefix='hubcontent-')
    global H,TODAY
    H=clone_all(work)
    TODAY=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=9)).strftime('%Y-%m-%d')   # 한국 날짜
    fresh=build()
    target=sys.argv[sys.argv.index('--file')+1] if '--file' in sys.argv else os.path.join(here,'hub-content.json')
    old=json.load(open(target,encoding='utf-8')) if os.path.exists(target) else []
    oldm={key(x):x for x in old}; frm={key(x):x for x in fresh}
    out=[]; added=[]; changed=[]; removed=[]
    for x in old:
        k=key(x)
        if k not in frm: removed.append(k); continue
        f=frm[k]
        if all(x[a]==f[a] for a in ('category','title','url','text')): out.append(x)
        else: out.append(f); changed.append(k)
    for x in fresh:
        if key(x) not in oldm: out.append(x); added.append(key(x))
    print('항목 %d개: 추가 %d, 바뀜 %d, 삭제 %d'%(len(out),len(added),len(changed),len(removed)))
    for n,l in (('추가',added),('바뀜',changed),('삭제',removed)):
        for k in l[:40]: print(' ',n,k[0],k[1])
        if len(l)>40: print('  ...',n,len(l)-40,'개 더')
    if (added or changed or removed) and not check:
        json.dump(out,open(target,'w',encoding='utf-8'),ensure_ascii=False,indent=1); print('저장:',target)
    elif not (added or changed or removed): print('차이 없음')
if __name__=='__main__': main()
