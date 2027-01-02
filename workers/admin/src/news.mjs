// data/news.json の中身の確認と書き換え
const LIMITS = { title: 80, text: 400, link_label: 30, note: 200 };
const ORDER = ["date", "start", "until", "type", "app", "web", "title", "text", "steps", "note", "link", "link_label", "video", "x", "closed"];

const line = (v) => String(v ?? "").replace(/\s*[\r\n]+\s*/g, "").replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, " ").trim();

export const today = (now = new Date()) => now.toLocaleDateString("sv-SE", { timeZone: "Asia/Tokyo" });

const isDate = (v) => /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;

function isUrl(v) {
  try {
    const u = new URL(v);
    return u.protocol === "https:" && !u.username && !u.password && u.hostname.includes(".");
  } catch {
    return false;
  }
}

// 入力を整えて、{ item, errors: {項目: 説明} } を返す
export function clean(src, { apps, web, now }) {
  const s = src && typeof src === "object" ? src : {};
  const d = {};
  const errors = {};
  for (const k of ["title", "text", "link", "link_label", "video", "x", "note", "start", "until", "date"]) d[k] = line(s[k]);
  d.type = s.type === "campaign" ? "campaign" : "info";

  for (const [k, label] of [["title", "タイトル"], ["text", "本文"]]) if (!d[k]) errors[k] = `${label}を入れてください`;
  for (const [k, max] of Object.entries(LIMITS)) if ([...d[k]].length > max) errors[k] = `${max}文字までにしてください（今は${[...d[k]].length}文字）`;
  for (const k of ["link", "video", "x"]) if (d[k] && !isUrl(d[k])) errors[k] = "https:// で始まるURLを入れてください";
  if (d.x && !errors.x && !/^(www\.)?(x|twitter)\.com$/.test(new URL(d.x).hostname)) errors.x = "X のポストのURLを入れてください";
  for (const k of ["start", "until", "date"]) if (d[k] && !isDate(d[k])) errors[k] = "日付が正しくありません";
  if (d.start && d.until && !errors.start && !errors.until && d.until < d.start) errors.until = "終了日は開始日より後にしてください";

  const app = line(s.app);
  const site = line(s.web);
  if (app && site) errors.target = "対象は1つだけ選んでください";
  if (app && !apps.includes(app)) errors.target = "対象のアプリが見つかりません";
  if (site && !web.includes(site)) errors.target = "対象のサービスが見つかりません";
  if (app) d.app = app;
  if (site) d.web = site;

  const steps = (Array.isArray(s.steps) ? s.steps : []).map(line).filter(Boolean);
  if (steps.length > 6 || steps.some((x) => [...x].length > 80)) errors.steps = "参加方法は6行まで、1行80文字までにしてください";
  if (steps.length) d.steps = steps;
  if (s.closed === true) d.closed = true;

  const t = today(now);
  d.date ||= d.start > t ? d.start : t;
  if (!d.link) delete d.link_label;
  const item = {};
  for (const k of ORDER) if (d[k] !== undefined && d[k] !== "") item[k] = d[k];
  return { item, errors };
}

// 一覧に変更を加えた新しい一覧を返す
export function apply(list, { action, index, item }) {
  const next = [...list];
  if (action === "add") return [item, ...next];
  if (!Number.isInteger(index) || index < 0 || index >= next.length) throw new Error("index");
  if (action === "delete") next.splice(index, 1);
  else if (action === "update") next[index] = item;
  else throw new Error("action");
  return next;
}

// 今までと同じ見た目（字下げ2、steps は1行）で書き出す
export const stringify = (list) =>
  JSON.stringify(list, null, 2).replace(/"steps": \[\n([\s\S]*?)\n\s*\]/g, (_, b) => `"steps": [${b.split("\n").map((x) => x.trim()).join(" ")}]`) + "\n";

// { 言語: [文] } を、文ごとに「どの言語の訳がないか」へまとめる
export function byText(missing) {
  const texts = new Map();
  for (const [lang, list] of Object.entries(missing)) for (const t of list) texts.set(t, [...(texts.get(t) || []), lang]);
  return [...texts].map(([text, langs]) => ({ text, langs }));
}
