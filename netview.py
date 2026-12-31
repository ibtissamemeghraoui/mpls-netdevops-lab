#!/usr/bin/env python3
"""NetView : état en direct d'un lab Containerlab (lecture seule)."""
import ipaddress
import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=8)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 1, "", "timeout")


def inside(node, *cmd):
    return run("docker", "exec", node, *cmd)


def state():
    names = run("docker", "ps", "--filter", "label=containerlab",
                "--format", "{{.Names}}").stdout.split()
    nodes, subnets = [], {}
    for c in sorted(names):
        short = c.split("-", 2)[-1]
        addrs = []
        for line in inside(c, "ip", "-o", "-4", "addr", "show").stdout.splitlines():
            parts = line.split()
            dev, cidr = parts[1].split("@")[0], parts[3]
            if dev == "eth0" or cidr.startswith("127."):
                continue
            addrs.append(f"{dev} {cidr}")
            if dev != "lo":
                itf = ipaddress.ip_interface(cidr)
                subnets.setdefault(str(itf.network), []).append((short, c, str(itf.ip)))
        neighbors = []
        try:
            out = inside(c, "vtysh", "-c", "show ip ospf neighbor json").stdout
            for rid, entries in json.loads(out).get("neighbors", {}).items():
                for e in entries:
                    neighbors.append(f"{rid} : {e.get('nbrState') or e.get('state', '?')}")
        except (ValueError, AttributeError):
            pass
        nodes.append({"name": short, "addrs": addrs, "ospf": neighbors})
    links = []
    for net, ends in subnets.items():
        if len(ends) == 2:
            a, b = ends
            ok = inside(a[1], "ping", "-c", "1", "-W", "1", b[2]).returncode == 0
            links.append({"a": a[0], "b": b[0], "net": net, "ok": ok})
    return {"nodes": nodes, "links": links}


PAGE = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NetView</title>
<style>
body{margin:0;padding:24px;font-family:"Segoe UI",system-ui,sans-serif;background:#eef3f6;color:#13293d}
h1{margin:0}
svg{width:100%;max-width:900px;background:#fff;border:1px solid #c9d6df;border-radius:8px}
line{stroke-width:5}.ok{stroke:#17855b}.ko{stroke:#c43d3d;stroke-dasharray:9 7}
circle{fill:#13293d;cursor:pointer}text{text-anchor:middle;font-size:15px}
circle+text{fill:#fff;pointer-events:none}
pre{background:#fff;border:1px solid #c9d6df;border-radius:8px;padding:14px;max-width:872px;overflow:auto}
</style></head><body>
<h1>NetView</h1>
<p id="sum" aria-live="polite">Lecture du lab…</p>
<svg viewBox="0 0 900 420" id="map"></svg>
<pre id="info">Cliquez sur un routeur pour voir ses adresses et ses voisins OSPF.</pre>
<script>
const POS={"ce-a1":[80,90],"ce-b1":[80,330],pe1:[250,210],p1:[450,90],p2:[450,330],
pe2:[650,210],"ce-a2":[820,90],"ce-b2":[820,330]};
let data, selected;
function show(){
  const n=data.nodes.find(n=>n.name===selected);
  if(n) info.textContent=n.name.toUpperCase()+"\\n\\nAdresses\\n"+(n.addrs.join("\\n")||"aucune")
    +"\\n\\nVoisins OSPF\\n"+(n.ospf.join("\\n")||"aucun");
}
function draw(){
  const at={};
  data.nodes.forEach((n,i)=>at[n.name]=POS[n.name]||[80+i*110,210]);
  map.innerHTML=data.links.map(l=>{const [x,y]=at[l.a],[u,v]=at[l.b];
    return `<line class="${l.ok?"ok":"ko"}" x1="${x}" y1="${y}" x2="${u}" y2="${v}"/>
    <text x="${(x+u)/2}" y="${(y+v)/2-10}">${l.net}</text>`}).join("")
  +data.nodes.map(n=>{const [x,y]=at[n.name];
    return `<circle tabindex="0" data-n="${n.name}" cx="${x}" cy="${y}" r="38"/>
    <text x="${x}" y="${y+5}">${n.name.toUpperCase()}</text>`}).join("");
  const up=data.links.filter(l=>l.ok).length;
  sum.textContent=data.nodes.length
    ?`${data.nodes.length} routeurs actifs, ${up} liens sur ${data.links.length} répondent au ping`
    :"Aucun lab actif : lancez containerlab deploy.";
  show();
}
map.onclick=map.onkeydown=e=>{if(e.target.dataset.n){selected=e.target.dataset.n;show()}};
async function refresh(){
  try{data=await (await fetch("/api")).json();draw()}
  catch(e){sum.textContent="Plateforme injoignable : vérifiez que netview.py tourne."}
  setTimeout(refresh,5000);
}
refresh();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api":
            body, kind = json.dumps(state()), "application/json"
        elif self.path == "/":
            body, kind = PAGE, "text/html"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())


if __name__ == "__main__":
    print("NetView : port 8080 (Ctrl+C pour arrêter)")
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
