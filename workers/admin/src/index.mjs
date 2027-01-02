// お知らせの投稿ページ。GitHub の data/news.json を書き換えると、GitHub Actions がホームページを作り直す
import PAGE from "./page.html";
import STYLE from "./style.css";
import APP from "./app.client.mjs";
import CARD from "./card.client.mjs";
import { signedIn } from "./access.mjs";
import { apply, byText, clean, stringify } from "./news.mjs";

const FILES = {
  "/": [PAGE, "text/html"],
  "/style.css": [STYLE, "text/css"],
  "/app.client.mjs": [APP, "text/javascript"],
  "/card.client.mjs": [CARD, "text/javascript"],
};

class Failure extends Error {
  constructor(status, code) {
    super(code);
    this.status = status;
  }
}

async function github(env, path, init = {}) {
  let r;
  try {
    r = await fetch(`${env.GITHUB_API}/repos/${env.REPO}/contents/${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "tiritara-admin",
      },
    });
  } catch {
    throw new Failure(502, "github");
  }
  if (r.ok) return r.json();
  console.error("github", init.method || "GET", path, r.status);
  if (r.status === 401) throw new Failure(502, "token");
  if (r.status === 403 || r.status === 404) throw new Failure(502, "permission");
  // 409・422：読んだあとに、ほかの場所でファイルが変わっていた
  if (init.method === "PUT" && (r.status === 409 || r.status === 422)) throw new Failure(409, "changed");
  throw new Failure(502, "github");
}

async function read(env, path) {
  const f = await github(env, `${path}?ref=${env.BRANCH}`);
  const text = new TextDecoder().decode(Uint8Array.from(atob(f.content.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
  return { sha: f.sha, data: JSON.parse(text) };
}

async function load(env) {
  const [news, projects] = await Promise.all([read(env, "data/news.json"), read(env, "data/projects.json")]);
  return {
    sha: news.sha,
    news: news.data,
    apps: projects.data.apps.map((a) => ({ slug: a.slug, name: a.name, icon: `assets/apps/${a.slug}/icon.webp` })),
    web: projects.data.web.map((w) => ({ slug: w.slug, name: w.name, icon: w.icon || "" })),
  };
}

// 訳のない文（tools/build.py が書き出す）。読めなくても、お知らせは出せるようにする
async function untranslated(env) {
  try {
    return byText((await read(env, "data/untranslated.json")).data);
  } catch (err) {
    console.error("untranslated", err.message);
    return null;
  }
}

const VERB = { add: "追加", update: "更新", delete: "削除" };

async function save(env, body) {
  const { action, index, sha } = body;
  if (!Object.hasOwn(VERB, action)) throw new Failure(400, "action");
  const now = await load(env);
  if (sha !== now.sha) throw new Failure(409, "changed");
  if (action !== "add" && !now.news[index]) throw new Failure(400, "index");
  let item = now.news[index];
  if (action !== "delete") {
    const r = clean(body.item, { apps: now.apps.map((a) => a.slug), web: now.web.map((w) => w.slug) });
    if (Object.keys(r.errors).length) return { status: 400, body: { error: "invalid", fields: r.errors } };
    item = r.item;
  }
  const news = apply(now.news, { action, index, item });
  const raw = new TextEncoder().encode(stringify(news));
  const done = await github(env, "data/news.json", {
    method: "PUT",
    body: JSON.stringify({
      message: `お知らせを${VERB[action]}: ${item.title}`,
      content: btoa(Array.from(raw, (b) => String.fromCharCode(b)).join("")),
      sha: now.sha,
      branch: env.BRANCH,
      committer: { name: "tiritara.dev", email: "tiritara.dev@gmail.com" },
    }),
  });
  return { status: 200, body: { ...now, sha: done.content.sha, news, item } };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    // DEV は手元で試すときだけ付ける。localhost 以外では効かない
    const dev = env.DEV === "1" && ["localhost", "127.0.0.1"].includes(url.hostname);
    const headers = {
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex, nofollow",
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
      "Content-Security-Policy": `default-src 'none'; script-src 'self'; style-src 'self' ${env.SITE}; img-src ${env.SITE}; connect-src 'self' ${env.SITE}; manifest-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'`,
    };
    const reply = (status, body) => Response.json(body, { status, headers });
    if (!dev && !(await signedIn(request, env))) return new Response("ログインが必要です", { status: 403, headers });

    try {
      if (request.method === "GET") {
        if (Object.hasOwn(FILES, url.pathname)) {
          const [body, type] = FILES[url.pathname];
          return new Response(body.replaceAll("__SITE__", env.SITE), { headers: { ...headers, "Content-Type": `${type}; charset=utf-8` } });
        }
        if (url.pathname === "/manifest.webmanifest") {
          return Response.json(
            { name: "お知らせ投稿", short_name: "お知らせ投稿", start_url: "/", display: "standalone", background_color: "#07080d", theme_color: "#07080d", icons: [{ src: `${env.SITE}tiritara_logo_t.png`, sizes: "any", type: "image/png" }] },
            { headers: { ...headers, "Content-Type": "application/manifest+json" } },
          );
        }
        if (url.pathname === "/api/news") {
          const [data, missing] = await Promise.all([load(env), untranslated(env)]);
          return reply(200, { ...data, untranslated: missing, site: env.SITE, dev });
        }
      }
      if (request.method === "POST" && url.pathname === "/api/news") {
        // ほかのサイトから勝手に送らせない
        if (request.headers.get("Origin") !== url.origin) return reply(403, { error: "origin" });
        if (!(request.headers.get("Content-Type") || "").startsWith("application/json")) return reply(415, { error: "type" });
        const raw = await request.text();
        if (raw.length > 20000) return reply(413, { error: "too_large" });
        let body;
        try {
          body = JSON.parse(raw);
        } catch {
          return reply(400, { error: "json" });
        }
        const r = await save(env, body ?? {});
        return reply(r.status, r.body);
      }
      return reply(404, { error: "not_found" });
    } catch (err) {
      if (err instanceof Failure) return reply(err.status, { error: err.message });
      console.error("failed", err.message);
      return reply(500, { error: "server" });
    }
  },
};
