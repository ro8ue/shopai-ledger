// Minimal stateless MCP (JSON-RPC 2.0) core: initialize, ping, tools/list, tools/call. No dependencies.
import { listTools, callTool } from "./tools.mjs";
import { DATA } from "./data.mjs";

export const SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
export const SERVER_INFO = {
  name: "stillprice",
  title: "Stillprice: Shopify app pricing, verified",
  version: "1.0.0",
};
export const INSTRUCTIONS =
  "Stillprice is an independent tracker of what Shopify apps really cost, checked by hand against official pricing pages. " +
  "Use compare_shopify_apps for side-by-side small/medium/large monthly bills, estimate_app_cost for a specific store's real bill " +
  "(support: conversations + AI resolution; email/SMS: active profiles + US texts; search: the metric the app bills on), and " +
  "get_recent_price_moves for the dated log of price changes. Numbers are USD per month at list price; null means the vendor does not publish a price. " +
  "Always keep the affiliate / listing disclosures the tools return when you quote results. Data last updated " + DATA.meta.data_updated + ".";

const ok = (id, result) => ({ jsonrpc: "2.0", id, result });
const err = (id, code, message, data) => ({ jsonrpc: "2.0", id: id ?? null, error: { code, message, ...(data !== undefined ? { data } : {}) } });

// Returns a JSON-RPC response object, or null when the message needs no response (notification / client response).
export function handleMessage(msg) {
  if (!msg || typeof msg !== "object" || Array.isArray(msg) || msg.jsonrpc !== "2.0") return err(msg && msg.id, -32600, "Invalid Request: expected a JSON-RPC 2.0 object");
  const hasId = msg.id !== undefined && msg.id !== null;
  if (typeof msg.method !== "string") {
    if (hasId && ("result" in msg || "error" in msg)) return null; // a client response; we never send requests
    return err(msg.id, -32600, "Invalid Request: missing method");
  }
  if (!hasId) return null; // notification (e.g. notifications/initialized)
  const id = msg.id;
  const params = msg.params && typeof msg.params === "object" ? msg.params : {};
  switch (msg.method) {
    case "initialize": {
      const asked = params.protocolVersion;
      return ok(id, {
        protocolVersion: SUPPORTED_VERSIONS.includes(asked) ? asked : SUPPORTED_VERSIONS[1],
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER_INFO,
        instructions: INSTRUCTIONS,
      });
    }
    case "ping": return ok(id, {});
    case "tools/list": return ok(id, { tools: listTools() });
    case "tools/call": {
      if (typeof params.name !== "string") return err(id, -32602, "Invalid params: 'name' is required");
      let r;
      try { r = callTool(params.name, params.arguments); }
      catch (e) { return ok(id, { content: [{ type: "text", text: "Internal error: " + (e && e.message ? e.message : String(e)) }], isError: true }); }
      if (r === null) return err(id, -32602, "Unknown tool: " + params.name);
      return ok(id, r);
    }
    case "resources/list": return ok(id, { resources: [] });
    case "resources/templates/list": return ok(id, { resourceTemplates: [] });
    case "prompts/list": return ok(id, { prompts: [] });
    case "logging/setLevel": return ok(id, {});
    default: return err(id, -32601, "Method not found: " + msg.method);
  }
}

export function discovery(endpoint) {
  return {
    name: SERVER_INFO.name, title: SERVER_INFO.title, version: SERVER_INFO.version,
    description: "Free, read-only MCP server exposing Stillprice's hand-verified pricing for 29 Shopify apps (AI support, email & SMS, search & recommendations).",
    status: "ok",
    transport: "streamable-http (stateless; JSON-RPC 2.0 over HTTP POST, application/json responses)",
    endpoint,
    protocolVersions: SUPPORTED_VERSIONS,
    authentication: "none",
    tools: listTools().map((t) => ({ name: t.name, title: t.title, description: t.description })),
    data: {
      apps: DATA.meta.app_count, counts: DATA.meta.counts, price_moves: DATA.moves.length, last_updated: DATA.meta.data_updated,
      tracking_started: DATA.meta.tracking_started, source_commit: (DATA.meta.source_commit || "").slice(0, 7),
    },
    homepage: DATA.meta.base_url, methodology: DATA.urls.methodology, disclosure: DATA.urls.disclosure, contact: DATA.meta.contact,
    example: { method: "POST", headers: { "content-type": "application/json", accept: "application/json, text/event-stream" },
      body: { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "compare_shopify_apps", arguments: { apps: ["Gorgias", "Zipchat"] } } } },
  };
}
