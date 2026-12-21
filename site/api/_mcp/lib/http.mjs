// Node-style (req, res) handler shared by Vercel (api/mcp.mjs) and the local server (server.mjs).
import { handleMessage, discovery, SUPPORTED_VERSIONS } from "./mcp.mjs";

const MAX_BODY = 256 * 1024;
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "content-type, accept, authorization, mcp-protocol-version, mcp-session-id, last-event-id",
  "access-control-expose-headers": "mcp-session-id, mcp-protocol-version",
  "access-control-max-age": "86400",
};
function send(res, status, body, extra) {
  const headers = { ...CORS, ...(extra || {}) };
  if (body === undefined) { res.writeHead(status, headers); res.end(); return; }
  const text = typeof body === "string" ? body : JSON.stringify(body);
  headers["content-type"] = headers["content-type"] || "application/json; charset=utf-8";
  headers["content-length"] = Buffer.byteLength(text);
  res.writeHead(status, headers); res.end(text);
}
async function readBody(req) {
  if (req.body !== undefined && req.body !== null) { // Vercel pre-parses
    if (Buffer.isBuffer(req.body)) return req.body.toString("utf8");
    return typeof req.body === "string" ? req.body : JSON.stringify(req.body);
  }
  const chunks = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > MAX_BODY) throw Object.assign(new Error("Request body too large"), { status: 413 }); chunks.push(c); }
  return Buffer.concat(chunks).toString("utf8");
}

export async function handleHttp(req, res) {
  try {
    if (req.method === "OPTIONS") return send(res, 204);
    const accept = String(req.headers.accept || "");
    if (req.method === "GET" || req.method === "HEAD") {
      // Streamable HTTP: a client probing for a server->client SSE stream gets 405 (this server never pushes).
      if (accept.includes("text/event-stream") && !accept.includes("application/json") && !accept.includes("text/html") && !accept.includes("*/*"))
        return send(res, 405, { error: "This server does not offer an SSE stream. POST JSON-RPC messages to this URL." }, { allow: "GET, POST, OPTIONS" });
      const proto = String(req.headers["x-forwarded-proto"] || "http").split(",")[0], host = req.headers["x-forwarded-host"] || req.headers.host || "localhost";
      const url = String(req.url || "/").split("?")[0];
      return send(res, 200, discovery(proto + "://" + host + (url === "/" ? "/api/mcp" : url)), { "cache-control": "public, max-age=300" });
    }
    if (req.method !== "POST") return send(res, 405, { error: "Method not allowed" }, { allow: "GET, POST, OPTIONS" });

    const ver = req.headers["mcp-protocol-version"];
    if (ver && !SUPPORTED_VERSIONS.includes(String(ver)))
      return send(res, 400, { jsonrpc: "2.0", id: null, error: { code: -32600, message: "Unsupported MCP-Protocol-Version: " + ver + ". Supported: " + SUPPORTED_VERSIONS.join(", ") } });

    let raw;
    try { raw = await readBody(req); }
    catch (e) { return send(res, e.status || 400, { jsonrpc: "2.0", id: null, error: { code: -32600, message: e.message } }); }
    let payload;
    try { payload = JSON.parse(raw); }
    catch { return send(res, 400, { jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error: body is not valid JSON" } }, { "cache-control": "no-store" }); }

    const noStore = { "cache-control": "no-store" };
    if (Array.isArray(payload)) {
      if (!payload.length) return send(res, 400, { jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request: empty batch" } }, noStore);
      const out = payload.map(handleMessage).filter((x) => x !== null);
      return out.length ? send(res, 200, out, noStore) : send(res, 202, undefined, noStore);
    }
    const out = handleMessage(payload);
    if (out === null) return send(res, 202, undefined, noStore);
    return send(res, 200, out, noStore);
  } catch (e) {
    return send(res, 500, { jsonrpc: "2.0", id: null, error: { code: -32603, message: "Internal error" } });
  }
}
