// お問い合わせフォーム。送信先は workers/contact（Cloudflare Workers）
(() => {
  const form = document.querySelector('[data-contact-form]');
  if (!form) return;
  const local = ['localhost', '127.0.0.1'].includes(location.hostname);
  // 手元の確認では、Cloudflare が公開しているテスト用のキーと、手元の受付を使う
  const endpoint = local ? 'http://localhost:8787/inquiry' : form.action;
  const sitekey = local ? '1x00000000000000000000AA' : form.dataset.sitekey;
  const status = form.querySelector('.form-status');
  const button = form.querySelector('button[type="submit"]');
  const done = document.querySelector('.form-done');
  const names = { company: '会社名', name: 'お名前', email: 'メールアドレス', pcs: 'PCの台数', message: 'ご相談内容' };
  let widget = null;
  let loading = false;

  // メールアドレスは、入力が止まったとき・欄を離れたときに確かめる
  const email = form.elements.email;
  const hint = form.querySelector('.field-error');
  const half = (v) => v.normalize('NFKC').replace(/[ー−‐‑–—―]/g, '-').trim();
  const checkEmail = () => {
    const v = half(email.value);
    const bad = v && !/^[^\s@<>,;:"()]+@[^\s@<>,;:"()]+\.[^\s@<>,;:"()]+$/.test(v);
    const text = bad ? (v.includes('@') ? 'メールアドレスの形が正しくないようです。例：name@example.co.jp' : 'メールアドレスに「@」が入っていません。') : '';
    email.setCustomValidity(text);
    hint.textContent = text;
    email.setAttribute('aria-invalid', String(Boolean(text)));
  };
  let timer = 0;
  email.addEventListener('input', () => {
    clearTimeout(timer);
    if (hint.textContent) checkEmail();
    else { email.setCustomValidity(''); timer = setTimeout(checkEmail, 800); }
  });
  email.addEventListener('blur', () => {
    clearTimeout(timer);
    if (email.value !== half(email.value)) email.value = half(email.value);
    checkEmail();
  });

  const say = (text) => { status.textContent = text; };

  // フォームが近づくまで、確認用のスクリプトは読み込まない
  const load = () => {
    if (loading) return;
    loading = true;
    window.onContactTurnstile = () => {
      widget = window.turnstile.render(form.querySelector('.form-check'), {
        sitekey, language: 'ja', size: 'flexible',
        theme: matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark',
      });
    };
    const s = document.createElement('script');
    s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=onContactTurnstile';
    s.async = true;
    s.onerror = () => { loading = false; say('送信の確認を読み込めませんでした。下のメールアドレスへご連絡ください。'); };
    document.head.append(s);
  };
  new IntersectionObserver((en, ob) => { if (en.some((x) => x.isIntersecting)) { ob.disconnect(); load(); } }, { rootMargin: '600px' }).observe(form);
  form.addEventListener('focusin', load);

  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    if (button.disabled) return;
    const token = widget !== null ? window.turnstile.getResponse(widget) : '';
    if (!token) { load(); say('送信前の確認が終わっていません。少し待ってから、もう一度押してください。'); return; }
    const data = Object.fromEntries(new FormData(form));
    data.email = half(data.email);
    delete data['cf-turnstile-response'];
    button.disabled = true;
    say('送信しています…');
    let reset = true;
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...data, product: form.dataset.product, token }),
      });
      const out = await res.json().catch(() => ({}));
      if (res.ok && out.ok) {
        reset = false;
        form.hidden = true;
        done.hidden = false;
        done.focus();
        return;
      }
      if (out.error === 'invalid') {
        const bad = (out.fields || []).filter((k) => names[k]);
        say(`${bad.map((k) => names[k]).join('・') || '入力内容'}をご確認ください。`);
        if (bad[0]) form.elements[bad[0]].focus();
      } else if (out.error === 'too_many') say('続けて送信されています。1分ほど待ってから、もう一度お試しください。');
      else if (out.error === 'turnstile') say('送信の確認に失敗しました。もう一度お試しください。');
      else say('送信できませんでした。お手数ですが、下のメールアドレスへご連絡ください。');
    } catch {
      say('通信できませんでした。電波の状態を確認して、もう一度お試しください。');
    } finally {
      button.disabled = false;
      if (reset && widget !== null) window.turnstile.reset(widget);
    }
  });
})();
