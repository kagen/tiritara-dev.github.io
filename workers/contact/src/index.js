// お問い合わせフォームの受付。控えを D1 に残してから、運営者にメールで知らせる
const PRODUCTS = { pitalog: "ピタログ（PITALOG）" };
const PCS = ["", "1〜10台", "11〜30台", "31〜50台", "51〜100台", "101台以上"];
const LIMITS = { company: 100, name: 60, email: 200, message: 2000 };

const oneLine = (v) => String(v ?? "").replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, " ").trim();
const multiLine = (v) =>
  String(v ?? "").replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, " ").trim();

export function validate(input) {
  const src = input && typeof input === "object" ? input : {};
  const d = {
    product: oneLine(src.product),
    company: oneLine(src.company),
    name: oneLine(src.name),
    email: oneLine(src.email),
    pcs: oneLine(src.pcs),
    message: multiLine(src.message),
  };
  const bad = [];
  if (!Object.hasOwn(PRODUCTS, d.product)) bad.push("product");
  for (const k of ["company", "name", "email"]) if (!d[k]) bad.push(k);
  for (const [k, max] of Object.entries(LIMITS)) if (d[k].length > max && !bad.includes(k)) bad.push(k);
  if (d.email && !/^[^\s@<>,;:"()]+@[^\s@<>,;:"()]+\.[^\s@<>,;:"()]+$/.test(d.email) && !bad.includes("email")) bad.push("email");
  if (!PCS.includes(d.pcs)) bad.push("pcs");
  return { data: d, bad };
}

async function human(token, env) {
  if (typeof token !== "string" || !token || token.length > 2048) return false;
  const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ secret: env.TURNSTILE_SECRET, response: token }),
  });
  return (await r.json()).success === true;
}

async function notify(row, env) {
  const when = new Date(row.created_at).toLocaleString("ja-JP", { timeZone: "Asia/Tokyo" });
  await env.EMAIL.send({
    from: { email: env.MAIL_FROM, name: "tiritara.dev お問い合わせ" },
    to: env.MAIL_TO,
    replyTo: row.email,
    subject: `【${PRODUCTS[row.product]}】${row.company} 様からのお問い合わせ`,
    text: [
      "ホームページのフォームから、お問い合わせが届きました。",
      "このメールに返信すると、お客様に直接届きます。",
      "",
      `製品：${PRODUCTS[row.product]}`,
      `会社名：${row.company}`,
      `お名前：${row.name}`,
      `メール：${row.email}`,
      `PCの台数：${row.pcs || "（未選択）"}`,
      `受付日時：${when}`,
      "",
      "ご相談内容：",
      row.message || "（記入なし）",
    ].join("\n"),
  });
  await env.DB.prepare("UPDATE inquiries SET mailed = 1 WHERE id = ?").bind(row.id).run();
}

export default {
  async fetch(request, env, ctx) {
    const headers = { "Access-Control-Allow-Origin": env.ALLOWED_ORIGIN, Vary: "Origin", "Cache-Control": "no-store" };
    const reply = (status, body) => Response.json(body, { status, headers });

    if (new URL(request.url).pathname !== "/inquiry") return reply(404, { error: "not_found" });
    if (request.headers.get("Origin") !== env.ALLOWED_ORIGIN) return reply(403, { error: "origin" });
    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 204,
        headers: { ...headers, "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400" },
      });
    }
    if (request.method !== "POST") return reply(405, { error: "method" });

    try {
      const { success } = await env.LIMITER.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
      if (!success) return reply(429, { error: "too_many" });

      const raw = await request.text();
      if (raw.length > 12000) return reply(413, { error: "too_large" });
      let input;
      try {
        input = JSON.parse(raw);
      } catch {
        return reply(400, { error: "json" });
      }
      const { data, bad } = validate(input);
      if (bad.length) return reply(400, { error: "invalid", fields: bad });
      if (!(await human(input.token, env))) return reply(403, { error: "turnstile" });

      const row = { id: crypto.randomUUID(), created_at: new Date().toISOString(), ...data };
      await env.DB.prepare(
        "INSERT INTO inquiries (id, created_at, product, company, name, email, pcs, message) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
      )
        .bind(row.id, row.created_at, row.product, row.company, row.name, row.email, row.pcs, row.message)
        .run();
      // 控えは残っているので、メールの失敗はお客様に見せない（毎日の処理で再送する）
      ctx.waitUntil(notify(row, env).catch((err) => console.error("notify failed", row.id, err.code || err.message)));
      return reply(200, { ok: true });
    } catch (err) {
      console.error("inquiry failed", err.message);
      return reply(500, { error: "server" });
    }
  },

  async scheduled(_event, env) {
    const { results } = await env.DB.prepare("SELECT * FROM inquiries WHERE mailed = 0 ORDER BY created_at LIMIT 20").all();
    for (const row of results) {
      try {
        await notify(row, env);
      } catch (err) {
        console.error("retry failed", row.id, err.code || err.message);
      }
    }
    const limit = new Date(Date.now() - 365 * 86400000).toISOString();
    await env.DB.prepare("DELETE FROM inquiries WHERE created_at < ?").bind(limit).run();
  },
};
