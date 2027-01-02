// 手元で試すための、GitHub の代わり。data/ の写しをメモリーに持つだけで、ファイルも GitHub も変えない
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const root = new URL("../../../", import.meta.url);
const files = Object.fromEntries(["data/news.json", "data/projects.json", "data/untranslated.json"].map((p) => [p, readFileSync(new URL(p, root))]));
const sha = (b) => createHash("sha1").update(`blob ${b.length}\0`).update(b).digest("hex");

createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://x").pathname).split("/contents/")[1];
  const send = (s, b) => res.writeHead(s, { "Content-Type": "application/json" }).end(JSON.stringify(b));
  if (!files[path]) return send(404, {});
  if (req.method === "GET") return send(200, { sha: sha(files[path]), content: files[path].toString("base64").replace(/.{60}/g, "$&\n") });
  let raw = "";
  for await (const c of req) raw += c;
  const body = JSON.parse(raw);
  if (body.sha !== sha(files[path])) return send(409, {});
  files[path] = Buffer.from(body.content, "base64");
  console.log("保存:", body.message);
  send(200, { content: { sha: sha(files[path]) } });
}).listen(8788, "127.0.0.1");
