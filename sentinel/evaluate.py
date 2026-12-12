"""Ablation sur vérité terrain séparée, comparaison au niveau flux/incident."""
import argparse,csv,json,tempfile,time,statistics
from pathlib import Path
import joblib,numpy as np
from .run import run
from .train import metrics
from .schema import Event,dump_json
def key(x):return (str(x["proto"]).lower(),*sorted([(x["src"],int(x["sport"])),(x["dst"],int(x["dport"]))]))
def evaluate(result,truth,threshold):
    # Association par tuple et timestamp, chaque vérité unique dans les fixtures.
    groups={}
    for i in result["incidents"]:groups.setdefault(key(i),[]).append(i)
    rows=list(csv.DictReader(open(truth,encoding="utf-8"))); ys=[];preds={k:[] for k in ["A_signatures","B_ML","C_static","D_agentic"]};matched=set(); tool_counts=0;alerts_raw=sum(e["kind"] in ("alert","notice") or (e["source"]=="ml" and e["signal"]>=threshold) for i in result["incidents"] for e in i["events"]); final_alerts=sum(i["status"]=="alert" for i in result["incidents"]); review=sum(i["status"]=="review" for i in result["incidents"])
    for r in rows:
        y=int(r["label"]);ys.append(y)
        candidates=[i for i in groups.get(key(r),[]) if abs(float(i["time"])-float(r["time"]))<=result["window_seconds"]]
        inc=min(candidates,key=lambda i:abs(i["time"]-float(r["time"])),default=None)
        if inc is None:
            for v in preds.values():v.append(0.)
            continue
        matched.add(inc["id"]); events=inc["events"]; ml=max([e["signal"] for e in events if e["source"]=="ml"] or [0]); sig=max([e["signal"] for e in events if e["source"]=="suricata"] or [0]);signals=inc["signals"]
        static=min(1,max(signals.values(),default=0)+.09*max(0,len(signals)-1)); preds["A_signatures"].append(sig);preds["B_ML"].append(ml);preds["C_static"].append(static);preds["D_agentic"].append(inc["score"])
        tool_counts+=inc["iterations"]
    cut={"A_signatures":.5,"B_ML":threshold,"C_static":.76,"D_agentic":.76}
    return {"n_truth":len(rows),"matched":len(matched),"unmatched_incidents":len(result["incidents"])-len(matched),"metrics":{k:metrics(ys,v,cut[k]) for k,v in preds.items()},"raw_signals":alerts_raw,"final_alerts":final_alerts,"review_queue":review,"arr_alert_only":1-final_alerts/alerts_raw if alerts_raw else None,"arr_including_review":1-(final_alerts+review)/alerts_raw if alerts_raw else None,"investigation_iterations":tool_counts,"elapsed_seconds":result["elapsed_seconds"],"sources":result["sources"],"engine":result["engine"]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--zeek",default="data/demo/zeek.jsonl");p.add_argument("--eve",default="data/demo/eve.jsonl");p.add_argument("--truth",default="data/demo/truth.csv");p.add_argument("--notice");p.add_argument("--model",default="models/model.joblib");p.add_argument("--output",default="results/ablation.json");a=p.parse_args();b=joblib.load(a.model);all_results={}
    with tempfile.TemporaryDirectory() as d:
        for name,zeek,eve,window in [("full",a.zeek,a.eve,30),("without_suricata",a.zeek,None,30),("without_zeek",None,a.eve,30),("window_1s",a.zeek,a.eve,1),("window_60s",a.zeek,a.eve,60)]:
            if not zeek and not eve:continue
            o=run(zeek,eve,a.model,f"{d}/{name}.db",f"{d}/{name}.json",notice=a.notice if zeek else None,window=window)
            all_results[name]=evaluate(o,a.truth,b["threshold"])
    dump_json(a.output,{"model_provenance":b["kind"],"truth":a.truth,"experiments":all_results})
if __name__=="__main__":main()
