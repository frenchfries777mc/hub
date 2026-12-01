/* 첫 방문 소개 영상: 홈에 처음 들어오면 전체 화면으로 한 번만 보여요.
   - 건너뛰기(Skip)나 영상 끝에서 기억해서 다음부터는 나오지 않아요.
   - 브라우저가 소리 자동 재생을 막으면 무음으로 시작하고 「소리 켜기」 단추를 크게 보여요.
   - 영상이 안 불러와져도 그냥 닫혀서 사이트 사용에는 영향이 없어요. */
(function () {
  var KEY = 'ffIntroSeen';
  try { if (localStorage.getItem(KEY) === '1') return; } catch (e) {}
  try { if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return; } catch (e) {}
  var body = document.body || document.documentElement;
  var root = document.documentElement;
  var ko = /^ko/i.test(navigator.language || '');
  var prevOverflow = root.style.overflow;

  var ov = document.createElement('div');
  ov.id = 'ffIntro';
  ov.setAttribute('role', 'dialog');
  ov.setAttribute('aria-label', ko ? 'Taloric 소개 영상' : 'Taloric intro video');
  ov.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:#000;opacity:1;transition:opacity .4s';

  var v = document.createElement('video');
  v.src = '/intro/taloric-promo.mp4';
  v.setAttribute('playsinline', '');
  v.playsInline = true;
  v.preload = 'auto';
  v.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#000';
  ov.appendChild(v);

  var skip = document.createElement('button');
  skip.type = 'button';
  skip.textContent = 'Skip';
  skip.setAttribute('aria-label', ko ? '건너뛰기' : 'Skip');
  skip.style.cssText = 'position:absolute;top:max(16px,env(safe-area-inset-top));right:max(16px,env(safe-area-inset-right));height:44px;min-width:84px;padding:0 22px;border-radius:999px;border:1px solid rgba(255,255,255,.55);background:rgba(0,0,0,.55);color:#fff;font:600 16px/1 system-ui,-apple-system,"Noto Sans KR",sans-serif;cursor:pointer;z-index:2';
  ov.appendChild(skip);

  var snd = document.createElement('button');
  snd.type = 'button';
  snd.textContent = (ko ? '🔊 소리 켜기' : '🔊 Sound on');
  snd.style.cssText = 'display:none;position:absolute;left:50%;bottom:max(36px,env(safe-area-inset-bottom));transform:translateX(-50%);height:60px;padding:0 36px;border-radius:999px;border:0;background:#b5e61d;color:#000;font:700 20px/1 system-ui,-apple-system,"Noto Sans KR",sans-serif;cursor:pointer;z-index:2;box-shadow:0 8px 30px rgba(0,0,0,.5)';
  ov.appendChild(snd);

  var closed = false;
  function close(remember) {
    if (closed) return;
    closed = true;
    if (remember) { try { localStorage.setItem(KEY, '1'); } catch (e) {} }
    document.removeEventListener('keydown', onKey, true);
    try { v.pause(); } catch (e) {}
    ov.style.opacity = '0';
    root.style.overflow = prevOverflow;
    setTimeout(function () { if (ov.parentNode) ov.parentNode.removeChild(ov); v.removeAttribute('src'); try { v.load(); } catch (e) {} }, 450);
  }
  function onKey(e) { if (e.key === 'Escape') { e.preventDefault(); close(true); } }
  function unmute() {
    v.muted = false;
    v.volume = 1;
    snd.style.display = 'none';
    var p = v.play();
    if (p && p.catch) p.catch(function () {});
  }

  skip.addEventListener('click', function (e) { e.stopPropagation(); close(true); });
  snd.addEventListener('click', function (e) { e.stopPropagation(); unmute(); });
  ov.addEventListener('pointerdown', function (e) { if (e.target === skip || e.target === snd) return; if (v.muted || v.paused) unmute(); });
  v.addEventListener('ended', function () { close(true); });
  v.addEventListener('error', function () { close(false); });
  document.addEventListener('keydown', onKey, true);

  root.style.overflow = 'hidden';
  body.insertBefore(ov, body.firstChild);
  try { skip.focus({ preventScroll: true }); } catch (e) {}

  /* 소리 켠 채로 먼저 시도하고, 브라우저가 막으면 무음으로 시작 + 소리 켜기 단추 */
  v.muted = false;
  var p = v.play();
  if (p && p.catch) {
    p.catch(function () {
      v.muted = true;
      snd.style.display = 'block';
      var q = v.play();
      if (q && q.catch) q.catch(function () { /* 무음 자동 재생도 막힌 경우: 단추를 누르면 재생돼요 */ });
    });
  }
})();
