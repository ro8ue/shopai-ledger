#!/usr/bin/env python3
"""Read-only reference exporter. Runs Stillprice's OWN Python cost models (calc.py, calc_search.py,
build_emailsms.py) against a repo checkout and prints JSON on stdout. Never writes inside the repo.
Usage: PYTHONDONTWRITEBYTECODE=1 python3 export_reference.py /path/to/repo
"""
import ast, json, pathlib, sys
sys.dont_write_bytecode = True
R = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(R))
from calc import MODELS, m  # noqa: E402
from calc_search import MODELS as SMODELS  # noqa: E402

D = json.load(open(R / "data/apps.json"))
S = D["site"]; A = D["apps"]; SIZES = S["sizes"]; RATE = S["ai_rate"]
SD = json.load(open(R / "data/search_apps.json")); SA = SD["apps"]; SSIZES = SD["category"]["sizes"]

def slim(o):
    return dict(total=o["total"], plan=o["plan"], math=list(o["math"]))

out = {"support": {}, "search": {}, "email": {}, "moves": [], "parity": {"support": [], "search": []}}
for a in A:
    out["support"][a["slug"]] = [slim(MODELS[a["model"]](a["params"], s["conv"], s["seats"], int(s["conv"] * RATE))) for s in SIZES]
for a in SA:
    out["search"][a["slug"]] = [slim(SMODELS[a["model"]](a["params"], s, i)) for i, s in enumerate(SSIZES)]

# Email & SMS: execute the real top of build_emailsms.py (Klaviyo/Omnisend/Postscript maths + its own asserts)
src = (R / "build_emailsms.py").read_text()
head = src.split("def ap(v):")[0]
ns = {"R": R, "hd": lambda x: x}
exec(compile(head, "build_emailsms.py", "exec"), ns)
out["email"] = {"klaviyo": ns["KL"], "omnisend": ns["OL"],
                "postscript": [{k: v for k, v in x.items()} for x in ns["PL"]],
                "emailwish": [slim(x) for x in ns["EWL"]]}

# MOVES list from build.py (parsed with ast, build.py itself is never executed)
tree = ast.parse((R / "build.py").read_text())
MOVES = None
for n in tree.body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "MOVES":
        MOVES = eval(compile(ast.Expression(n.value), "MOVES", "eval"), {"dict": dict})
CL = D["changelog"]
def cl_items(mv):
    for c in CL:
        if c["date"] != mv["cl"]: continue
        if mv.get("title") and not c["title"].startswith(mv["title"]): continue
        if mv["items"] is None: return c["items"], c["title"]
        if "changed prices" in c["title"]: return [c["items"][i] for i in mv["items"]], c["title"]
    return [], None
for mv in MOVES:
    items, title = cl_items(mv)
    out["moves"].append(dict(date=mv["date"], app=mv["app"], kind=mv["kind"], source=dict(label=mv["src"][0], url=mv["src"][1]),
                             changelog_title=title, details=items))

# Parity grid: support models at many (conversations, seats, ai-resolution) points
for a in A:
    for conv in (50, 150, 300, 750, 1000, 1800, 2500, 6000, 12000):
        for seats in (1, 3, 8):
            for rate in (0, 0.3, 0.5, 0.9):
                ai = int(conv * rate)
                r = MODELS[a["model"]](a["params"], conv, seats, ai)
                out["parity"]["support"].append(dict(slug=a["slug"], conv=conv, seats=seats, rate=rate, total=r["total"], plan=r["plan"]))
# Search models at synthetic stores
stores = []
for prods, sess, orders, rev, req in ((20, 800, 20, 900, 1200), (500, 10000, 200, 15000, 15000), (1200, 25000, 480, 40000, 30000), (5000, 40000, 1000, 75000, 60000),
                                      (9000, 90000, 2500, 160000, 120000), (25000, 150000, 4000, 300000, 225000), (60000, 400000, 9000, 900000, 2000000)):
    stores.append(dict(products=prods, sessions=sess, orders=orders, revenue=rev, requests=req))
for a in SA:
    if a["model"] == "quote": continue
    for s in stores:
        r = SMODELS[a["model"]](a["params"], s, 0)
        out["parity"]["search"].append(dict(slug=a["slug"], store=s, total=r["total"], plan=r["plan"]))
json.dump(out, sys.stdout)
