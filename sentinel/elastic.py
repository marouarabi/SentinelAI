"""Indexation des incidents dans un Elasticsearch local de laboratoire."""
import argparse,json,os,urllib.request
from urllib.parse import urlparse
def index(path,url="http://127.0.0.1:9200"):
    if urlparse(url).hostname not in ("127.0.0.1","localhost","elasticsearch"):raise ValueError("Endpoint local uniquement")
    docs=json.load(open(path,encoding="utf-8"))["incidents"]; lines=[]
    for i in docs:
        lines.extend([json.dumps({"index":{"_index":"sentinel-incidents","_id":i["id"]}}),json.dumps(i,ensure_ascii=False)])
    req=urllib.request.Request(url.rstrip("/")+"/_bulk?refresh=true",data=("\n".join(lines)+"\n").encode(),headers={"Content-Type":"application/x-ndjson"},method="POST")
    with urllib.request.urlopen(req,timeout=30) as f:r=json.load(f)
    if r.get("errors"):raise RuntimeError("Elasticsearch a signalé des erreurs d'indexation.")
    print(f"{len(docs)} documents indexés")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--path",default="results/run.json");p.add_argument("--url",default="http://127.0.0.1:9200");a=p.parse_args();index(a.path,a.url)
