// Cloudflare Access が付ける署名（JWT）を確かめる。設定が足りないときは誰も通さない
let cache = { at: 0, keys: [] };

const bytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const json = (s) => JSON.parse(new TextDecoder().decode(bytes(s)));

async function findKey(team, kid) {
  const hit = cache.keys.find((k) => k.kid === kid);
  if (hit && Date.now() - cache.at < 3600_000) return hit;
  const r = await fetch(`https://${team}/cdn-cgi/access/certs`);
  if (!r.ok) throw new Error(`certs ${r.status}`);
  cache = { at: Date.now(), keys: (await r.json()).keys };
  return cache.keys.find((k) => k.kid === kid);
}

export async function signedIn(request, env, getKey = findKey) {
  const { ACCESS_TEAM: team, ACCESS_AUD: aud, ADMIN_EMAIL: admin } = env;
  // ADMIN_EMAIL は、カンマ区切りで複数書ける
  const admins = String(admin || "").toLowerCase().split(",").map((x) => x.trim()).filter(Boolean);
  if (!team || !aud || !admins.length) return false;
  try {
    const [h, p, sig] = (request.headers.get("Cf-Access-Jwt-Assertion") || "").split(".");
    if (!sig) {
      console.warn("access refused: no token");
      return false;
    }
    const head = json(h);
    if (head.alg !== "RS256") {
      console.warn("access refused: alg");
      return false;
    }
    const jwk = await getKey(team, head.kid);
    if (!jwk) {
      console.warn("access refused: key");
      return false;
    }
    const algo = { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" };
    const key = await crypto.subtle.importKey("jwk", { kty: jwk.kty, n: jwk.n, e: jwk.e }, algo, false, ["verify"]);
    if (!(await crypto.subtle.verify(algo, key, bytes(sig), new TextEncoder().encode(`${h}.${p}`)))) {
      console.warn("access refused: signature");
      return false;
    }
    const c = json(p);
    const now = Date.now() / 1000;
    const ok = {
      iss: c.iss === `https://${team}`,
      aud: [c.aud].flat().includes(aud),
      time: c.exp > now && !(c.nbf > now + 60),
      email: typeof c.email === "string" && admins.includes(c.email.toLowerCase()),
    };
    const pass = Object.values(ok).every(Boolean);
    // 断った理由は項目名だけ残す（メールアドレスや署名は書かない）
    if (!pass) console.warn(`access refused: ${Object.keys(ok).filter((k) => !ok[k]).join(",")}`);
    return pass;
  } catch (err) {
    console.error("access check failed", err.message);
    return false;
  }
}
