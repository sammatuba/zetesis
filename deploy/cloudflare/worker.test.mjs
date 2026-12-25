import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "./worker.mjs";

const env = { UPSTREAM_ORIGIN: "https://openpaper-123.region.run.app" };
test("forwards only to configured origin, preserves credentials and streams", async () => {
  const original = globalThis.fetch;
  let seen;
  globalThis.fetch = async (request) => {
    seen = request;
    return new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode("stream")); c.close(); } }),
      { status: 200, headers: { "set-cookie": "session_token=abc; Secure; HttpOnly" } });
  };
  try {
    const request = new Request("https://papers.example.workers.dev//evil.example/path?q=1", {
      method: "POST", headers: { cookie: "session_token=abc", authorization: "Bearer token", "x-forwarded-host": "evil.example" },
      body: "body", duplex: "half" });
    const response = await worker.fetch(request, env);
    assert.equal(seen.url, "https://openpaper-123.region.run.app//evil.example/path?q=1");
    assert.equal(seen.headers.get("cookie"), "session_token=abc");
    assert.equal(seen.headers.get("authorization"), "Bearer token");
    assert.equal(seen.headers.get("x-forwarded-host"), "papers.example.workers.dev");
    assert.equal(seen.redirect, "manual");
    assert.equal(await seen.text(), "body");
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.match(response.headers.get("set-cookie"), /session_token/);
    assert.equal(await response.text(), "stream");
  } finally { globalThis.fetch = original; }
});
test("rewrites same-origin redirects, rejects invalid upstream", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response(null, { status: 307,
    headers: { location: env.UPSTREAM_ORIGIN + "/api/path/?x=1" } });
  try {
    const request = new Request("https://papers.example.workers.dev/api/path");
    const response = await worker.fetch(request, env);
    assert.equal(response.headers.get("location"), "https://papers.example.workers.dev/api/path/?x=1");
    assert.equal((await worker.fetch(request, { UPSTREAM_ORIGIN: "https://evil.example" })).status, 503);
  } finally { globalThis.fetch = original; }
});
test("sends every other hostname to the canonical one, without calling the upstream", async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; return new Response("ok"); };
  const canonicalEnv = { ...env, CANONICAL_HOST: "app.example.org" };
  try {
    const old = await worker.fetch(new Request("https://papers.example.workers.dev/projects/1?tab=read", {
      method: "POST", headers: { cookie: "session_token=abc" }, body: "body", duplex: "half" }), canonicalEnv);
    assert.equal(old.status, 308);
    assert.equal(old.headers.get("location"), "https://app.example.org/projects/1?tab=read");
    assert.equal(old.headers.get("set-cookie"), null);
    assert.equal(calls, 0);
    const slashes = await worker.fetch(new Request("https://papers.example.workers.dev//evil.example/x"), canonicalEnv);
    assert.equal(slashes.headers.get("location"), "https://app.example.org//evil.example/x");
    const served = await worker.fetch(new Request("https://app.example.org/login"), canonicalEnv);
    assert.equal(served.status, 200);
    assert.equal(calls, 1);
    assert.equal((await worker.fetch(new Request("https://app.example.org/"), { ...env, CANONICAL_HOST: "evil.example/@x" })).status, 503);
  } finally { globalThis.fetch = original; }
});

test("privacy headers survive responses, aliases, configuration errors and origin failure", async (t) => {
  const request = new Request("https://app.example.org/paper/share/excerpt");
  const mock = t.mock.method(globalThis, "fetch", async () => new Response("ok", {
    headers: { "content-security-policy": "default-src 'none'", "cache-control": "public" },
  }));
  const shared = await worker.fetch(request, env);
  assert.equal(shared.headers.get("content-security-policy"), "default-src 'none'");
  const login = await worker.fetch(new Request("https://app.example.org/login"), env);
  assert.equal(login.headers.get("x-robots-tag"), null);
  mock.mock.mockImplementation(async () => { throw new Error("internal details"); });
  const unavailable = await worker.fetch(request, env);
  assert.equal(unavailable.status, 502);
  assert.doesNotMatch(await unavailable.text(), /internal details/);
  for (const response of [shared, unavailable, await worker.fetch(request, {}),
    await worker.fetch(request, { ...env, CANONICAL_HOST: "new.example.org" })]) {
    assert.equal(response.headers.get("referrer-policy"), "no-referrer");
    assert.equal(response.headers.get("x-content-type-options"), "nosniff");
    assert.equal(response.headers.get("x-frame-options"), "SAMEORIGIN");
    assert.equal(response.headers.get("cdn-cache-control"), "no-store");
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.match(response.headers.get("x-robots-tag"), /noindex/);
    assert.ok(response.headers.get("content-security-policy"));
  }
});
