import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { apply, byText, clean, stringify } from "../src/news.mjs";
import { card } from "../src/card.client.mjs";
import { signedIn } from "../src/access.mjs";

const root = fileURLToPath(new URL("../../../", import.meta.url));
const text = readFileSync(`${root}data/news.json`, "utf8");
const ctx = { apps: ["shinen"], web: ["memoris"], now: new Date("2027-01-02T16:00:00Z") }; // 日本時間では 1月3日
const ok = { type: "info", title: "題", text: "本文" };

test("今の news.json は、読んで書いても変わらない", () => assert.equal(stringify(JSON.parse(text)), text));

test("日付は日本時間。空の項目は書かない", () => {
  const { item, errors } = clean({ ...ok, link: "", link_label: "見る", extra: 1 }, ctx);
  assert.deepEqual(errors, {});
  assert.deepEqual(item, { date: "2027-01-03", type: "info", title: "題", text: "本文" });
});
test("予約は開始日の日付になる", () => assert.equal(clean({ ...ok, start: "2027-02-01" }, ctx).item.date, "2027-02-01"));
test("間違いを見つける", () => {
  const bad = (x) => Object.keys(clean({ ...ok, ...x }, ctx).errors);
  assert.deepEqual(bad({ title: " " }), ["title"]);
  assert.deepEqual(bad({ title: "あ".repeat(81) }), ["title"]);
  for (const link of ["javascript:alert(1)", "http://a.com", "https://u:p@a.com", "abc"]) assert.deepEqual(bad({ link }), ["link"], link);
  assert.deepEqual(bad({ x: "https://example.com/" }), ["x"]);
  assert.deepEqual(bad({ app: "nai" }), ["target"]);
  assert.deepEqual(bad({ app: "shinen", web: "memoris" }), ["target"]);
  assert.deepEqual(bad({ start: "2027-02-30" }), ["start"]);
  assert.deepEqual(bad({ start: "2027-02-03", until: "2027-02-01" }), ["until"]);
  assert.deepEqual(bad({ steps: Array(7).fill("a") }), ["steps"]);
});
test("訳のない文を、文ごとにまとめる", () => {
  assert.deepEqual(byText({ en: ["あ", "い"], ko: ["い"], "zh-Hans": [] }), [{ text: "あ", langs: ["en"] }, { text: "い", langs: ["en", "ko"] }]);
  assert.deepEqual(byText({ en: [], ko: [] }), []);
});
test("追加・更新・削除", () => {
  const l = [{ title: "a" }, { title: "b" }];
  assert.deepEqual(apply(l, { action: "add", item: { title: "c" } }).map((n) => n.title), ["c", "a", "b"]);
  assert.deepEqual(apply(l, { action: "update", index: 1, item: { title: "c" } }).map((n) => n.title), ["a", "c"]);
  assert.deepEqual(apply(l, { action: "delete", index: 0 }).map((n) => n.title), ["b"]);
  assert.throws(() => apply(l, { action: "delete", index: 2 }));
  assert.equal(l.length, 2);
});

test("見本のカードは、ホームページのカードと同じ HTML", () => {
  const list = [...JSON.parse(text), { date: "2027-01-01", type: "info", title: `<b>"&'`, text: "x", link: "https://x.com/a", closed: true }];
  const py = `
import json,sys
sys.dont_write_bytecode=True
sys.path.insert(0,"tools")
import build
build.STORE.update(json.load(open("data/store.json")))
build.WEB.update({w["slug"]:w for w in json.load(open("data/projects.json"))["web"]})
print(json.dumps([[build.news_icon(n),build.news_card(n,build.STORE,"S/")] for n in json.load(sys.stdin)]))`;
  const want = JSON.parse(execFileSync("python3", ["-c", py], { cwd: root, input: JSON.stringify(list), encoding: "utf8" }));
  const flat = (s) => s.replace(/\s*\n\s*/g, "");
  list.forEach((n, i) => assert.equal(flat(card(n, want[i][0], "S/")), flat(want[i][1]), n.title));
});

test("ログインの確認：本人だけ通す", async () => {
  const algo = { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]) };
  const [good, other] = await Promise.all([1, 2].map(() => crypto.subtle.generateKey(algo, true, ["sign", "verify"])));
  const jwk = { ...(await crypto.subtle.exportKey("jwk", good.publicKey)), kid: "k" };
  const env = { ACCESS_TEAM: "t.example", ACCESS_AUD: "aud", ADMIN_EMAIL: "me@example.com" };
  const base = { iss: "https://t.example", aud: ["aud"], exp: Date.now() / 1000 + 60, email: "Me@example.com" };
  const b64 = (v) => Buffer.from(v).toString("base64url");
  const run = async (claims = {}, { key = good, head = {}, e = env } = {}) => {
    const body = `${b64(JSON.stringify({ alg: "RS256", kid: "k", ...head }))}.${b64(JSON.stringify({ ...base, ...claims }))}`;
    const sig = await crypto.subtle.sign(algo.name, key.privateKey, Buffer.from(body));
    return signedIn(new Request("https://a.example", { headers: { "Cf-Access-Jwt-Assertion": `${body}.${b64(sig)}` } }), e, async (_, kid) => (kid === "k" ? jwk : undefined));
  };
  assert.equal(await run(), true);
  assert.equal(await run({ email: "you@example.com" }), false);
  const two = { e: { ...env, ADMIN_EMAIL: "me@example.com, Sub@example.com" } };
  assert.equal(await run({}, two), true);
  assert.equal(await run({ email: "sub@example.com" }, two), true);
  for (const email of ["you@example.com", "me@example.com, sub@example.com", "", undefined]) assert.equal(await run({ email }, two), false);
  assert.equal(await run({ email: "" }, { e: { ...env, ADMIN_EMAIL: " , " } }), false);
  assert.equal(await run({ exp: 1 }), false);
  assert.equal(await run({ aud: ["other"] }), false);
  assert.equal(await run({ iss: "https://evil.example" }), false);
  assert.equal(await run({}, { key: other }), false);
  assert.equal(await run({}, { head: { alg: "none" } }), false);
  assert.equal(await run({}, { head: { kid: "z" } }), false);
  for (const k of Object.keys(env)) assert.equal(await run({}, { e: { ...env, [k]: "" } }), false, k);
  assert.equal(await signedIn(new Request("https://a.example"), env), false);
});
