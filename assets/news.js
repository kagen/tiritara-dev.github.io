/*
 * お知らせ：ヘッダーのボタンを押すと、カードの束が回りながら上から出てくる。
 * 2件以上あるときは名刺をめくるように、前のカードが傾いて横へ飛び、束の後ろへ回る。
 * 矢印ボタン・ドット・左右スワイプ・キーボードの ← → で切り替え、Esc か背景で閉じる。
 */
(function () {
  var pop = document.getElementById('news-pop');
  var btn = document.querySelector('.nav-news');
  if (!pop || !btn) return;

  var stack = pop.querySelector('.news-stack');
  var cards = Array.prototype.slice.call(stack.querySelectorAll('.news-card'));
  var dots = Array.prototype.slice.call(pop.querySelectorAll('.news-dot'));
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var current = 0;
  var busy = false;
  var closeTimer = null;
  var SEEN_KEY = 'tiritara-news-seen';

  // 最新のお知らせを見たら、ボタンの件数の印を消す
  function markSeen() {
    try { localStorage.setItem(SEEN_KEY, btn.getAttribute('data-latest')); } catch (e) { /* 保存できない環境では何もしない */ }
    btn.classList.add('is-seen');
  }
  try {
    if (localStorage.getItem(SEEN_KEY) === btn.getAttribute('data-latest')) btn.classList.add('is-seen');
  } catch (e) { /* 同上 */ }

  // 束の中の位置（0 = いちばん手前）に合わせて重ね方を決める
  function layout() {
    var n = cards.length;
    cards.forEach(function (card, i) {
      var pos = (i - current + n) % n;
      card.style.setProperty('--pos', pos);
      card.style.zIndex = String(n - pos);
      card.classList.toggle('is-front', pos === 0);
      card.setAttribute('aria-hidden', pos === 0 ? 'false' : 'true');
      card.inert = pos !== 0;
    });
    dots.forEach(function (d, i) { d.classList.toggle('is-active', i === current); });
  }

  // 名刺のようにすべてのカードを同じ高さ（いちばん高いカード）にそろえる
  function size() {
    cards.forEach(function (c) { c.style.height = ''; });
    var h = 0;
    cards.forEach(function (c) { h = Math.max(h, c.offsetHeight); });
    cards.forEach(function (c) { c.style.height = h + 'px'; });
    stack.style.height = h + 'px';
  }

  function go(to, dir) {
    var n = cards.length;
    if (n < 2 || busy) return;
    to = (to + n) % n;
    if (to === current) return;
    dir = dir || (to > current ? 1 : -1);
    var leaving = cards[current];
    current = to;
    if (reduce.matches) { layout(); return; }
    busy = true;
    if (dir > 0) {
      // 手前のカードが傾いて横へ飛び、後ろへ回る
      leaving.classList.add('is-leaving');
      setTimeout(function () { layout(); }, 220);
      setTimeout(function () { leaving.classList.remove('is-leaving'); busy = false; }, 560);
    } else {
      // 戻るときは、後ろのカードが横から回り込んで手前に来る
      var coming = cards[current];
      coming.classList.add('is-coming');
      layout();
      setTimeout(function () { coming.classList.remove('is-coming'); busy = false; }, 560);
    }
  }

  function open() {
    clearTimeout(closeTimer);
    pop.hidden = false;
    pop.classList.remove('is-closing');
    size();
    layout();
    // 次のフレームで開くクラスを付け、入場のアニメーションを走らせる
    requestAnimationFrame(function () {
      pop.classList.add('is-open');
      cards.forEach(function (c) { c.classList.remove('is-dealing'); void c.offsetWidth; c.classList.add('is-dealing'); });
    });
    btn.setAttribute('aria-expanded', 'true');
    document.documentElement.classList.add('news-locked');
    markSeen();
    var first = pop.querySelector('.news-close');
    if (first) first.focus({ preventScroll: true });
  }

  function close() {
    pop.classList.remove('is-open');
    pop.classList.add('is-closing');
    btn.setAttribute('aria-expanded', 'false');
    document.documentElement.classList.remove('news-locked');
    closeTimer = setTimeout(function () {
      pop.hidden = true;
      pop.classList.remove('is-closing');
      cards.forEach(function (c) { c.classList.remove('is-dealing'); });
    }, reduce.matches ? 0 : 260);
    btn.focus({ preventScroll: true });
  }

  btn.setAttribute('aria-expanded', 'false');
  btn.addEventListener('click', function () { if (pop.hidden) open(); else close(); });
  pop.addEventListener('click', function (ev) {
    if (ev.target.closest('[data-news-close]')) close();
  });
  var prev = pop.querySelector('.news-prev');
  var next = pop.querySelector('.news-next');
  if (prev) prev.addEventListener('click', function () { go(current - 1, -1); });
  if (next) next.addEventListener('click', function () { go(current + 1, 1); });
  dots.forEach(function (d, i) { d.addEventListener('click', function () { go(i); }); });
  // 手前のカードをタップしても次へ（リンクやボタンは除く）
  stack.addEventListener('click', function (ev) {
    if (ev.target.closest('a, button')) return;
    if (ev.target.closest('.news-card.is-front')) go(current + 1, 1);
  });

  document.addEventListener('keydown', function (ev) {
    if (pop.hidden) return;
    if (ev.key === 'Escape') close();
    else if (ev.key === 'ArrowRight') go(current + 1, 1);
    else if (ev.key === 'ArrowLeft') go(current - 1, -1);
  });

  // 左右のスワイプで切り替え
  var sx = null, sy = null;
  stack.addEventListener('touchstart', function (ev) {
    sx = ev.touches[0].clientX; sy = ev.touches[0].clientY;
  }, { passive: true });
  stack.addEventListener('touchend', function (ev) {
    if (sx === null) return;
    var dx = ev.changedTouches[0].clientX - sx, dy = ev.changedTouches[0].clientY - sy;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(current + (dx < 0 ? 1 : -1), dx < 0 ? 1 : -1);
    sx = sy = null;
  });

  window.addEventListener('resize', function () { if (!pop.hidden) { size(); layout(); } });
})();
