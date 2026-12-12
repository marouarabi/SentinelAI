import argparse,joblib,json,time
from .memory import Memory
from .orchestrator import Engine
from .schema import dump_json
def run(zeek,eve,model,db,output,notice=None,backend="auto",window=30):
    paths=[("zeek",x) for x in [zeek,notice] if x]+([("suricata",eve)] if eve else [])
    if not paths:raise ValueError("Au moins un fichier capteur requis")
    b=joblib.load(model); eng=Engine(b,Memory(db),window,backend); start=time.perf_counter();out=eng.process(paths)
    out.update({"model_provenance":b["kind"],"model":b["name"],"elapsed_seconds":round(time.perf_counter()-start,4),"window_seconds":window})
    dump_json(output,out);return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--zeek");p.add_argument("--notice");p.add_argument("--eve");p.add_argument("--model",default="models/model.joblib");p.add_argument("--db",default="results/incidents.db");p.add_argument("--output",default="results/run.json");p.add_argument("--backend",choices=["auto","python","langgraph"],default="auto");p.add_argument("--window",type=int,default=30);a=p.parse_args();out=run(**vars(a));print(json.dumps({k:v for k,v in out.items() if k!="incidents"},indent=2))
