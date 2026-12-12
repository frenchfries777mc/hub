/* 패치노트 구독: 즐겨찾기(☆)한 게임에 새 패치노트가 올라오면 허브 첫 화면 위쪽 ★ 버튼에 알려 줘요.
   - 즐겨찾기는 허브 첫 화면 Games 카드의 ☆ 버튼으로 해요. 즐겨찾기한 게임만 알려 주고, 다른 게임은 알리지 않아요.
   - 즐겨찾기(ff.games.fav)와 게임별로 마지막에 본 패치노트(ff.pn.seen: 날짜 + 빌드 번호)는 이 브라우저(localStorage)에 저장돼요.
   - 패치노트 목록은 games/ff-lang.js 의 FF_REG / FF_REG_NOTES 에서 읽어요 (패치노트 페이지와 같은 곳).
   - 이메일이나 푸시 알림은 보내지 않아요.
   넣는 법: 허브 첫 화면은 그냥 불러오고(defer), 패치노트 페이지는 data-mode="mark" 를 붙여 불러와요 (연 게임을 읽음으로 표시). */
(function(){
  'use strict';
  if(window.FFPnSub) return;
  var d=document, me=d.currentScript, MODE=(me&&me.getAttribute('data-mode'))||'hub';
  var FK='ff.games.fav', SK='ff.pn.seen';
  function rd(k){ try{ var v=JSON.parse(localStorage.getItem(k)||'{}'); return (v&&typeof v==='object')?v:{}; }catch(e){ return {}; } }
  function wr(k,v){ try{ localStorage.setItem(k,JSON.stringify(v)); }catch(e){} }
  function T(s){ try{ return window.SI18N?SI18N.T(s):s; }catch(e){ return s; } }
  function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g,function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function reg(){ var m={}; (window.FF_REG||[]).forEach(function(e){ if(e&&e.id&&e.id!=='hub') m[e.id]=e; }); return m; }
  function num(b){ var m=/(\d+)/.exec(String(b==null?'':b)); return m?+m[1]:0; }
  function key(n){ return {d:String(n.date||''), n:num(n.build)}; }
  function newer(a,b){ return a.d>b.d||(a.d===b.d&&a.n>b.n); }
  function latest(l){ var b=null; l.forEach(function(n){ var k=key(n); if(!b||newer(k,b)) b=k; }); return b; }

  var cache={}, LAT={};
  function notes(id){
    if(cache[id]) return cache[id];
    var e=reg()[id]; if(!e||typeof window.FF_REG_NOTES!=='function') return Promise.resolve([]);
    return (cache[id]=Promise.resolve().then(function(){ return FF_REG_NOTES(e); }).then(function(l){
      l=Array.isArray(l)?l:((l&&l.notes)||[]); l=l.filter(function(n){ return n&&n.date; });
      var lt=latest(l); if(lt) LAT[id]=lt; return l;
    }).catch(function(){ delete cache[id]; return []; }));
  }
  function favs(){ var f=rd(FK), R=reg(); return Object.keys(f).filter(function(k){ return f[k]&&R[k]; }); }
  function isFav(id){ return !!rd(FK)[id]; }
  function setSeen(id,k){ if(!k) return; var s=rd(SK); s[id]={d:k.d,n:k.n}; wr(SK,s); }
  function markSeen(id){ if(LAT[id]){ setSeen(id,LAT[id]); return Promise.resolve(); } return notes(id).then(function(){ setSeen(id,LAT[id]); }); }
  /* 즐겨찾기한 순간까지 나온 패치노트는 본 것으로 쳐요. 그 뒤에 올라온 것만 알려 줘요. */
  function toggle(id){
    var f=rd(FK), s=rd(SK);
    if(f[id]){ delete f[id]; delete s[id]; wr(FK,f); wr(SK,s); fire(); return Promise.resolve(false); }
    f[id]=1; wr(FK,f); return markSeen(id).then(function(){ fire(); return true; });
  }
  function unseen(){
    var ids=favs();
    return Promise.all(ids.map(function(id){ return notes(id).then(function(l){
      var s=rd(SK)[id];
      if(!s||typeof s.d!=='string'){ if(LAT[id]) setSeen(id,LAT[id]); return []; }
      return l.filter(function(n){ return newer(key(n),s); }).map(function(n,i){ return {id:id,n:n,i:i}; });
    }); })).then(function(a){ return [].concat.apply([],a).sort(function(x,y){ var kx=key(x.n), ky=key(y.n); return newer(kx,ky)?-1:newer(ky,kx)?1:0; }); });
  }
  var subs=[]; function fire(){ subs.forEach(function(f){ try{ f(); }catch(e){} }); }
  window.addEventListener('storage',function(e){ if(e.key===FK||e.key===SK) fire(); });
  window.FFPnSub={favs:favs, isFav:isFav, toggle:toggle, unseen:unseen, markSeen:markSeen, onChange:function(f){ subs.push(f); }};

  function whenReg(cb,tries){ if(window.FF_REG&&window.FF_REG.length&&typeof window.FF_REG_NOTES==='function') return cb(); if((tries||0)>25) return; setTimeout(function(){ whenReg(cb,(tries||0)+1); },200); }

  /* 패치노트 페이지: 연 게임(주소 #게임)이나, 전체를 열었으면 즐겨찾기한 게임 모두를 읽음으로 표시해요 */
  if(MODE==='mark'){
    whenReg(function(){ var h=(location.hash||'').slice(1), f=favs(); (h&&h!=='all'?f.filter(function(id){ return id===h; }):f).forEach(markSeen); });
    return;
  }

  function css(){
    if(d.getElementById('pnsCss')) return;
    var st=d.createElement('style'); st.id='pnsCss';
    st.textContent='.gc .art .pns-star{position:absolute;right:10px;top:10px;z-index:3;width:34px;height:34px;border-radius:50%;border:1px solid rgba(255,255,255,.18);background:rgba(0,0,0,.55);color:#ffffff;font-size:18px;line-height:1;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0}'+
      '.gc .art .pns-star:hover{border-color:var(--fry,#ffd54a)}.gc .art .pns-star.on{color:var(--fry,#ffd54a);border-color:var(--fry,#ffd54a)}'+
      '.pns-btn{position:relative;color:var(--fry,#ffd54a)!important;font-size:17px!important}.pns-btn b{position:absolute;right:-5px;top:-5px;min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:#ff4d4d;color:#ffffff;font-size:11px;line-height:18px;font-weight:700;text-align:center;font-family:system-ui,sans-serif}'+
      '.pns-pop{position:fixed;z-index:9999;width:min(340px,92vw);max-height:60vh;overflow:auto;background:var(--panel,#0d0d0d);color:var(--text,#ffffff);border:1px solid var(--line,#262626);border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,.5);padding:12px;font-size:14px;line-height:1.5;text-align:left}'+
      '.pns-pop h4{margin:0 0 8px;font-size:14px;font-weight:700}.pns-pop a.it{display:block;padding:9px 10px;border-radius:10px;border:1px solid var(--line,#262626);margin-bottom:6px}.pns-pop a.it:hover{border-color:var(--fry,#ffd54a)}'+
      '.pns-pop .m{display:block;font-size:12px;color:var(--dim,#9a9a9a)}.pns-pop .m b{color:var(--fry,#ffd54a);font-weight:700}.pns-pop .e{margin:4px 0 8px;color:var(--dim,#9a9a9a)}'+
      '.pns-pop .f{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:6px;font-size:13px}.pns-pop .f button{font:inherit;background:none;border:1px solid var(--line,#262626);color:inherit;border-radius:8px;padding:5px 10px;cursor:pointer}.pns-pop .f a{color:var(--fry,#ffd54a)}';
    d.head.appendChild(st);
  }

  /* Games 카드마다 ☆ 버튼 (패치노트가 있는 게임만) */
  function stars(){
    var R=reg();
    [].forEach.call(d.querySelectorAll('#s01 a.gc'),function(a){
      var m=/\/games\/([a-z0-9-]+)\/?$/.exec(a.getAttribute('href')||''), id=m&&m[1], art=a.querySelector('.art');
      if(!id||!R[id]||!art) return;
      var b=art.querySelector('.pns-star');
      if(!b){ b=d.createElement('button'); b.type='button'; b.className='pns-star'; b.setAttribute('data-id',id); art.appendChild(b);
        b.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggle(id); }); }
      var on=isFav(id), lb=T(on?'즐겨찾기에서 빼기':'즐겨찾기에 추가');
      b.classList.toggle('on',on); b.textContent=on?'★':'☆'; b.setAttribute('aria-pressed',on?'true':'false'); b.setAttribute('aria-label',(R[id].name||id)+' · '+lb); b.title=lb;
    });
  }

  var btn=null, pop=null, items=[], wired=0;
  function closePop(){ if(pop){ pop.remove(); pop=null; if(btn) btn.setAttribute('aria-expanded','false'); } }
  function paintPop(){
    if(!pop) return; var R=reg(), h='<h4>'+esc(T('즐겨찾기한 게임의 새 패치노트'))+'</h4>';
    if(!items.length) h+='<p class="e">'+esc(T('새 패치노트가 없어요.'))+'</p>';
    items.slice(0,20).forEach(function(x){
      var t=(window.SI18N&&SI18N.pick)?SI18N.pick(x.n):x.n, title=(t&&t.title)||x.n.title||'';
      h+='<a class="it" href="/patchnotes/#'+esc(x.id)+'" data-id="'+esc(x.id)+'"><span class="m"><b>'+esc((R[x.id]&&R[x.id].name)||x.id)+'</b> · '+esc(x.n.date)+(x.n.build?' · '+esc(x.n.build):'')+'</span>'+esc(title)+'</a>';
    });
    h+='<div class="f">'+(items.length?'<button type="button" class="ra">'+esc(T('모두 읽음'))+'</button>':'<span></span>')+'<a href="/patchnotes/">'+esc(T('패치노트 전체 보기 →'))+'</a></div>';
    pop.innerHTML=h;
    [].forEach.call(pop.querySelectorAll('a.it'),function(a){ a.addEventListener('click',function(){ setSeen(a.getAttribute('data-id'),LAT[a.getAttribute('data-id')]); }); });
    var ra=pop.querySelector('.ra'); if(ra) ra.onclick=function(){ favs().forEach(function(id){ setSeen(id,LAT[id]); }); fire(); };
  }
  function place(){ if(!pop||!btn) return; var r=btn.getBoundingClientRect(); pop.style.top=Math.round(r.bottom+8)+'px'; pop.style.right=Math.max(8,Math.round(window.innerWidth-r.right))+'px'; }
  function openPop(){ pop=d.createElement('div'); pop.className='pns-pop'; pop.setAttribute('role','dialog'); pop.setAttribute('aria-label',T('즐겨찾기한 게임의 새 패치노트')); d.body.appendChild(pop); btn.setAttribute('aria-expanded','true'); place(); paintPop(); }
  function button(){
    var top=d.getElementById('ffTop'); if(!top) return;
    if(btn&&!d.body.contains(btn)){ closePop(); btn=null; }   /* 위쪽 줄이 다시 그려졌으면 버튼을 새로 붙여요 */
    if(!btn){
      btn=d.createElement('button'); btn.type='button'; btn.className='srx-btn pns-btn'; btn.setAttribute('aria-haspopup','dialog'); btn.setAttribute('aria-expanded','false');
      var s=d.getElementById('srxBtn'); if(s&&s.parentNode===top) top.insertBefore(btn,s.nextSibling); else top.insertBefore(btn,top.firstChild);
      btn.addEventListener('click',function(e){ e.stopPropagation(); if(pop) closePop(); else openPop(); });
    }
    if(!wired){ wired=1;
      d.addEventListener('click',function(e){ if(pop&&!pop.contains(e.target)&&btn&&!btn.contains(e.target)) closePop(); });
      d.addEventListener('keydown',function(e){ if(e.key==='Escape'&&pop){ closePop(); if(btn) btn.focus(); } });
      window.addEventListener('resize',place); window.addEventListener('scroll',place,{passive:true});
    }
    var lb=T('즐겨찾기한 게임의 새 패치노트');
    btn.hidden=!favs().length; btn.innerHTML='★'+(items.length?'<b>'+(items.length>9?'9+':items.length)+'</b>':'');
    btn.setAttribute('aria-label',lb+(items.length?' ('+items.length+')':'')); btn.title=lb;
    if(btn.hidden) closePop();
  }
  function refresh(){ stars(); unseen().then(function(l){ items=l; button(); paintPop(); }); button(); }
  function start(){ whenReg(function(){ css(); FFPnSub.onChange(refresh); refresh(); }); }
  if(d.readyState==='loading') d.addEventListener('DOMContentLoaded',start); else start();
})();
