#!/usr/bin/env python3
"""data/projects.json と data/store.json から静的ページを生成する。

生成先: index.html, apps/<slug>/index.html, web/<slug>/index.html
ほかの言語: data/i18n/<言語>.json があれば、同じページを <言語>/ の下にも作る（訳がない文は日本語のまま出し、警告する）
使い方: python3 tools/build.py
ストアの掲載内容を更新したいときは先に tools/fetch_store_data.py を実行する。
"""
import hashlib
import json
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from html import escape, unescape
from urllib.parse import quote, unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://tiritara-dev.github.io/"
CONTACT = "tiritara.dev@gmail.com"
CONTACT_API = "https://tiritara-contact.thetruthofyi.workers.dev/inquiry"
TURNSTILE_SITEKEY = "0x4AAAAAAG_Zg2VDtwnVv6k0"
PLAY_DEV = "https://play.google.com/store/apps/dev?id=5924475083153244319"
IOS_DEV = "https://apps.apple.com/jp/developer/id6800308304"
PRIVACY_ANDROID = "https://kagen.github.io/tiritara-privacy/"
PRIVACY_IOS = "https://kagen.github.io/tiritara-privacy/ios.html"
GITHUB = "https://github.com/kagen"
X_URL = "https://x.com/tiritara_dev"
X_HANDLE = "@tiritara_dev"
ICON_X = '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M18.9 2H22l-6.8 7.8L23 22h-6.2l-4.8-6.3L6.4 22H3.3l7.3-8.3L1 2h6.3l4.4 5.8L18.9 2zm-1.1 18.2h1.7L6.3 3.7H4.5l13.3 16.5z"/></svg>'
NEWS = []   # data/news.json（main で読み込む）
STORE = {}  # data/store.json（main で読み込む）
LANG = "ja"   # いま作っているページの言語（main で切り替える）
I18N = {}     # data/i18n/*.json（言語ごと。main で読み込む）
MISSING = {}  # 訳が見つからなかった文（言語ごと）
WEB = {}    # data/projects.json の web（slug ごと。main で読み込む）
ICON_BELL = '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>'
GA_ID = "G-RM99KGWLQQ"  # Google アナリティクス（tiritara.dev プロパティ）


def asset_version(path):
    """CSS・JS の URL に付けるバージョン。内容が変わると変わるので、古いキャッシュが使われない。"""
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]

# Google の案内どおり、各ページの <head> の直後に置く
GA_TAG = f"""<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());

  gtag('config', '{GA_ID}');
</script>"""

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800'
    '&family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">'
)

ICON_ANDROID = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M4 18a8 8 0 0 1 16 0zM8 14.2a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0-2.2 0zM13.8 14.2a1.1 1.1 0 1 0 2.2 0a1.1 1.1 0 1 0-2.2 0z"/>'
    '<path d="M7.6 10.4 5.8 7.4M16.4 10.4l1.8-3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
)
ICON_APPLE = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M16.37 12.76c-.02-2.3 1.88-3.4 1.96-3.46-1.07-1.56-2.73-1.78-3.32-1.8-1.41-.14-2.76.83-3.48.83-.72 0-1.82-.81-3-.79-1.54.02-2.96.9-3.76 2.28-1.6 2.78-.41 6.9 1.15 9.16.76 1.1 1.67 2.34 2.86 2.3 1.15-.05 1.58-.74 2.97-.74 1.38 0 1.77.74 2.98.72 1.23-.02 2.01-1.12 2.76-2.23.87-1.28 1.23-2.52 1.25-2.58-.03-.01-2.4-.92-2.42-3.65zM14.1 6.01c.63-.77 1.06-1.83.94-2.89-.91.04-2.01.61-2.66 1.37-.58.67-1.1 1.76-.96 2.8 1.01.08 2.05-.52 2.68-1.28z"/></svg>'
)
ICON_PLAY = (
    '<svg viewBox="0 0 24 24" aria-hidden="true">'
    '<path fill="#00d7fe" d="M3.6 1.8 13.5 12l-9.9 10.2c-.36-.2-.6-.6-.6-1.07V2.87c0-.47.24-.87.6-1.07z"/>'
    '<path fill="#ffce00" d="M17.1 8.4 20.4 10.3c.95.55.95 1.85 0 2.4l-3.3 1.9-3.6-2.6z"/>'
    '<path fill="#ff3a44" d="M13.5 12 3.6 22.2c.36.2.83.22 1.24-.02L17.1 14.6z"/>'
    '<path fill="#00f076" d="M3.6 1.8 13.5 12l3.6-3.6L4.84 1.82c-.41-.24-.88-.22-1.24-.02z"/>'
    '</svg>'
)
ICON_GLOBE = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/></svg>'
)


def e(s):
    return escape(str(s), quote=True)


JA_CHARS = re.compile("[ぁ-んァ-ヶ一-龠々]")


def tr(text):
    """日本語の文を、いまの言語に訳す。完全一致 → patterns の順に探し、なければそのまま返す。"""
    t = re.sub(r"\s+", " ", text).strip()
    if not JA_CHARS.search(t):
        return text
    for section in I18N[LANG]["text"].values():
        if t in section:
            return section[t]
    for pattern, out in I18N[LANG]["patterns"]:
        m = re.match(pattern, t)
        if m:
            return re.sub(r"\{(\d)\}", lambda g: tr(m.group(int(g.group(1)))), out)
    MISSING.setdefault(LANG, {}).setdefault(t, None)
    return text


def tr_json(v):
    if isinstance(v, dict):
        return {k: tr_json(x) for k, x in v.items()}
    if isinstance(v, list):
        return [tr_json(x) for x in v]
    return tr(v) if isinstance(v, str) else v


def localize_tag(tag):
    """タグの中の、文章の属性を訳し、1つ深い階層に置く分だけ画像などのパスを直す。"""
    def text_attr(m):
        return f'{m.group(1)}="{e(tr(unescape(m.group(2))))}"'

    def link_attr(m):
        name, url = m.group(1), m.group(2)
        if re.match(r"(\.\./)*(assets/|tiritara_logo)", url):
            url = "../" + url
        url = url.replace("https://apps.apple.com/jp/", "https://apps.apple.com/")
        url = re.sub(r"(mailto:[^?]+\?subject=)(.+)", lambda s: s.group(1) + quote(tr(re.sub(r" について$", "", unquote(s.group(2))))), url)
        return f'{name}="{url}"'

    if ' translate="no"' in tag:
        return tag
    tag = re.sub(r'\b(alt|aria-label|content|data-title|title)="([^"]*)"', text_attr, tag)
    return tag if " hreflang=" in tag else re.sub(r'\b(href|src|srcset)="([^"]*)"', link_attr, tag)


def localize(html):
    """できあがった日本語のページを、いまの言語のページにする。translate="no" の要素の文は訳さない。"""
    html = re.sub(r"<!--ja-only-->.*?<!--/ja-only-->", "", html, flags=re.S)
    out, last = [], ""
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            out.append(localize_tag(part))
            last = part
        elif last.startswith("<script"):
            out.append(json.dumps(tr_json(json.loads(part)), ensure_ascii=False) if "ld+json" in last else part)
        elif 'translate="no"' in last or not JA_CHARS.search(part):
            out.append(part)
        else:
            head, tail = re.match(r"\s*", part).group(), re.search(r"\s*$", part).group()
            out.append(head + escape(tr(unescape(part)), quote=False) + tail)
    return "".join(out)


def write_page(path, html):
    """path はサイトの先頭からの場所（例: apps/dazen/index.html）。"""
    if LANG != "ja":
        path, html = f"{LANG}/{path}", localize(html)
    out = ROOT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


def lang_url(lang, canonical):
    return SITE + ("" if lang == "ja" else lang + "/") + canonical


def lang_links(canonical, prefix):
    """ヘッダーの言語の切り替えと、検索エンジンに言語違いのページを伝えるタグ。"""
    langs = ["ja", *I18N]
    if len(langs) == 1:
        return "", ""
    root = prefix if LANG == "ja" else prefix + "../"
    labels = {"ja": "日本語", **{l: I18N[l]["label"] for l in I18N}}
    items = "".join(
        f'<a href="{(root + ("" if l == "ja" else l + "/") + canonical) or "./"}" hreflang="{l}" lang="{l}" translate="no"{" aria-current=" + chr(34) + "true" + chr(34) if l == LANG else ""}>{labels[l]}</a>'
        for l in langs
    )
    icon = ICON_GLOBE.replace("<svg", '<svg width="18" height="18"', 1)
    links = f'<details class="lang-menu"><summary aria-label="言語 / Language">{icon}</summary><div class="lang-list">{items}</div></details>'
    alternates = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{lang_url(l, canonical)}">' for l in langs)
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{lang_url("en" if "en" in langs else "ja", canonical)}">'
    return links, alternates


def page(*, title, description, prefix, body, canonical, og_image=None, extra_head="", nav_prefix=None):
    nav_prefix = prefix if nav_prefix is None else nav_prefix
    og = f'<meta property="og:image" content="{e(SITE + og_image)}">' if og_image else ""
    news_button, news_popover = news_ui(prefix)
    lang_nav, alternates = lang_links(canonical, prefix)
    return f"""<!DOCTYPE html>
<html lang="{LANG}">
<head>
{GA_TAG}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="dark light">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(lang_url(LANG, canonical))}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="tiritara.dev">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(lang_url(LANG, canonical))}">
{og}
<meta name="twitter:card" content="summary">
<meta name="twitter:site" content="{X_HANDLE}">
<link rel="icon" href="{prefix}tiritara_logo_t.png">
<link rel="apple-touch-icon" href="{prefix}tiritara_logo_t.png">
{FONTS}
<link rel="stylesheet" href="{prefix}assets/site.css?v={asset_version('assets/site.css')}">
{extra_head}
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{prefix or './'}"><picture><source srcset="{prefix}assets/logo-dark.png" media="(prefers-color-scheme: dark)"><img src="{prefix}tiritara_logo_t.png" alt="" width="30" height="30"></picture>tiritara.dev</a>
    <nav class="nav" aria-label="メイン">
      <a href="{nav_prefix}index.html#apps">アプリ</a>
      <a href="{nav_prefix}index.html#web">Web</a>
      <a href="{nav_prefix}index.html#tools">ツール</a>
      {news_button}
      <a class="nav-x" href="{X_URL}" target="_blank" rel="noopener" aria-label="X（{X_HANDLE}）">{ICON_X}</a>
      {lang_nav}
    </nav>
  </div>
</header>
<main>
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>© {date.today().year} tiritara.dev</p>
    <nav class="footer-links" aria-label="フッター">
      <a href="{PLAY_DEV}" target="_blank" rel="noopener">Google Play</a>
      <a href="{IOS_DEV}" target="_blank" rel="noopener">App Store</a>
      <a href="{X_URL}" target="_blank" rel="noopener">X</a>
      <a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a>
      <a href="{PRIVACY_ANDROID}" target="_blank" rel="noopener">プライバシーポリシー</a>
      <a href="{prefix}about/">About us</a>
      <a href="{prefix}contact/">お問い合わせ</a>
    </nav>
  </div>
</footer>
{news_popover}
<script>document.addEventListener("click",function(ev){{var m=document.querySelector(".lang-menu[open]");if(m&&!m.contains(ev.target))m.open=false}});document.addEventListener("keydown",function(ev){{var m=document.querySelector(".lang-menu[open]");if(m&&ev.key==="Escape"){{m.open=false;m.querySelector("summary").focus()}}}});</script>
</body>
</html>
"""


def platforms_html(app):
    out = []
    if app.get("play"):
        out.append(f'<span class="platform">{ICON_ANDROID}Android</span>')
    if app.get("ios"):
        out.append(f'<span class="platform">{ICON_APPLE}iOS</span>')
    if app.get("video"):
        out.append('<span class="platform">▶ 動画</span>')
    return '<div class="platforms">' + "".join(out) + "</div>"


def app_card(app, store, prefix):
    s = store[app["slug"]]
    tags = ["all", app["genre"]] + (["ios"] if app.get("ios") else [])
    return f"""<a class="app-card" href="{prefix}apps/{app['slug']}/" data-tags="{' '.join(tags)}">
  <div class="app-card-top">
    <img class="app-icon" src="{prefix}{s['icon']}" alt="" width="60" height="60" loading="lazy">
    <div><h3>{e(app['name'])}</h3><p class="cat">{e(app['category'])}</p></div>
  </div>
  <p class="tagline">{e(app['tagline'])}</p>
  {platforms_html(app)}
  <span class="arrow" aria-hidden="true">↗</span>
</a>"""


QR_SVG = """<svg viewBox="0 0 29 29" aria-hidden="true" shape-rendering="crispEdges"><rect width="29" height="29" rx="2" fill="#fff"/><g fill="#0c1222">
<path d="M2 2h7v7H2zM3 3v5h5V3zM4 4h3v3H4zM20 2h7v7h-7zM21 3v5h5V3zM22 4h3v3h-3zM2 20h7v7H2zM3 21v5h5v-5zM4 22h3v3H4z"/>
<path d="M11 2h2v2h-2zM14 3h2v3h-2zM11 6h2v3h-2zM17 5h1v2h-1zM11 11h3v2h-3zM15 10h2v2h-2zM18 11h3v1h-3zM22 11h2v3h-2zM25 11h2v2h-2zM2 11h2v2H2zM5 12h3v2H5zM9 10h1v4H9zM12 14h2v2h-2zM16 13h3v3h-3zM20 15h2v2h-2zM24 15h3v2h-3zM2 15h3v2H2zM7 16h2v2H7zM11 17h2v2h-2zM14 18h3v2h-3zM18 18h2v3h-2zM21 19h3v2h-3zM25 18h2v3h-2zM11 21h2v3h-2zM14 22h2v2h-2zM17 23h3v2h-3zM21 22h2v2h-2zM24 23h3v2h-3zM11 25h3v2h-3zM15 25h1v2h-1zM20 25h2v2h-2z"/>
</g></svg>"""


def qr_art():
    return f"""<div class="qr-art" aria-hidden="true"><div class="qr-box">{QR_SVG}
<div class="qr-text"><b>QR勤怠</b><span>09:00 — 出勤</span><br><span class="stamp">✓ 打刻しました</span></div></div></div>"""


def web_visual(site, prefix):
    if site.get("image"):
        return f'<img src="{prefix}{site["image"]}" alt="" loading="lazy" width="1200" height="630">'
    return qr_art()


def news_items(projects, app_slug=None):
    """data/news.json のお知らせ。新しい順。app_slug を渡すとそのアプリのものだけ。"""
    items = sorted(projects.get("news", []), key=lambda n: n["date"], reverse=True)
    if app_slug:
        items = [n for n in items if n.get("app") == app_slug]
    return items


def news_icon(n):
    """お知らせに添えるアイコン。アプリならストアのアイコン、Web サービスならその icon。"""
    if n.get("app") and n["app"] in STORE:
        return STORE[n["app"]]["icon"]
    if n.get("web") in WEB:
        return WEB[n["web"]].get("icon", "")
    return ""


def news_card(n, store, prefix, app_link=True):
    """キャンペーンなど目立たせるお知らせのカード。"""
    icon = ""
    src = news_icon(n)
    if src:
        icon = f'<img class="news-icon" src="{prefix}{src}" alt="" width="72" height="72">'
    kind = "キャンペーン" if n.get("type") == "campaign" else "お知らせ"
    status = '<span class="news-closed">終了しました</span>' if n.get("closed") else ""
    period = ""
    if n.get("until"):
        start = n.get("start", n["date"]).replace("-", ".")
        period = f'<p class="news-period">期間：{e(start)} 〜 {e(n["until"].replace("-", "."))}</p>'
    steps = "".join(f"<li>{e(x)}</li>" for x in n.get("steps", []))
    steps = f'<ol class="news-steps">{steps}</ol>' if steps else ""
    actions = []
    if n.get("link"):
        is_x = re.match(r"https?://(www\.)?(x|twitter)\.com/", n["link"])
        link_icon = ICON_X if is_x else ICON_GLOBE.replace("<svg", '<svg width="16" height="16"', 1)
        actions.append(f'<a class="news-btn" href="{e(n["link"])}" target="_blank" rel="noopener">{link_icon} {e(n.get("link_label", "詳しく見る"))} ↗</a>')
    if n.get("app") and app_link:
        actions.append(f'<a class="news-btn ghost" href="{prefix}apps/{e(n["app"])}/">アプリを見る</a>')
    if n.get("x"):
        actions.append(f'<a class="news-btn ghost" href="{e(n["x"])}" target="_blank" rel="noopener">{ICON_X} X のポストを見る ↗</a>')
    if n.get("video"):
        actions.append(f'<a class="news-btn ghost" href="{e(n["video"])}" target="_blank" rel="noopener">▶ 動画を見る ↗</a>')
    if n.get("web") in WEB and app_link:
        actions.append(f'<a class="news-btn ghost" href="{prefix}web/{e(n["web"])}/">紹介を見る</a>')
    note = f'<p class="news-note">{e(n["note"])}</p>' if n.get("note") else ""
    return f"""<article class="news-card{' is-closed' if n.get('closed') else ''}">
      {icon}
      <div class="news-main">
        <p class="news-meta"><span class="news-kind">{kind}</span><time datetime="{e(n['date'])}">{e(n['date'].replace('-', '.'))}</time>{status}</p>
        <h3>{e(n['title'])}</h3>
        <p>{e(n['text'])}</p>
        {period}
        {steps}
        <div class="news-actions">{''.join(actions)}</div>
        {note}
      </div>
    </article>"""


def news_ui(prefix):
    """ヘッダーの「お知らせ」ボタンと、押すと出てくるカードの束（assets/news.js が動かす）。"""
    if not NEWS:
        return "", ""
    # 新しい順。終了したものは後ろへ
    items = sorted(NEWS, key=lambda n: n["date"], reverse=True)
    items = [n for n in items if not n.get("closed")] + [n for n in items if n.get("closed")]
    n_open = sum(1 for n in items if not n.get("closed"))
    latest = max(n["date"] for n in items)
    badge = f'<span class="news-badge" aria-hidden="true">{n_open}</span>' if n_open else ""
    button = (
        f'<button class="nav-news" type="button" aria-haspopup="dialog" aria-controls="news-pop" '
        f'data-latest="{e(latest)}" aria-label="お知らせ（{n_open}件）">{ICON_BELL}<span class="nav-news-label">お知らせ</span>{badge}</button>'
    )
    cards = "".join(news_card(n, STORE, prefix) for n in items)
    nav = ""
    if len(items) > 1:
        dots = "".join(f'<button type="button" class="news-dot" aria-label="{i + 1}件目"></button>' for i in range(len(items)))
        nav = f"""<div class="news-nav">
      <button type="button" class="news-prev" aria-label="前のお知らせ"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></button>
      <div class="news-dots">{dots}</div>
      <button type="button" class="news-next" aria-label="次のお知らせ"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg></button>
    </div>"""
    # ヘッダーの下に出す、お知らせの見出しだけの小さなカード。複数あれば順に切り替わる（終了したものは出さない）
    ticker = ""
    if n_open:
        rows = []
        for i, n in enumerate(items[:n_open]):
            icon = ""
            src = news_icon(n)
            if src:
                icon = f'<img src="{prefix}{src}" alt="" width="36" height="36">'
            kind = "キャンペーン" if n.get("type") == "campaign" else "お知らせ"
            rows.append(
                f'<button type="button" class="ticker-item" data-index="{i}">{icon}'
                f'<span class="ticker-text"><span class="ticker-kind">{kind}</span><span class="ticker-title">{e(n["title"])}</span></span>'
                f'<span class="ticker-arrow" aria-hidden="true">›</span></button>'
            )
        count = f'<span class="ticker-count" aria-hidden="true">1 / {n_open}</span>' if n_open > 1 else ""
        ticker = f"""<div class="news-ticker-wrap" hidden>
  <div class="wrap">
    <div class="news-ticker" role="region" aria-label="新着のお知らせ">
      <div class="ticker-items">{''.join(rows)}</div>
      {count}
      <button type="button" class="ticker-close" aria-label="新着のお知らせを閉じる">×</button>
    </div>
  </div>
</div>
"""
    popover = ticker + f"""<div class="news-pop" id="news-pop" hidden>
  <div class="news-backdrop" data-news-close></div>
  <div class="news-panel" role="dialog" aria-modal="true" aria-labelledby="news-pop-title">
    <div class="news-panel-head">
      <p id="news-pop-title"><span class="eyebrow">News</span>お知らせ</p>
      <button type="button" class="news-close" data-news-close aria-label="閉じる">×</button>
    </div>
    <div class="news-stage">
    <div class="news-stack">{cards}</div>
    {nav}
    </div>
  </div>
</div>
<script src="{prefix}assets/news.js?v={asset_version('assets/news.js')}" defer></script>"""
    return button, popover


def build_index(projects, store):
    apps, web, tools = projects["apps"], projects["web"], projects["tools"]
    n_ios = sum(1 for a in apps if a.get("ios"))
    n_android = sum(1 for a in apps if a.get("play"))
    cards = "\n".join(app_card(a, store, "") for a in apps)
    web_cards = "\n".join(
        f"""<a class="web-card" href="web/{w['slug']}/">
  <div class="web-visual">{web_visual(w, '')}</div>
  <div class="web-body"><h3>{e(w['name'])}</h3><p>{e(w['tagline'])}</p>
  <ul class="tags">{''.join(f'<li>{e(t)}</li>' for t in w.get('highlights', w['stack']))}</ul></div>
</a>"""
        for w in web
    )
    tool_items = "\n".join(
        f"""<li><a href="{e(t['url'])}" target="_blank" rel="noopener"><b>{e(t['name'])}</b><span>{e(t['tagline'])}</span>
<span class="tool-meta">{e(t['platform'])} · GitHub ↗</span></a></li>"""
        for t in tools
    )
    body = f"""<section class="hero">
  <div class="wrap">
    <picture><source srcset="assets/logo-dark.png" media="(prefers-color-scheme: dark)"><img class="hero-logo" src="tiritara_logo_t.png" alt="tiritara.dev ロゴ" width="120" height="120"></picture>
    <p class="eyebrow">Indie app developer</p>
    <h1><span class="gradient-text">Code smarter.<br>Live smiler.</span></h1>
    <p class="hero-lead">tiritara.dev は、Android・iOS アプリと Web サービスを個人で企画・開発しています。毎日のちょっとした不便をなくすツールから、気軽に遊べるゲームまで。</p>
    <ul class="hero-stats">
      <li><b>{len(apps)}</b><span>公開中のアプリ</span></li>
      <li><b>{n_android}</b><span>Android</span></li>
      <li><b>{n_ios}</b><span>iOS</span></li>
      <li><b>{len(web)}</b><span>Web サービス</span></li>
    </ul>
    <a class="hero-x" href="{X_URL}" target="_blank" rel="noopener">{ICON_X.replace('width="16" height="16"', 'width="18" height="18"')}<span>{X_HANDLE} をフォロー</span></a>
  </div>
</section>

<section class="section" id="apps">
  <div class="wrap">
    <div class="section-head">
      <div>
        <p class="eyebrow">Apps</p>
        <h2>アプリ</h2>
        <p>Google Play と App Store で公開しているアプリです。</p>
      </div>
      <div class="chips" role="group" aria-label="アプリの絞り込み">
        <button class="chip" type="button" data-filter="all" aria-pressed="true">すべて</button>
        <button class="chip" type="button" data-filter="life" aria-pressed="false">ツール</button>
        <button class="chip" type="button" data-filter="game" aria-pressed="false">ゲーム</button>
        <button class="chip" type="button" data-filter="ios" aria-pressed="false">iOS 対応</button>
      </div>
    </div>
    <div class="app-grid">
{cards}
    </div>
  </div>
</section>

<section class="section" id="web">
  <div class="wrap">
    <div class="section-head">
      <div>
        <p class="eyebrow">Web</p>
        <h2>Web サービス</h2>
        <p>ブラウザで使える Web サービス・業務システムです。</p>
      </div>
    </div>
    <div class="web-grid">
{web_cards}
    </div>
  </div>
</section>

<section class="section" id="tools">
  <div class="wrap">
    <div class="section-head">
      <div>
        <p class="eyebrow">Open source</p>
        <h2>ツール</h2>
        <p>GitHub で公開している小さなツールです。</p>
      </div>
    </div>
    <ul class="tool-list">
{tool_items}
    </ul>
  </div>
</section>

<section class="section" id="featured" aria-labelledby="featured-heading">
  <div class="wrap">
    <div class="section-head"><div><p class="eyebrow">Featured</p><h2 id="featured-heading">ご紹介いただきました</h2></div></div>
    <div class="featured-card">
      <a class="featured-brand" href="https://otokuboo.com/" target="_blank" rel="noopener noreferrer">
        <img src="assets/otokuboo-logo.png" alt="とくぶーのお得日記" width="980" height="460" loading="lazy">
      </a>
      <div>
        <h3><a href="https://otokuboo.com/" target="_blank" rel="noopener noreferrer">とくぶーのお得日記</a></h3>
        <p>格安SIM・節約のブログを運営するとくぶーさんに、当サイトをご紹介いただきました。</p>
        <a class="text-link" href="https://otokuboo.com/partner/" target="_blank" rel="noopener noreferrer">紹介ページを見る <span aria-hidden="true">↗</span></a>
      </div>
    </div>
  </div>
</section>

<script>
(function () {{
  var chips = document.querySelectorAll('.chip[data-filter]');
  var cards = document.querySelectorAll('.app-card');
  chips.forEach(function (chip) {{
    chip.addEventListener('click', function () {{
      var f = chip.getAttribute('data-filter');
      chips.forEach(function (c) {{ c.setAttribute('aria-pressed', c === chip ? 'true' : 'false'); }});
      cards.forEach(function (card) {{
        card.hidden = card.getAttribute('data-tags').split(' ').indexOf(f) === -1;
      }});
    }});
  }});
}})();
</script>
<script src="assets/hero-fly.js?v={asset_version('assets/hero-fly.js')}" defer></script>"""
    html = page(
        title="tiritara.dev — Android・iOS アプリと Web サービスの個人開発",
        description="tiritara.dev が開発する Android・iOS アプリと Web サービスの紹介。DaZen、電車GPS目覚まし、Kattalyst、RosaNauts、和風六曜暦カレンダー、絵馬掛け、QR勤怠など。",
        prefix="",
        nav_prefix="",
        body=body,
        canonical="",
        og_image="tiritara_logo_t.png",
    )
    write_page("index.html", html)


def format_description(text):
    """ストアの説明文を見出し・箇条書き・段落に整形する。"""
    out, para, items = [], [], []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(e(x) for x in para) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>")
            items.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if re.match(r"^[■◆●【]", line):
            flush()
            heading = re.sub(r"^[■◆●]\s*", "", line)
            out.append(f"<h3>{e(heading)}</h3>")
        elif re.match(r"^[・•\-–]\s*", line):
            if para:
                flush()
            items.append(re.sub(r"^[・•\-–]\s*", "", line))
        else:
            if items:
                flush()
            para.append(line)
    flush()
    return "\n".join(out)


def store_buttons(app, s):
    btns = []
    if "play" in s:
        btns.append(
            f'<a class="store-btn" href="{e(s["play"]["url"])}" target="_blank" rel="noopener">{ICON_PLAY}'
            '<span><small>Android 版を</small><b>Google Play</b></span></a>'
        )
    if "ios" in s:
        btns.append(
            f'<a class="store-btn" href="{e(s["ios"]["url"])}" target="_blank" rel="noopener">{ICON_APPLE}'
            '<span><small>iPhone・iPad 版を</small><b>App Store</b></span></a>'
        )
    note = ""
    if "play" in s and "ios" not in s:
        note = '<p class="store-note">現在は Android 版のみ公開しています。</p>'
    elif "ios" in s and "play" not in s:
        note = '<p class="store-note">現在は iOS 版のみ公開しています。</p>'
    return '<div class="store-buttons">' + "".join(btns) + "</div>" + note


def video_id(url):
    m = re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else ""


def video_player(item, prefix):
    """紹介動画（video: YouTube の URL、縦長なら video_vertical: true）。

    最初は自前の画像（assets/video/<slug>.webp）だけを出し、押されたら assets/video.js が
    YouTube のプレーヤーに差し替える。JS が動かないときは、そのまま YouTube へのリンクになる。
    """
    vid = video_id(item.get("video"))
    if not vid:
        return ""
    vertical = item.get("video_vertical")
    w, h = (600, 1067) if vertical else (1120, 630)
    return (
        f'<div class="video{" is-vertical" if vertical else ""}">'
        f'<a class="video-open" href="{e(item["video"])}" target="_blank" rel="noopener" data-video="{vid}" data-title="{e(item["name"])} の紹介動画" aria-label="{e(item["name"])} の紹介動画を再生">'
        f'<img src="{prefix}assets/video/{item["slug"]}.webp" alt="" width="{w}" height="{h}">'
        '<span class="video-play" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span>'
        '<span class="video-label" aria-hidden="true">紹介動画</span></a></div>'
    )


def video_section(item, prefix):
    player = video_player(item, prefix)
    if not player:
        return ""
    return f"""<section class="section video-section" id="video" aria-label="紹介動画">
  <div class="wrap">
    {player}
  </div>
</section>
"""


def video_script(item, prefix):
    if not video_id(item.get("video")):
        return ""
    return f'<script src="{prefix}assets/video.js?v={asset_version("assets/video.js")}" defer></script>'


def build_app(app, projects, store):
    slug = app["slug"]
    s = store[slug]
    prefix = "../../"
    desc_src = s.get("play", s.get("ios"))["description"]
    if len(desc_src) < 200 and "ios" in s and len(s["ios"]["description"]) > len(desc_src):
        desc_src = s["ios"]["description"]
    ver = s.get("play", {}).get("version") or s.get("ios", {}).get("version") or ""
    updated = s.get("play", {}).get("updated", "")
    support = " / ".join(x for x, k in (("Android", "play"), ("iOS", "ios")) if k in s)

    rows = [("カテゴリ", e(app["category"])), ("対応", e(support))]
    if ver:
        rows.append(("バージョン", e(ver)))
    if updated:
        rows.append(("最終更新", e(updated)))
    rows.append(("開発者", "tiritara.dev"))
    links = []
    if "play" in s:
        links.append(f'<a href="{PRIVACY_ANDROID}?app={e(app["name"])}" target="_blank" rel="noopener">Android</a>')
    if "ios" in s:
        links.append(f'<a href="{PRIVACY_IOS}" target="_blank" rel="noopener">iOS</a>')
    rows.append(("プライバシー", " · ".join(links)))
    if LANG != "ja":
        # ストアでは日本語の名前で出るアプリが多いので、探せるように元の名前も載せる
        if JA_CHARS.search(app["name"]):
            rows.insert(0, ("日本語での名前", f'<span translate="no" lang="ja">{e(app["name"])}</span>'))
        if slug in I18N[LANG]["app_langs"]:
            rows.insert(-1, ("アプリの表示言語", f'<span translate="no">{e(I18N[LANG]["app_langs"][slug])}</span>'))
    info = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)

    shots = "\n".join(
        f'<img src="{prefix}{p}" alt="{e(app["name"])} のスクリーンショット {i + 1}" loading="lazy">'
        for i, p in enumerate(s["screenshots"])
    )
    # 縦長の動画はスクリーンショットの列の先頭に、横長の動画はその上に大きく置く
    wide_video = ""
    if app.get("video_vertical"):
        shots = video_player(app, prefix) + "\n" + shots
    else:
        wide_video = video_section(app, prefix)
    others = [a for a in projects["apps"] if a["slug"] != slug and a["genre"] == app["genre"]]
    others = (others + [a for a in projects["apps"] if a["slug"] != slug and a not in others])[:3]
    other_cards = "\n".join(app_card(a, store, prefix) for a in others)

    ld = {
        "@context": "https://schema.org",
        "@type": "MobileApplication",
        "name": app["name"],
        "description": app["tagline"],
        "applicationCategory": app["category"],
        "operatingSystem": support,
        "image": SITE + s["icon"],
        "author": {"@type": "Organization", "name": "tiritara.dev", "url": SITE},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
        "sameAs": [s[k]["url"] for k in ("play", "ios") if k in s],
    }

    body = f"""<div class="wrap">
  <a class="back" href="{prefix}index.html#apps">← アプリ一覧</a>
  <section class="detail-hero">
    <img class="backdrop" src="{prefix}{s['icon']}" alt="" aria-hidden="true">
    <div class="detail-head">
      <img class="detail-icon" src="{prefix}{s['icon']}" alt="{e(app['name'])} のアイコン" width="128" height="128">
      <div>
        <h1>{e(app['name'])}</h1>
        <p class="meta">{e(app['category'])} · {e(support)}</p>
        <p class="lead">{e(app['tagline'])}</p>
      </div>
    </div>
    {store_buttons(app, s)}
  </section>
  {''.join(news_card(n, store, prefix, app_link=False) for n in news_items(projects, slug))}
</div>

{wide_video}<section class="section" aria-label="スクリーンショット">
  <div class="wrap">
    <div class="shots">
{shots}
    </div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="wrap detail-body">
    <article class="prose">
{format_description(desc_src)}
    </article>
    <dl class="info">{info}</dl>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <h2 class="h-sub">ほかのアプリ</h2>
    <div class="app-grid">
{other_cards}
    </div>
  </div>
</section>"""
    html = page(
        title=f"{app['name']} — {app['tagline']} | tiritara.dev",
        description=f"{app['name']}：{app['tagline']}。{support} 対応。",
        prefix=prefix,
        body=body,
        canonical=f"apps/{slug}/",
        og_image=s["icon"],
        extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' + video_script(app, prefix),
    )
    write_page(f"apps/{slug}/index.html", html)


def contact_form(site):
    """お問い合わせフォーム（projects.json の "form": true で表示）。受付は workers/contact。"""
    pcs = "".join(f"<option>{o}</option>" for o in ("1〜10台", "11〜30台", "31〜50台", "51〜100台", "101台以上"))
    must = "<em>必須</em>"
    return f"""<section class="section" id="inquiry" style="padding-top:0">
  <div class="wrap">
    <div class="contact-box">
      <h2 class="h-sub">導入のご相談・お問い合わせ</h2>
      <p>「うちの会社でも使える？」という段階でも、お気軽にどうぞ。メールでお返事します。</p>
      <form class="contact-form" data-contact-form data-product="{e(site['slug'])}" data-sitekey="{TURNSTILE_SITEKEY}" action="{CONTACT_API}" method="post">
        <label>会社名{must}<input name="company" required maxlength="100" autocomplete="organization"></label>
        <label>お名前{must}<input name="name" required maxlength="60" autocomplete="name"></label>
        <label>メールアドレス{must}<input name="email" type="email" required maxlength="200" autocomplete="email" aria-describedby="email-error"><span class="field-error" id="email-error" role="status"></span></label>
        <label>PCの台数<select name="pcs"><option value="">選択してください</option>{pcs}</select></label>
        <label class="wide">ご相談内容<textarea name="message" maxlength="2000"></textarea></label>
        <div class="form-check wide"></div>
        <p class="form-status wide" role="status"></p>
        <div class="wide"><button class="web-cta" type="submit">この内容で送信する</button></div>
      </form>
      <div class="form-done" tabindex="-1" hidden><b>お問い合わせを受け付けました</b>ありがとうございます。ご入力のメールアドレスにお返事します。</div>
      <p class="form-privacy">ご入力の内容は、お問い合わせへの対応だけに使い、受付の控えは1年後に自動で削除します。送信と保存には Cloudflare、メールの受信には Gmail を使っています。<br>メールでのご連絡も受け付けています：<a href="mailto:{CONTACT}?subject={e(site['name'])}%20について">{CONTACT}</a></p>
    </div>
  </div>
</section>
"""


def build_web(site, projects):
    slug = site["slug"]
    prefix = "../../"
    video_btn = ""
    if site.get("video"):
        video_btn = f'<a class="web-cta ghost" href="#video">▶ 紹介動画を見る</a>'
    if site.get("url"):
        cta = f'<div class="store-buttons"><a class="web-cta" href="{e(site["url"])}" target="_blank" rel="noopener">{ICON_GLOBE.replace("<svg", "<svg width=20 height=20")} サイトを開く ↗</a>{video_btn}</div>'
    elif site.get("form"):
        cta = (
            '<div class="store-buttons"><a class="web-cta" href="#inquiry">導入について問い合わせる</a></div>'
            f'<p class="store-note">{e(site.get("note", ""))}</p>'
        )
    else:
        cta = (
            f'<div class="store-buttons"><a class="web-cta" href="mailto:{CONTACT}?subject={e(site["name"])}%20について">導入について問い合わせる</a></div>'
            f'<p class="store-note">{e(site.get("note", ""))}</p>'
        )
    if LANG != "ja" and slug in I18N[LANG]["web_notes"]:
        cta += f'<p class="store-note" translate="no">{e(I18N[LANG]["web_notes"][slug])}</p>'
    features = "".join(f"<li><b>{e(t)}</b><span>{e(d)}</span></li>" for t, d in site["features"])
    rows = [("種類", e(site.get("kind", "Web サービス"))), ("技術", e(" / ".join(site["stack"])))]
    if site.get("url"):
        host = re.sub(r"^https?://|/$", "", site["url"])
        rows.append(("URL", f'<a href="{e(site["url"])}" target="_blank" rel="noopener">{e(host)}</a>'))
    rows.append(("開発者", "tiritara.dev"))
    info = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    others = [w for w in projects["web"] if w["slug"] != slug]
    icon = f'<img class="detail-icon" src="{prefix}{e(site["icon"])}" alt="{e(site["name"])} のアイコン" width="128" height="128">' if site.get("icon") else ""
    highlights = "".join(f"<li>{e(t)}</li>" for t in site.get("highlights", []))
    highlights = f'<ul class="highlights">{highlights}</ul>' if highlights else ""
    # 画面の写真（shots: [画像, 説明]）。実在の会社や社員の情報が写らないよう、架空のデータで撮ったものを使う
    shots = "".join(
        f'<figure><img src="{prefix}{e(src)}" alt="{e(cap)}" loading="lazy" width="1200" height="600"><figcaption>{e(cap)}</figcaption></figure>'
        for src, cap in site.get("shots", [])
    )
    if shots:
        shots = f"""<section class="section" style="padding-top:0" aria-label="画面">
  <div class="wrap">
    <h2 class="h-sub">実際の画面</h2>
    <div class="web-shots">{shots}</div>
    <p class="store-note">{e(site.get("shots_note", "画面の会社名と社員は、架空のものです。"))}</p>
  </div>
</section>
"""
    other_cards = "\n".join(
        f"""<a class="web-card" href="{prefix}web/{w['slug']}/"><div class="web-visual">{web_visual(w, prefix)}</div>
<div class="web-body"><h3>{e(w['name'])}</h3><p>{e(w['tagline'])}</p></div></a>"""
        for w in others
    )

    body = f"""<div class="wrap">
  <a class="back" href="{prefix}index.html#web">← Web サービス一覧</a>
  <section class="detail-hero">
    <div class="detail-head">
      {icon}
      <div>
        <p class="eyebrow">{"Business system" if site.get("kind") else "Web service"}</p>
        <h1>{e(site['name'])}</h1>
        <p class="lead">{e(site['tagline'])}</p>
      </div>
    </div>
    {highlights}
    {cta}
  </section>
</div>

{video_section(site, prefix)}<section class="section">
  <div class="wrap">
    <div class="web-card web-showcase"><div class="web-visual">{web_visual(site, prefix)}</div></div>
  </div>
</section>

{shots}
<section class="section" style="padding-top:0">
  <div class="wrap detail-body">
    <article class="prose">
      <p>{e(site['summary'])}</p>
      <h3>主な機能</h3>
      <ul class="features">{features}</ul>
    </article>
    <dl class="info">{info}</dl>
  </div>
</section>

{contact_form(site) if site.get("form") else ""}
<section class="section">
  <div class="wrap">
    <h2 class="h-sub">ほかの Web サービス</h2>
    <div class="web-grid">
{other_cards}
    </div>
  </div>
</section>"""
    html = page(
        title=f"{site['name']} — {site['tagline']} | tiritara.dev",
        description=site["summary"],
        prefix=prefix,
        body=body,
        canonical=f"web/{slug}/",
        og_image=site.get("image") or "tiritara_logo_t.png",
        extra_head=(f'<script src="{prefix}assets/contact-form.js?v={asset_version("assets/contact-form.js")}" defer></script>' if site.get("form") else "") + video_script(site, prefix),
    )
    write_page(f"web/{slug}/index.html", html)


def build_contact():
    """お問い合わせページ（contact/）。Google Play のニュース＆雑誌ポリシーで求められる、
    連絡先と分かる専用のページ。ニュースアプリは #globenews に個別の欄を置く。"""
    prefix = "../"
    mail = f'<a href="mailto:{CONTACT}">{CONTACT}</a>'
    rows = [
        ("運営者 / Operator", "tiritara.dev"),
        ("メール / Email", mail),
        ("ウェブサイト / Website", f'<a href="{SITE}">{SITE.removeprefix("https://").rstrip("/")}</a>'),
        ("X", f'<a href="{X_URL}" target="_blank" rel="noopener">{X_HANDLE}</a>'),
        ("Google Play", f'<a href="{PLAY_DEV}" target="_blank" rel="noopener">tiritara.dev</a>'),
        ("App Store", f'<a href="{IOS_DEV}" target="_blank" rel="noopener">tiritara.dev</a>'),
        ("プライバシー / Privacy", f'<a href="{PRIVACY_ANDROID}" target="_blank" rel="noopener">Android</a> · '
                                   f'<a href="{PRIVACY_IOS}" target="_blank" rel="noopener">iOS</a>'),
    ]
    info = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    news_subject = "%E3%81%8F%E3%82%8B%E3%81%8F%E3%82%8B%E3%83%8B%E3%83%A5%E3%83%BC%E3%82%B9"  # くるくるニュース
    body = f"""<div class="wrap">
  <a class="back" href="{prefix}index.html">← トップ</a>
  <section class="detail-hero">
    <div class="detail-head">
      <div>
        <p class="eyebrow">Contact</p>
        <h1>お問い合わせ</h1>
        <p class="lead">tiritara.dev のアプリ・Web サービスに関するご質問、不具合のご報告、ご意見はメールでお寄せください。</p>
      </div>
    </div>
    <div class="store-buttons"><a class="web-cta" href="mailto:{CONTACT}">{CONTACT} にメールする</a></div>
    <p class="store-note">通常、数日以内に返信します。お問い合わせの際は、アプリ名と端末（Android / iPhone）をお書き添えください。</p>
  </section>
</div>

<section class="section" style="padding-top:40px">
  <div class="wrap detail-body">
    <article class="prose">
      <p>tiritara.dev は、スマートフォン向けのアプリと Web サービスを個人で開発・運営しています。</p>
      <h3>連絡先</h3>
      <ul>
        <li>運営者：tiritara.dev</li>
        <li>メール：{mail}</li>
      </ul>
      <!--ja-only--><h3>Contact (English)</h3>
      <p>tiritara.dev is an independent developer of mobile apps and web services. For questions, bug reports or feedback, please email {mail}. Please include the app name and your device (Android / iPhone).</p><!--/ja-only-->
    </article>
    <dl class="info">{info}</dl>
  </div>
</section>

<section class="section" id="globenews" style="padding-top:0">
  <div class="wrap detail-body">
    <article class="prose">
      <h3>くるくるニュース（Twirl the Earth News）</h3>
      <p>世界のニュースを地球儀の上で読むニュース アグリゲーター（情報集約）アプリです。見出しと要約は、複数の報道をもとに AI が作成し、各ニュースに出典（元記事）へのリンクを付けています。</p>
      <ul>
        <li>発行・運営：tiritara.dev</li>
        <li>連絡先：<a href="mailto:{CONTACT}?subject={news_subject}">{CONTACT}</a></li>
        <li>受け付けている内容：アプリの使い方・不具合、ニュースの要約や位置の誤り、出典の表示、掲載に関するご連絡（報道機関の方を含む）</li>
      </ul>
      <p>アプリ内では「設定 → お問い合わせ」から、このページとメールを開けます。</p>
      <!--ja-only--><h3>Twirl the Earth News (English)</h3>
      <p>A news aggregator app that shows world news on a 3D globe. Headlines and summaries are written by AI from multiple reports, and every story links to its original sources. Published and operated by tiritara.dev. For questions, bug reports, corrections to summaries or locations, source attribution, or publisher inquiries, please email <a href="mailto:{CONTACT}?subject=Twirl%20the%20Earth%20News">{CONTACT}</a>. In the app, open Settings → Contact us.</p><!--/ja-only-->
    </article>
  </div>
</section>"""
    html = page(
        title="お問い合わせ | tiritara.dev",
        description="tiritara.dev（アプリ・Web サービスの開発者）へのお問い合わせ先。メール tiritara.dev@gmail.com。",
        prefix=prefix,
        body=body,
        canonical="contact/",
        og_image="tiritara_logo_t.png",
    )
    write_page("contact/index.html", html)


def build_about(projects):
    """運営者情報ページ（about/）。個人の氏名・自宅住所・電話番号は載せない（運営者の希望）。"""
    prefix = "../"
    mail = f'<a href="mailto:{CONTACT}">{CONTACT}</a>'
    apps, webs = projects["apps"], projects["web"]
    rows = [
        ("名称 / Brand", "tiritara.dev"),
        ("屋号 / Business name", "vbapro"),
        ("事業形態 / Type", "個人事業"),
        ("開業 / Established", "2026年2月11日"),
        ("事業内容 / Business", "ソフトウェアの開発<br>ホームページの作成"),
        ("D-U-N-S® Number", "700576783"),
        ("メール", mail),
        ("X", f'<a href="{X_URL}" target="_blank" rel="noopener">{X_HANDLE}</a>'),
    ]
    info = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    web_list = "".join(
        f'<li><a href="{prefix}web/{w["slug"]}/">{e(w["name"])}</a>：{e(w["tagline"])}</li>' for w in webs
    )
    body = f"""<div class="wrap">
  <a class="back" href="{prefix}index.html">← トップ</a>
  <section class="detail-hero">
    <div class="detail-head">
      <div>
        <p class="eyebrow">About us</p>
        <h1>tiritara.dev について</h1>
        <p class="lead">毎日のちょっとした不便をなくすツールから、気軽に遊べるゲームまで。Android・iOS アプリと Web サービスを企画・開発・運営しています。</p>
      </div>
    </div>
    <div class="store-buttons"><a class="web-cta" href="{prefix}index.html#apps">アプリを見る</a><a class="web-cta ghost" href="{prefix}contact/">お問い合わせ</a></div>
  </section>
</div>

<section class="section" style="padding-top:40px">
  <div class="wrap detail-body">
    <article class="prose">
      <h3>つくっているもの</h3>
      <p>スマートフォン向けのアプリを {len(apps)} 本（Android {sum(1 for a in apps if a.get("play"))} 本・iOS {sum(1 for a in apps if a.get("ios"))} 本）公開しています。Web サービスは次の {len(webs)} つです。</p>
      <ul>{web_list}</ul>
      <h3>運営</h3>
      <p>tiritara.dev は、個人事業「vbapro」が運営するアプリ・Web サービスのブランドです。</p>
      <!--ja-only--><h3>About us (English)</h3>
      <p>tiritara.dev is the app and web service brand of vbapro, an independent software business based in Japan. We design, develop and operate mobile apps for Android and iOS, along with web services. For inquiries, please email {mail}.</p><!--/ja-only-->
    </article>
    <dl class="info">{info}</dl>
  </div>
</section>"""
    html = page(
        title="tiritara.dev について（About us） | tiritara.dev",
        description="tiritara.dev の運営者情報。Android・iOS アプリと Web サービスを企画・開発・運営しています。",
        prefix=prefix,
        body=body,
        canonical="about/",
        og_image="tiritara_logo_t.png",
    )
    write_page("about/index.html", html)


def build_sitemap(projects):
    urls = ["", "about/", "contact/"] + [f"apps/{a['slug']}/" for a in projects["apps"]] + [f"web/{w['slug']}/" for w in projects["web"]]
    today = date.today().isoformat()
    body = "".join(f"  <url><loc>{lang_url(l, u)}</loc><lastmod>{today}</lastmod></url>\n" for l in ["ja", *I18N] for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n",
        encoding="utf-8",
    )


def main():
    global LANG
    projects = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
    store = json.loads((ROOT / "data/store.json").read_text(encoding="utf-8"))
    news_path = ROOT / "data/news.json"
    projects["news"] = json.loads(news_path.read_text(encoding="utf-8")) if news_path.exists() else []
    # 期間（start〜until）は日本時間で判定する。始まる前のものは出さず、until を過ぎたものは「終了しました」にする
    today = datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()
    projects["news"] = [n for n in projects["news"] if n.get("start", "") <= today]
    for n in projects["news"]:
        if n.get("until") and n["until"] < today:
            n["closed"] = True
    NEWS[:] = projects["news"]
    STORE.update(store)
    WEB.update({w["slug"]: w for w in projects["web"]})
    for f in sorted((ROOT / "data/i18n").glob("*.json")):
        I18N[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    build_pages(projects, store)
    # ほかの言語には、お知らせと問い合わせフォーム（日本の会社向け）は出さない
    NEWS[:] = []
    other = {**projects, "news": [], "web": [{k: v for k, v in w.items() if k != "form"} for w in projects["web"]]}
    for lang in I18N:
        LANG = lang
        build_pages(other, store)
    LANG = "ja"
    build_sitemap(projects)
    print("built", (3 + len(projects["apps"]) + len(projects["web"])) * (1 + len(I18N)), "pages")
    # 投稿ページ（workers/admin）が、訳のない文の一覧を出すのに使う
    missing = {lang: list(MISSING.get(lang, {})) for lang in I18N}
    (ROOT / "data/untranslated.json").write_text(json.dumps(missing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for lang, texts in MISSING.items():
        print(f"::warning::{lang}: 訳のない文が {len(texts)} 件あります（日本語のまま出しています）")
        for t in texts:
            print("  ", t)


def build_pages(projects, store):
    build_index(projects, store)
    for app in projects["apps"]:
        build_app(app, projects, store)
    for site in projects["web"]:
        build_web(site, projects)
    build_about(projects)
    build_contact()


if __name__ == "__main__":
    main()
