# ---- /mcp: human-facing page for the read-only Stillprice MCP server (exec'd by build.py after build_priceindex.py).
# Every number, tool name and schema comes from the MCP server's own source (site/api/_mcp/lib), read through node at build time.
import subprocess as _sp
MCP_FN = "mcp.html"
MCP_ENDPOINT = S["base_url"] + "/api/mcp"
MCP_REGISTRY_URL = "https://registry.modelcontextprotocol.io/v0.1/servers?search=com.stillprice"
MCP_GLAMA_URL = "https://glama.ai/mcp/connectors/com.stillprice/shopify-app-pricing"
MCP_REGISTRY_ID = json.load(open(R / "mcp/server.json"))["name"]
assert MCP_REGISTRY_ID == "com.stillprice/shopify-app-pricing"
_MCP_JS = """
import { listTools, callTool } from "./tools.mjs";
import { SUPPORTED_VERSIONS } from "./mcp.mjs";
import { DATA } from "./data.mjs";
const cmp = callTool("compare_shopify_apps", { apps: ["Gorgias", "Zipchat"] });
const est = callTool("estimate_app_cost", { app: "Gorgias", monthly_conversations: 1000 });
const mv = callTool("get_recent_price_moves", { limit: 1 });
console.log(JSON.stringify({ tools: listTools(), versions: SUPPORTED_VERSIONS, counts: DATA.meta.counts, apps: DATA.meta.app_count, moves: DATA.moves.length,
  updated: DATA.meta.data_updated, started: DATA.meta.tracking_started, cmp: cmp.structuredContent, cmpErr: cmp.isError, est: est.structuredContent, estErr: est.isError, mv: mv.structuredContent, mvErr: mv.isError }));
"""
_mcp = json.loads(_sp.run(["node", "--input-type=module", "-e", _MCP_JS], cwd=R / "site/api/_mcp/lib", capture_output=True, text=True, check=True).stdout)
assert not (_mcp["cmpErr"] or _mcp["estErr"] or _mcp["mvErr"])
MCP_TOOLS = {t["name"]: t for t in _mcp["tools"]}
assert list(MCP_TOOLS) == ["compare_shopify_apps", "estimate_app_cost", "get_recent_price_moves"]
assert _mcp["apps"] == 33 and _mcp["counts"] == {"support": 18, "search_recs": 11, "email_sms": 4} and _mcp["moves"] == 16
assert (len(A), len(SA)) == (18, 11)
MCP_UPDATED = _mcp["updated"]
_cmp = {a["slug"]: a["sample_bills_usd_per_month"] for a in _mcp["cmp"]["apps"]}
_cmp_line = lambda slug: " / ".join(m(_cmp[slug][z]["monthly_usd"]) for z in ("small", "medium", "large"))
_est = _mcp["est"]["estimates"][0]
assert (_est["slug"], _est["estimated_monthly_usd"], _est["plan"]) == ("gorgias", 1015, "Pro")
_mv = _mcp["mv"]["moves"][0]; _mvc = {c["metric"]: c for c in _mv["price_changes"]}
_mv_small = next(c for k, c in _mvc.items() if "small" in k.lower())
assert (_mv["app"], _mv["date"], _mv_small["old"], _mv_small["new"]) == ("Richpanel", "2026-12-21", 319, 289)

def _mcp_copy(target, label="Copy"):
    return f"<button type=button class='btn alt sm mcp-copy' data-copy-target='{target}' aria-label='Copy to clipboard'>{label}</button>"
def _mcp_code(cid, text, lang):
    return (f"<div class=mcp-code data-lang='{lang}'>{_mcp_copy(cid)}<pre id='{cid}' tabindex=0><code>{e(text)}</code></pre></div>")

# ---- connect: tabbed client setup
_CURL = ("curl -s " + MCP_ENDPOINT + " \\\n"
         "  -H 'content-type: application/json' \\\n"
         "  -H 'accept: application/json, text/event-stream' \\\n"
         "  -d '" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "compare_shopify_apps", "arguments": {"apps": ["Gorgias", "Zipchat"]}}}, separators=(",", ":")) + "'")
_CURSOR = json.dumps({"mcpServers": {"stillprice": {"url": MCP_ENDPOINT}}}, indent=2)
_CLAUDE_CODE = "claude mcp add --transport http stillprice " + MCP_ENDPOINT
_TABS = [
 ("claude", "Claude (Web / Desktop)",
  "<ol class=mcp-steps><li>Open <b>Settings</b>, then <b>Connectors</b>.</li><li>Choose <b>Add custom connector</b>.</li><li>Name it <b>Stillprice</b> and paste the URL below as the connector URL. No sign-in is needed.</li></ol>"
  + _mcp_code("mcp-claude-url", MCP_ENDPOINT, "url")
  + "<p class=muted>Then ask Claude about Shopify app pricing and enable the Stillprice connector for the chat.</p>"),
 ("cursor", "Cursor",
  "<p>Add this to <code>~/.cursor/mcp.json</code> (all projects) or <code>.cursor/mcp.json</code> (one project), then reload Cursor.</p>" + _mcp_code("mcp-cursor-json", _CURSOR, "json")),
 ("claude-code", "Claude Code",
  "<p>Run this once in your terminal. The server is added over streamable HTTP and needs no key.</p>" + _mcp_code("mcp-claude-code-cmd", _CLAUDE_CODE, "bash")),
 ("curl", "Generic / curl",
  "<p>Any MCP client that supports remote streamable HTTP only needs the URL. Under the hood it is JSON-RPC 2.0 over <code>POST</code>; this call runs <code>compare_shopify_apps</code>.</p>" + _mcp_code("mcp-curl-cmd", _CURL, "bash")
  + f"<p class=muted>Protocol versions: {', '.join(_mcp['versions'])}. A plain <code>GET {e(MCP_ENDPOINT)}</code> from <code>curl</code> returns a JSON discovery and health document. <code>?format=json</code> forces it for browsers too.</p>"),
]
_tabs = ("<div class=mcp-tabs id=mcp-tabs><div class=mcp-tablist role=tablist aria-label='Client setup'>"
 + "".join(f"<button type=button role=tab class=mcp-tab id='tab-{k}' aria-controls='panel-{k}' aria-selected='{'true' if i == 0 else 'false'}' tabindex='{0 if i == 0 else -1}'>{t}</button>" for i, (k, t, _) in enumerate(_TABS))
 + "</div>" + "".join(f"<div class=mcp-panel role=tabpanel id='panel-{k}' aria-labelledby='tab-{k}'>{b}</div>" for k, _, b in _TABS) + "</div>")

# ---- try it live
_PRESETS = [
 ("compare", "1. Compare Gorgias vs Zipchat", "compare_shopify_apps", {"apps": ["Gorgias", "Zipchat"]}),
 ("estimate", "2. Estimate Gorgias at 1,000 conversations", "estimate_app_cost", {"app": "Gorgias", "monthly_conversations": 1000}),
 ("moves", "3. Recent price moves", "get_recent_price_moves", {"limit": 3}),
]
for _k, _l, _n, _a in _PRESETS: assert _n in MCP_TOOLS
_presets_html = "".join(
 f"<button type=button class='mcp-preset' data-preset='{k}' data-tool='{n}' data-args='{e(json.dumps(a, separators=(',', ':')), quote=True)}' aria-pressed='{'true' if i == 0 else 'false'}'>{e(l)}</button>"
 for i, (k, l, n, a) in enumerate(_PRESETS))
_tester = (
 "<div class=mcp-tester id=mcp-tester>"
 "<div class=mcp-tester-in><p class=mcp-label id=mcp-presets-label>Pick an example</p><div class=mcp-presets role=group aria-labelledby=mcp-presets-label>" + _presets_html + "</div>"
 "<p class=mcp-label>Request sent to <code>/api/mcp</code></p><pre class=mcp-req id=mcp-request tabindex=0><code></code></pre>"
 "<p style='margin:14px 0 0'><button type=button class=btn id=mcp-run>Run tool <span class=arr>→</span></button><span class='muted mcp-meta' id=mcp-meta role=status aria-live=polite></span></p></div>"
 "<div class=mcp-tester-out><div class=mcp-outbar><p class=mcp-label style='margin:0'>Result</p><div class=mcp-seg role=group aria-label='Output format'><button type=button class=mcp-seg-btn data-view=formatted aria-pressed=true>Formatted</button><button type=button class=mcp-seg-btn data-view=raw aria-pressed=false>Raw JSON</button></div></div>"
 "<div class=mcp-out id=mcp-output aria-live=polite tabindex=0><p class=muted>Press <b>Run tool</b> to call the live server. This is a real request to <code>/api/mcp</code>.</p></div></div></div>")

# ---- the three tools
def _ptype(p):
    t = p.get("type", "")
    if t == "array": t = "array of " + p["items"]["type"] + (f" ({p['minItems']} to {p['maxItems']})" if "minItems" in p else "")
    if "enum" in p: t += ": " + " | ".join(str(x) for x in p["enum"])
    lim = [f"min {p['minimum']}" if "minimum" in p else "", f"max {p['maximum']}" if "maximum" in p else "", f"pattern {p['pattern']}" if "pattern" in p else ""]
    lim = ", ".join(x for x in lim if x)
    return t + (f" ({lim})" if lim else "")
def _ptable(tool):
    props = tool["inputSchema"]["properties"]
    assert not tool["inputSchema"].get("required"), "schema has required params; page copy assumes none"
    rows = "".join(f"<tr><td><code>{e(k)}</code></td><td>{e(_ptype(p))}</td><td>{e(p['description'])}</td></tr>" for k, p in props.items())
    return f"<div class=tw><table class=mcp-params><thead><tr><th scope=col>Parameter</th><th scope=col>Type</th><th scope=col>What it does</th></tr></thead><tbody>{rows}</tbody></table></div>", len(props)
_TOOLDOC = {
 "compare_shopify_apps": dict(
   what="Side-by-side small, medium and large monthly bills for 2 to 5 apps, or the cheapest published bills in a whole category.",
   returns="The real monthly bill for three sample stores, how each app bills, caveats, affiliate and listing disclosures, the date each price was last checked, and stillprice.com links.",
   asks=["Compare Gorgias and Zipchat for a Shopify store.", "Which three support apps have the cheapest published bill for a medium store?"],
   ex=f"Gorgias {_cmp_line('gorgias')} vs Zipchat {_cmp_line('zipchat')} (small / medium / large, per month)."),
 "estimate_app_cost": dict(
   what="The real monthly bill (not the headline plan price) for one app, or a ranked category, for a specific store.",
   returns="The bill, the plan chosen, the line-by-line math, assumptions and disclosures. Support apps take monthly conversations, email and SMS take active profiles and US texts, search apps take the metric they bill on.",
   asks=["What would Gorgias really cost me at 1,000 support conversations a month?", "Rank the email and SMS apps for 15,000 profiles and 5,000 US texts a month."],
   ex=f"Gorgias at 1,000 conversations a month (1 seat, 50% AI resolution): {m(_est['estimated_monthly_usd'])}/mo on the {_est['plan']} plan, of which {_est['how_calculated'][2].split('=')[-1].strip()} is AI interactions above the plan's included allowance."),
 "get_recent_price_moves": dict(
   what="The dated price-moves log, newest first, since tracking began on " + hd(_mcp["started"]) + ".",
   returns="Each entry has the date, app, kind of change, the verbatim change-log text, structured old and new figures where Stillprice published them, and the source link.",
   asks=["What Shopify app prices changed this month?", "Show me every LimeSpot or Richpanel price move."],
   ex=f"{_mv['app']}, {hd(_mv['date'])}: small store bill {m(_mv_small['old'])} to {m(_mv_small['new'])} a month."),
}
_cards = []
for _n, _t in MCP_TOOLS.items():
    _d = _TOOLDOC[_n]; _tbl, _np = _ptable(_t); assert _t["annotations"]["readOnlyHint"] is True
    _cards.append(
     f"<article class=mcp-tool id='tool-{_n}'><header><p class=eyebrow>Tool &middot; read-only</p><h3><code>{_n}</code></h3><p class=mcp-ttl>{e(_t['title'])}</p></header>"
     f"<p>{e(_d['what'])}</p><p><b>Returns.</b> {e(_d['returns'])}</p>"
     f"<div class=mcp-ask><p class=mcp-label>Ask your AI&hellip;</p><ul>{''.join(f'<li>&ldquo;{e(a)}&rdquo;</li>' for a in _d['asks'])}</ul></div>"
     f"<p class='mcp-ex'><span class=mcp-label>Real output</span>{e(_d['ex'])}</p>"
     f"<details{'' if _n == 'estimate_app_cost' else ' open'}><summary>Parameters ({_np})</summary>{_tbl}</details></article>")

_stats = (f"<div class=stats><div><b>{_mcp['apps']}</b><span>Apps verified</span></div><div><b>{_mcp['moves']}</b><span>Dated price moves</span></div>"
          f"<div><b>3</b><span>Read-only tools</span></div><div><b>0</b><span>Affiliate links in tool responses</span></div></div>")
_hero = (
 "<p class=eyebrow>( MCP Server )</p><h1>Stillprice <em>MCP Server</em></h1>"
 f"<p class=lead>Free, read-only verified pricing for {_mcp['apps']} Shopify apps inside Claude, Cursor, ChatGPT, and any MCP client. No API key required.</p>"
 "<p class=metaline><span class='tag free'>Free &middot; Read-only &middot; No auth</span>"
 f"<span class=mcp-regid>Official MCP Registry: <code>{MCP_REGISTRY_ID}</code></span></p>"
 f"<div class=mcp-endpoint><code id=mcp-endpoint>{MCP_ENDPOINT}</code>{_mcp_copy('mcp-endpoint', 'Copy Endpoint')}</div>"
 "<p class='muted mcp-endnote'>Paste this URL into any client that supports remote MCP servers over streamable HTTP.</p>"
 + _stats)

_MCP_JS_PAGE = r"""
<script>(function(){
var $=function(s,c){return(c||document).querySelector(s)},$$=function(s,c){return Array.prototype.slice.call((c||document).querySelectorAll(s))};
/* copy buttons */
function copyText(t){if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(t);
return new Promise(function(ok,no){var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.cssText='position:fixed;opacity:0;top:0;left:0';document.body.appendChild(a);a.select();
try{document.execCommand('copy')?ok():no()}catch(e){no(e)}document.body.removeChild(a)})}
$$('.mcp-copy').forEach(function(b){var label=b.textContent;b.addEventListener('click',function(){
var el=document.getElementById(b.getAttribute('data-copy-target'));if(!el)return;
copyText(el.textContent.trim()).then(function(){b.textContent='Copied';b.classList.add('done')},function(){b.textContent='Press Ctrl+C';var r=document.createRange();r.selectNodeContents(el);var s=getSelection();s.removeAllRanges();s.addRange(r)});
setTimeout(function(){b.textContent=label;b.classList.remove('done')},1800)})});
/* tabs (all panels stay visible without JS) */
var tabs=$('#mcp-tabs');if(tabs){tabs.classList.add('js');var ts=$$('[role=tab]',tabs),ps=$$('[role=tabpanel]',tabs);
function pick(i,f){ts.forEach(function(t,j){var on=i===j;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;ps[j].hidden=!on});if(f)ts[i].focus()}
ts.forEach(function(t,i){t.addEventListener('click',function(){pick(i)});t.addEventListener('keydown',function(ev){var n=ev.key==='ArrowRight'?i+1:ev.key==='ArrowLeft'?i-1:ev.key==='Home'?0:ev.key==='End'?ts.length-1:null;
if(n===null)return;ev.preventDefault();pick((n+ts.length)%ts.length,true)})});pick(0)}
/* live tester */
var T=$('#mcp-tester');if(T){var req=$('#mcp-request code'),out=$('#mcp-output'),meta=$('#mcp-meta'),run=$('#mcp-run'),view='formatted',last=null,cur=null,nid=1;
function body(p){return{jsonrpc:'2.0',id:1,method:'tools/call',params:{name:p.tool,arguments:p.args}}}
function choose(btn){$$('.mcp-preset',T).forEach(function(b){b.setAttribute('aria-pressed',b===btn)});cur={tool:btn.getAttribute('data-tool'),args:JSON.parse(btn.getAttribute('data-args'))};req.textContent=JSON.stringify(body(cur),null,2)}
$$('.mcp-preset',T).forEach(function(b){b.addEventListener('click',function(){choose(b)})});choose($('.mcp-preset',T));
function el(t,c,x){var n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n}
function cells(l){return l.replace(/^\||\|$/g,'').split('|').map(function(c){return c.trim()})}
function format(text){var f=document.createDocumentFragment(),lines=text.split('\n'),i=0,buf=[];
function flush(){if(buf.length){f.appendChild(el('pre','mcp-text',buf.join('\n').replace(/^\n+|\n+$/g,'')));buf=[]}}
while(i<lines.length){if(/^\|/.test(lines[i])){flush();var rows=[];while(i<lines.length&&/^\|/.test(lines[i])){if(!/^\|[\s|:-]+\|?$/.test(lines[i]))rows.push(cells(lines[i]));i++}
var w=el('div','tw'),tb=el('table'),th=el('thead'),tr=el('tr');rows[0].forEach(function(c){var h=el('th',null,c);h.scope='col';tr.appendChild(h)});th.appendChild(tr);tb.appendChild(th);
var bd=el('tbody');rows.slice(1).forEach(function(r){var x=el('tr');r.forEach(function(c){x.appendChild(el('td',null,c))});bd.appendChild(x)});tb.appendChild(bd);w.appendChild(tb);f.appendChild(w)}
else{buf.push(lines[i]);i++}}flush();return f}
function show(){out.textContent='';if(!last)return;if(view==='raw'){out.appendChild(el('pre','mcp-text',JSON.stringify(last.json,null,2)));return}
if(last.text!==null){out.appendChild(format(last.text))}else{out.appendChild(el('p','mcp-err',last.error))}}
function fail(msg){last={json:{error:msg},text:null,error:msg};show();meta.textContent='Failed'}
$$('.mcp-seg-btn',T).forEach(function(b){b.addEventListener('click',function(){view=b.getAttribute('data-view');$$('.mcp-seg-btn',T).forEach(function(x){x.setAttribute('aria-pressed',x===b)});show()})});
run.addEventListener('click',function(){if(!cur||run.disabled)return;run.disabled=true;meta.textContent='Running...';out.textContent='';out.appendChild(el('p','muted','Calling /api/mcp...'));var t0=performance.now(),b=body(cur);b.id=++nid;
fetch('/api/mcp',{method:'POST',headers:{'content-type':'application/json',accept:'application/json, text/event-stream'},body:JSON.stringify(b)})
.then(function(r){return r.text().then(function(t){var j;try{j=JSON.parse(t)}catch(e){j=null}return{r:r,j:j,t:t}})})
.then(function(x){var ms=Math.round(performance.now()-t0);
if(!x.r.ok||!x.j){fail('The server answered HTTP '+x.r.status+' and not a JSON-RPC result. If you opened a local copy of this page, run the server with "node mcp/server.mjs" or use https://stillprice.com/mcp.');return}
if(x.j.error){fail('JSON-RPC error '+x.j.error.code+': '+x.j.error.message);return}
var res=x.j.result||{},txt=(res.content||[]).map(function(c){return c.text}).join('\n');
last={json:x.j,text:txt,error:res.isError?txt:null};if(res.isError)last.text=null;show();meta.textContent=(res.isError?'Tool reported an input problem':'HTTP '+x.r.status+' OK')+' in '+ms+' ms'})
.catch(function(){fail('Could not reach /api/mcp. You may be offline, or viewing a local copy of this page without the server running (try "node mcp/server.mjs").')})
.then(function(){run.disabled=false})})}
})();</script>"""

_BODY = (
 _hero + HERO_END
 + "<h2 id=connect>Connect in 10 seconds</h2><p>No account, no API key. Pick your client, copy, paste.</p>" + _tabs
 + "<h2 id=try-it-live>Try it live</h2><p>Run the real server from this page. Each button sends one JSON-RPC <code>tools/call</code> to <code>/api/mcp</code> and shows what your AI assistant would receive.</p>" + _tester
 + "<h2 id=tools>Three tools, all read-only</h2><p>Every tool is annotated <code>readOnlyHint: true</code>. Nothing is written, stored or sent anywhere, and tool schemas below are read directly from the server.</p><div class=mcp-tools>" + "".join(_cards) + "</div>"
 + f"<h2 id=coverage-and-trust>Coverage &amp; trust</h2><p>The server answers from the same hand-verified dataset as the rest of Stillprice: {_mcp['apps']} apps ({_mcp['counts']['support']} AI support, {_mcp['counts']['search_recs']} search &amp; recommendations, {_mcp['counts']['email_sms']} email &amp; SMS), last checked {hd(MCP_UPDATED)}. Prices are monthly list prices in USD. If a vendor does not publish a price, the tools return &quot;not public&quot; and never a guess.</p>"
 + f"<div class=stats><div><b>{_mcp['apps']}</b><span>Apps, hand-checked</span></div><div><b>{_mcp['moves']}</b><span>Dated price moves since {hd(_mcp['started'])}</span></div><div><b>0</b><span>Affiliate links in tool responses</span></div><div><b>{hd(MCP_UPDATED)}</b><span>Data last checked</span></div></div>"
 + "<ul class=mcp-trust><li>No affiliate links are served by any tool. Gorgias, Searchanise and Omnisend are affiliate partners and Merrows, Aide and Dori are listed at their founders' request and Emailwish's listing was requested by Emailwish's team;Spur's listing was requested by Spur's team; Vosaire's listing was requested by Vosaire's team; those disclosures travel with every result that mentions them, and never change a price, a calculation or the ranking.</li>"
 + "<li>Read-only, stateless and free: no sign-in, no session, no database.</li>"
 + f"<li>Listed in the Official MCP Registry as <code>{MCP_REGISTRY_ID}</code>, and on <a href='{MCP_GLAMA_URL}' rel='noopener'>Glama</a>, where you can browse the tools and check the connector's quality score.</li></ul>"
 + "<h2 id=keep-exploring>Keep exploring</h2><ul>"
 + "<li><a href='methodology.html'>Methodology: how every bill is calculated</a></li><li><a href='price-index.html'>Shopify App Price Index (December 2026)</a></li>"
 + "<li><a href='price-moves.html'>Price moves: the dated log behind get_recent_price_moves</a></li><li><a href='free-calculator.html'>Free support cost calculator</a></li>"
 + f"<li><a href='{MCP_REGISTRY_URL}' rel='noopener'>Official MCP Registry listing</a></li><li><a href='{MCP_GLAMA_URL}' rel='noopener'>Stillprice MCP connector on Glama</a></li></ul>"
 + _MCP_JS_PAGE)

_mt = "Stillprice MCP Server: free Shopify app pricing for Claude, Cursor and ChatGPT"
_md = f"Free, read-only MCP server with Stillprice's hand-verified pricing for {_mcp['apps']} Shopify apps. Connect Claude, Cursor, ChatGPT or any MCP client to {MCP_ENDPOINT}. No API key."
_SOFT = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Stillprice MCP Server", "alternateName": MCP_REGISTRY_ID, "url": curl(MCP_FN),
  "description": _md, "applicationCategory": "DeveloperApplication", "applicationSubCategory": "Model Context Protocol server", "operatingSystem": "Any (remote streamable HTTP)",
  "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "dateModified": MCP_UPDATED,
  "publisher": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}
_WEBAPI = {"@context": "https://schema.org", "@type": "WebAPI", "name": "Stillprice MCP Server endpoint", "description": "Streamable HTTP MCP endpoint (JSON-RPC 2.0 over POST, no authentication). Tools: " + ", ".join(MCP_TOOLS) + ".",
  "url": MCP_ENDPOINT, "documentation": curl(MCP_FN), "termsOfService": S["base_url"] + "/disclosure", "provider": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}
page(MCP_FN, _mt, _md, _BODY, head=ld(_SOFT, _WEBAPI, crumbs(("Stillprice", "index.html"), ("MCP Server", MCP_FN))), footer_checked=MCP_UPDATED)
