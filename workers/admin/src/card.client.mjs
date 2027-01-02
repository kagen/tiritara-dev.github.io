// お知らせカードの見本。tools/build.py の news_card と同じ HTML を作る（test/card.test.mjs で一致を確かめている）
const X = '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M18.9 2H22l-6.8 7.8L23 22h-6.2l-4.8-6.3L6.4 22H3.3l7.3-8.3L1 2h6.3l4.4 5.8L18.9 2zm-1.1 18.2h1.7L6.3 3.7H4.5l13.3 16.5z"/></svg>';
const GLOBE = '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/></svg>';
export const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#x27;");

export function card(n, icon, site) {
  const dot = (d) => esc(d.replaceAll("-", "."));
  const btn = (cls, href, body) => `<a class="${cls}" href="${esc(href)}" target="_blank" rel="noopener">${body} ↗</a>`;
  const actions = [];
  if (n.link) actions.push(btn("news-btn", n.link, `${/^https?:\/\/(www\.)?(x|twitter)\.com\//.test(n.link) ? X : GLOBE} ${esc(n.link_label ?? "詳しく見る")}`));
  if (n.app) actions.push(`<a class="news-btn ghost" href="${site}apps/${esc(n.app)}/">アプリを見る</a>`);
  if (n.x) actions.push(btn("news-btn ghost", n.x, `${X} X のポストを見る`));
  if (n.video) actions.push(btn("news-btn ghost", n.video, "▶ 動画を見る"));
  if (n.web) actions.push(`<a class="news-btn ghost" href="${site}web/${esc(n.web)}/">紹介を見る</a>`);
  return `<article class="news-card${n.closed ? " is-closed" : ""}">
      ${icon ? `<img class="news-icon" src="${site}${icon}" alt="" width="72" height="72">` : ""}
      <div class="news-main">
        <p class="news-meta"><span class="news-kind">${n.type === "campaign" ? "キャンペーン" : "お知らせ"}</span><time datetime="${esc(n.date)}">${dot(n.date)}</time>${n.closed ? '<span class="news-closed">終了しました</span>' : ""}</p>
        <h3>${esc(n.title)}</h3>
        <p>${esc(n.text)}</p>
        ${n.until ? `<p class="news-period">期間：${dot(n.start ?? n.date)} 〜 ${dot(n.until)}</p>` : ""}
        ${n.steps?.length ? `<ol class="news-steps">${n.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
        <div class="news-actions">${actions.join("")}</div>
        ${n.note ? `<p class="news-note">${esc(n.note)}</p>` : ""}
      </div>
    </article>`;
}
