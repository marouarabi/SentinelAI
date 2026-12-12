"""Generate standalone read-only SOC snapshot; no local server necessary."""
from pathlib import Path
import json
base=Path("sentinel/dashboard.html").read_text(encoding="utf-8")
run=json.loads(Path("results/run.json").read_text(encoding="utf-8"));inc=run.pop("incidents")
run.update({"total":len(inc),"statuses":{s:sum(i["status"]==s for i in inc) for s in ["alert","review","observe"]},"feedback":0})
data={"/api/overview":run,"/api/incidents":sorted(inc,key=lambda i:-i["score"]),"/api/experiments":json.loads(Path("results/ablation.json").read_text(encoding="utf-8")),"/api/ml":json.loads(Path("results/ml_synthetic.json").read_text(encoding="utf-8"))}
json_data=json.dumps(data,ensure_ascii=False).replace("<","\\u003c")
base=base.replace('const get=async p=>{let r=await fetch(p);if(!r.ok)throw Error(p+\' : \'+r.status);return r.json()};','const OFFLINE='+json_data+';const get=async p=>OFFLINE[p];')
base=base.replace('<a href="/docs">API Swagger</a>','<small>Aperçu hors ligne</small>')
base=base.replace("document.getElementById(id);const escape","document.getElementById(id);const escape")
# Disable buttons and API links after every rendering of detail.
base=base.replace("$('save').onclick=async()=>{","$('save').disabled=true;$('save').textContent='Mode lecture seule';$('detail').querySelectorAll('a[href^=\"/api/\"]').forEach(a=>{a.removeAttribute('href');a.textContent='PDF via serveur'});$('save').onclick=async()=>{")
base=base.replace("démonstration synthétique, PAS mesure sur réseau réel.","aperçu hors ligne en lecture seule; données synthétiques, PAS mesure sur réseau réel.")
Path("Demo_SentinelAI.html").write_text(base,encoding="utf-8")
