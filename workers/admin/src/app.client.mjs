import { card, esc } from "/card.client.mjs";

const $ = (id) => document.getElementById(id);
const form = $("form-view");
const DRAFT = "news-draft";
const FIELDS = ["title", "text", "link", "link_label", "video", "x", "note", "start", "until"];
const ERRORS = {
  changed: "ほかの場所でお知らせが変更されていました。最新の内容を読み込んだので、確認してからもう一度操作してください。",
  token: "GitHub の鍵の期限が切れています。鍵を作り直して、Cloudflare に登録してください。",
  permission: "GitHub に書き込めませんでした。鍵の権限を確認してください。",
  github: "GitHub につながりませんでした。少し待ってから、もう一度お試しください。",
  login: "ログインの期限が切れました。書いた内容は残っています。ページを開き直してログインしてください。",
  offline: "通信できませんでした。電波のよい場所で、もう一度お試しください。",
};
let state = null;
let editing = null; // 直しているお知らせの番号。新しく書くときは null
let pending = null; // 確認画面に出しているお知らせ
let closed = false;
let watch = 0;

const today = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Tokyo" });
const isClosed = (n) => Boolean(n.closed || (n.until && n.until < today()));
const iconOf = (n) => (n.app ? state.apps.find((a) => a.slug === n.app)?.icon : state.web.find((w) => w.slug === n.web)?.icon) || "";

function say(text, bad = false) {
  $("message").textContent = text;
  $("message").classList.toggle("bad", bad);
  $("message").hidden = !text;
  if (text) scrollTo({ top: 0, behavior: "instant" });
}

function show(view, heading) {
  for (const v of ["list-view", "form-view", "preview-view"]) $(v).hidden = v !== view;
  $("heading").textContent = heading;
  $("back").hidden = view === "list-view";
  scrollTo({ top: 0, behavior: "instant" });
  $("heading").focus({ preventScroll: true });
}

async function api(body) {
  let r;
  try {
    // ログインが切れていると、ログイン画面へ送られる
    r = await fetch("/api/news", body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), redirect: "manual" });
  } catch {
    throw { error: navigator.onLine ? "login" : "offline" };
  }
  if (r.type === "opaqueredirect" || r.status === 403 || !(r.headers.get("Content-Type") || "").includes("json")) throw { error: "login" };
  const data = await r.json();
  if (!r.ok) throw data;
  return data;
}

const fail = (err) => say(ERRORS[err?.error] || "うまくいきませんでした。もう一度お試しください。", true);

async function load() {
  const data = await api();
  state = data;
  $("dev").hidden = !data.dev;
  $("new").disabled = false;
  const opts = (list, kind) => list.map((a) => `<option value="${kind}:${esc(a.slug)}">${esc(a.name)}</option>`).join("");
  form.target.innerHTML = `<option value="">なし</option><optgroup label="アプリ">${opts(data.apps, "app")}</optgroup><optgroup label="Web サービス">${opts(data.web, "web")}</optgroup>`;
  draw();
  drawMissing(data.untranslated);
}

const LANGS = { en: "英語", ko: "韓国語", "zh-Hans": "中国語（簡体字）", "zh-Hant": "中国語（繁体字）" };

function drawMissing(list) {
  const some = Boolean(list?.length);
  $("missing").hidden = !some;
  $("missing-none").hidden = some;
  $("missing-none").textContent = list ? "外国語のページ：訳のない文はありません。" : "外国語のページ：訳の状況を確認できませんでした。お知らせは出せます。";
  if (!some) return;
  $("missing").querySelector("summary").textContent = `訳のない文が ${list.length} 件あります`;
  $("missing").querySelector("ul").innerHTML = list.map(({ text, langs }) => `<li>${esc(text)}<span>${esc(langs.map((l) => LANGS[l] || l).join("・"))}</span></li>`).join("");
}

function draw() {
  const rows = state.news.map((n, i) => ({ n, i })).sort((a, b) => isClosed(a.n) - isClosed(b.n) || b.n.date.localeCompare(a.n.date));
  $("items").innerHTML = rows.map(({ n, i }) => {
    const off = isClosed(n);
    const status = off ? "終了" : n.start > today() ? "予約" : "公開中";
    return `<li class="item"><div class="item-head"><span class="tag${off ? " off" : ""}">${status}</span><span>${n.type === "campaign" ? "キャンペーン" : "お知らせ"}・${esc(n.date.replaceAll("-", "."))}</span></div>
      <h2>${esc(n.title)}</h2>
      <div class="item-actions"><button type="button" class="plain" data-do="edit" data-i="${i}">直す</button>${
        !off ? `<button type="button" class="plain" data-do="close" data-i="${i}">終了する</button>`
          : n.until && n.until < today() ? "" : `<button type="button" class="plain" data-do="reopen" data-i="${i}">再開する</button>`}<button type="button" class="plain" data-do="delete" data-i="${i}">削除</button></div></li>`;
  }).join("") || '<li class="hint">お知らせはまだありません。</li>';
}

function fill(n) {
  form.reset();
  form.elements.type.value = n.type || "info";
  form.target.value = n.app ? `app:${n.app}` : n.web ? `web:${n.web}` : "";
  for (const k of FIELDS) form.elements[k].value = n[k] || "";
  form.steps.value = (n.steps || []).join("\n");
  $("more").open = ["link", "video", "x", "start", "until"].some((k) => n[k]);
  closed = Boolean(n.closed);
  errors({});
  refresh();
}

function collect() {
  const [kind, slug] = form.target.value.split(":");
  const n = { type: form.elements.type.value };
  if (slug) n[kind] = slug;
  for (const k of FIELDS) n[k] = form.elements[k].value.trim();
  n.steps = form.steps.value.split("\n").map((x) => x.trim()).filter(Boolean);
  if (n.type !== "campaign") { n.steps = []; n.note = ""; }
  if (closed) n.closed = true;
  // 直すときは、最初に出した日付のままにする
  if (editing !== null) n.date = state.news[editing].date;
  return n;
}

function refresh() {
  document.querySelector(".campaign").hidden = form.elements.type.value !== "campaign";
  for (const el of form.querySelectorAll("[data-max]")) {
    let c = el.parentElement.querySelector(".count");
    if (!c) el.before(c = Object.assign(document.createElement("span"), { className: "count" }));
    c.textContent = `${[...el.value.trim()].length} / ${el.dataset.max}`;
  }
}

function errors(fields) {
  form.querySelectorAll(".error").forEach((e) => e.remove());
  form.querySelectorAll("[aria-invalid]").forEach((e) => { e.removeAttribute("aria-invalid"); e.removeAttribute("aria-describedby"); });
  let first = null;
  for (const el of form.elements) {
    if (!fields[el.name]) continue;
    const p = Object.assign(document.createElement("span"), { className: "error", id: `e-${el.name}`, textContent: fields[el.name] });
    el.after(p);
    el.setAttribute("aria-invalid", "true");
    el.setAttribute("aria-describedby", p.id);
    if (el.closest("details")) $("more").open = true;
    first ||= el;
  }
  first?.focus();
  return Boolean(first);
}

// 送る前に分かる間違いだけ、その場で知らせる（最後の確認はサーバー側でする）
function check(n) {
  const bad = {};
  if (!n.title) bad.title = "タイトルを入れてください";
  if (!n.text) bad.text = "本文を入れてください";
  for (const el of form.querySelectorAll("[data-max]")) if ([...el.value.trim()].length > el.dataset.max && n[el.name]) bad[el.name] = `${el.dataset.max}文字までにしてください`;
  for (const k of ["link", "video", "x"]) if (n[k] && !/^https:\/\/[^\s/]+\.[^\s]+$/.test(n[k])) bad[k] = "https:// で始まるURLを入れてください";
  if (n.start && n.until && n.until < n.start) bad.until = "終了日は開始日より後にしてください";
  return bad;
}

const saveDraft = () => {
  if (editing === null) localStorage.setItem(DRAFT, JSON.stringify(collect()));
};

function ask(text, yes) {
  $("ask-text").textContent = text;
  $("ask-yes").textContent = yes;
  $("ask").returnValue = "no";
  $("ask").showModal();
  return new Promise((ok) => $("ask").addEventListener("close", () => ok($("ask").returnValue === "yes"), { once: true }));
}

async function send(body, buttons) {
  buttons.forEach((b) => (b.disabled = true));
  try {
    const r = await api({ ...body, sha: state.sha });
    state = { ...state, ...r };
    draw();
    return r.item;
  } catch (err) {
    if (err?.fields) {
      show("form-view", editing === null ? "新しいお知らせ" : "お知らせを直す");
      say("直すところがあります。", true);
      errors(err.fields);
    } else {
      fail(err);
      if (err?.error === "changed") {
        await load().catch(() => {});
        // 番号がずれているかもしれないので、直していた内容は新規扱いにせず一覧へ戻す
        if (editing !== null) { editing = null; show("list-view", "お知らせ投稿"); }
      }
    }
    return null;
  } finally {
    buttons.forEach((b) => (b.disabled = false));
  }
}

// ホームページで「終了しました」になっているカード
const ended = (title) => new RegExp(`news-card is-closed">(?:(?!</article>)[\\s\\S])*<h3>${esc(title).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}</h3>`);

// ホームページに出るまで見張る
async function follow(ok, doing, done) {
  const id = ++watch;
  if (state.dev) return say(`${done}（試作なので、本物のホームページは変わりません）`);
  say(`${doing}。ホームページに出るまで数分かかります。この画面は閉じてもかまいません。`);
  for (let i = 0; i < 40; i++) {
    await new Promise((r) => setTimeout(r, 10000));
    if (id !== watch) return;
    try {
      const html = await (await fetch(`${state.site}?t=${Date.now()}`, { cache: "no-store" })).text();
      if (id === watch && ok(html)) return say(`${done}。ホームページに反映されました。`);
    } catch { /* 次の回にもう一度見る */ }
  }
  say("受け付けましたが、まだホームページに出ていません。しばらくしてから確認してください。", true);
}

$("new").addEventListener("click", () => {
  say("");
  editing = null;
  let draft = {};
  try { draft = JSON.parse(localStorage.getItem(DRAFT)) || {}; } catch { /* 壊れた下書きは使わない */ }
  fill(draft);
  show("form-view", "新しいお知らせ");
});

$("items").addEventListener("click", async (ev) => {
  const b = ev.target.closest("[data-do]");
  if (!b) return;
  const index = Number(b.dataset.i);
  const n = state.news[index];
  say("");
  const all = [...document.querySelectorAll("#list-view button")];
  if (b.dataset.do === "edit") {
    editing = index;
    fill(n);
    show("form-view", "お知らせを直す");
  } else if (b.dataset.do === "close") {
    if (!(await ask(`「${n.title}」を終了しますか？ ホームページでは「終了しました」と表示されます。`, "終了する"))) return;
    const item = await send({ action: "update", index, item: { ...n, closed: true } }, all);
    if (item) follow((h) => ended(n.title).test(h), "終了を受け付けました", "終了しました");
  } else if (b.dataset.do === "reopen") {
    if (!(await ask(`「${n.title}」をもう一度公開しますか？`, "再開する"))) return;
    const item = await send({ action: "update", index, item: { ...n, closed: false } }, all);
    if (item) follow((h) => h.includes(`<h3>${esc(n.title)}</h3>`) && !ended(n.title).test(h), "再開を受け付けました", "再開しました");
  } else {
    if (!(await ask(`「${n.title}」を削除しますか？ ホームページから消えます。`, "削除する"))) return;
    const item = await send({ action: "delete", index }, all);
    if (item) follow((h) => !h.includes(`<h3>${esc(n.title)}</h3>`), "削除を受け付けました", "削除しました");
  }
});

form.addEventListener("input", () => { refresh(); saveDraft(); });
form.addEventListener("submit", (ev) => {
  ev.preventDefault();
  say("");
  const n = collect();
  if (errors(check(n))) return;
  pending = n;
  const clean = Object.fromEntries(Object.entries(n).filter(([, v]) => v !== "" && !(Array.isArray(v) && !v.length)));
  clean.date ||= n.start > today() ? n.start : today();
  clean.closed = isClosed(clean);
  for (const k of ["title", "text", "note"]) if (clean[k]) clean[k] = clean[k].replace(/\s*\n\s*/g, "");
  $("card").innerHTML = card(clean, iconOf(clean), state.site);
  $("preview-note").textContent = clean.start > today() ? `${clean.start.replaceAll("-", ".")} から、この見た目で出ます。` : "ホームページでは、この見た目で出ます。";
  $("publish").textContent = editing === null ? "公開する" : "この内容に更新する";
  show("preview-view", "見た目の確認");
});

$("publish").addEventListener("click", async () => {
  say("");
  const adding = editing === null;
  const item = await send(adding ? { action: "add", item: pending } : { action: "update", index: editing, item: pending }, [$("publish"), $("fix"), $("back")]);
  if (!item) return;
  if (adding) localStorage.removeItem(DRAFT);
  editing = null;
  show("list-view", "お知らせ投稿");
  if (item.start > today()) return say(`${item.start.replaceAll("-", ".")} から出るように予約しました。`);
  const want = card({ ...item, closed: isClosed(item) }, "", "").match(/<h3>[\s\S]*?<\/p>/)[0];
  follow((h) => h.includes(want), adding ? "公開を受け付けました" : "更新を受け付けました", adding ? "公開しました" : "更新しました");
});

const toForm = () => show("form-view", editing === null ? "新しいお知らせ" : "お知らせを直す");
$("fix").addEventListener("click", toForm);
$("back").addEventListener("click", () => {
  say("");
  if ($("form-view").hidden) toForm();
  else { editing = null; show("list-view", "お知らせ投稿"); }
});

load().catch((err) => { $("items").innerHTML = ""; fail(err); });
