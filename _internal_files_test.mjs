// Run: node --test _internal_files_test.mjs
import test from "node:test";
import assert from "node:assert";
import lock from "./netlify/edge-functions/internal-files.js";

let secret = "example";
globalThis.Netlify = { env: { get: () => secret } };
const ask = async (path, password) => {
  const headers = password === undefined ? {} : { authorization: "Basic " + btoa("team:" + password) };
  const r = await lock(new Request("https://site.test" + path, { headers }), { next: async () => new Response("notes") });
  return r ? r.status : "public";
};

test("internal files need the password", async () => {
  for (const p of ["/README.md", "/readme.md", "/README%2Emd", "/README.md/", "//README.md", "/build.py", "/_pricing.json", "/%5Fshell.py", "/_demo_body", "/PREVIEW-README.txt", "/vercel.json", "/netlify/edge-functions/internal-files.js"]) {
    assert.strictEqual(await ask(p), 401, p);
    assert.strictEqual(await ask(p, "wrong"), 401, p);
    assert.strictEqual(await ask(p, "example"), 200, p);
  }
});
test("website pages stay open", async () => {
  for (const p of ["/", "/pricing", "/pricing.html", "/pricing.js", "/brand.css", "/user-delete-request", "/faq", "/robots.txt"]) assert.strictEqual(await ask(p), "public", p);
});
test("locked when no password is set", async () => {
  secret = undefined;
  assert.strictEqual(await ask("/README.md"), 401);
  assert.strictEqual(await ask("/README.md", ""), 401);
  assert.strictEqual(await ask("/README.md", "undefined"), 401);
});
