import { DatabaseSync } from "node:sqlite";
import worker from "../_worker.js";
const sql = new DatabaseSync(":memory:");
const stmt = q => { let args = []; const o = { bind: (...a) => (args = a, o),
  first: async () => sql.prepare(q).get(...args) ?? null,
  all: async () => ({ results: sql.prepare(q).all(...args) }),
  run: async () => (sql.prepare(q).run(...args), {}) , _q: q, _a: () => args }; return o; };
const DB = { prepare: stmt, batch: async list => { for (const s of list) await s.run(); } };
let aiCalls = 0, mode = "ok";
globalThis.fetch = async (u, o) => {
  const j = (b, s = 200, h = {}) => new Response(JSON.stringify(b), { status: s, headers: h });
  if (u.includes("esearch.fcgi")) return j({ esearchresult: { idlist: ["1", "2"] } });
  if (u.includes("esummary.fcgi")) return j({ result: { 1: { name: "GENEA" }, 2: { name: "GENEB" } } });
  if (u.includes("uniprot")) return j({ results: [{ comments: [{ commentType: "FUNCTION", texts: [{ value: "does things" }] }] }] });
  if (u.includes("europepmc")) return j({ resultList: { result: [{ pmid: "11", title: "<b>T</b>", abstractText: "a" }] } });
  if (u.endsWith("/models")) return j({ data: [{ id: "openai/gpt-oss-120b" }] });
  if (u.includes("chat/completions")) { aiCalls++; if (mode === "limit") return new Response("{}", { status: 429, headers: { "retry-after": "120" } }); return j({ choices: [{ message: { content: "Function. PMID:11 and PMID:999" } }] }); }
  return new Response("static " + u);
};
const env = { DB, OWNER_TOKEN: "test-owner-token-not-real", GROQ_API_KEY: "g", ASSETS: { fetch: async r => new Response("asset") } };
const call = async (path, method = "GET", token) => { const r = await worker.fetch(new Request("https://x.dev" + path, { method, headers: token ? { authorization: "Bearer " + token } : {} }), env); return [r.status, await r.text()]; };
const out = [];
out.push(["asset served", (await call("/"))[1] === "asset"]);
let r = await call("/api/health"); out.push(["health shows groq, never keys", r[1].includes('"groq"') && !r[1].includes("test-owner-token-not-real") && !r[1].includes('"g"')]);
r = await call("/api/research/step", "POST"); out.push(["no token rejected", r[0] === 401]);
r = await call("/api/research/step", "POST", "wrong"); out.push(["wrong token rejected", r[0] === 401]);
r = await call("/api/research/step", "GET", "test-owner-token-not-real"); out.push(["GET not allowed for step", r[0] === 404]);
r = await call("/api/research/step", "POST", "test-owner-token-not-real"); const s1 = JSON.parse(r[1]); out.push(["step saves note", s1.status === "saved" && s1.gene === "GENEA" && s1.flagged[0] === "999"]);
r = await call("/api/research/step", "POST", "test-owner-token-not-real"); const s2 = JSON.parse(r[1]); out.push(["next gene", s2.gene === "GENEB"]);
mode = "limit"; sql.exec("DELETE FROM notes"); sql.exec("DELETE FROM cooldown"); sql.exec("DELETE FROM state");
r = await call("/api/research/step", "POST", "test-owner-token-not-real"); const s3 = JSON.parse(r[1]); out.push(["rate limit rests, gene not lost", s3.status === "resting" && s3.gene === "GENEA" && sql.prepare("SELECT value FROM state WHERE key='batch_9606'").get().value.includes("GENEA")]);
r = await call("/api/research/step", "POST", "test-owner-token-not-real"); out.push(["cooldown honoured (no extra AI call)", aiCalls === 3 && JSON.parse(r[1]).status === "resting"]);
mode = "ok"; sql.exec("DELETE FROM cooldown");
r = await call("/api/research/step", "POST", "test-owner-token-not-real"); out.push(["resumes after limit", JSON.parse(r[1]).status === "saved"]);
r = await call("/api/notes"); const n = JSON.parse(r[1]).notes; out.push(["public notes list", n.length === 1 && n[0].status === "AI Generated" && n[0].flagged[0] === "999"]);
r = await call("/api/research/step?tax=1234", "POST", "test-owner-token-not-real"); out.push(["unsupported organism", JSON.parse(r[1]).status === "error"]);
const noDb = await worker.fetch(new Request("https://x.dev/api/health"), { ASSETS: env.ASSETS }); out.push(["no database gives clear error", noDb.status === 503]);
for (const [k, v] of out) console.log(v ? "PASS" : "FAIL", k);
const ok = out.every(x => x[1]); console.log(ok ? "ALL PASSED" : "SOME FAILED"); process.exit(ok ? 0 : 1);
