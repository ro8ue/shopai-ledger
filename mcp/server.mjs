#!/usr/bin/env node
// Local server:  node server.mjs   (PORT=8787 HOST=127.0.0.1 by default)  ->  http://127.0.0.1:8787/api/mcp
import http from "node:http";
import { fileURLToPath } from "node:url";
import { handleHttp } from "../site/api/_mcp/lib/http.mjs";

export function createServer() {
  return http.createServer((req, res) => {
    const p = String(req.url || "/").split("?")[0];
    if (p === "/healthz") { res.writeHead(200, { "content-type": "text/plain" }); return res.end("ok\n"); }
    if (p === "/api/mcp" || p === "/mcp" || p === "/") return handleHttp(req, res);
    res.writeHead(404, { "content-type": "application/json" });
    res.end(JSON.stringify({ error: "Not found. The MCP endpoint is /api/mcp" }));
  });
}
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const port = Number(process.env.PORT || 8787), host = process.env.HOST || "127.0.0.1";
  createServer().listen(port, host, () => console.log("Stillprice MCP server listening on http://" + host + ":" + port + "/api/mcp"));
}
