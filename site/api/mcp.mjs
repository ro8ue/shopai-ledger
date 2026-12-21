// Vercel Serverless Function: https://<your-domain>/api/mcp  (Streamable HTTP MCP, JSON-RPC 2.0 over POST)
import { handleHttp } from "./_mcp/lib/http.mjs";
export default handleHttp;
export const config = { maxDuration: 10 };
