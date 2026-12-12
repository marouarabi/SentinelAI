"""Benchmarks indépendants et transfert cross-domain (sans réajuster le modèle sur le test)."""
import argparse,joblib,json
from pathlib import Path
from .train import fit,read_csv,metrics
from .schema import FEATURES,dump_json
def benchmark(cic_train,cic_test,unsw_train,unsw_test):
    pairs={"cic":(cic_train,cic_test),"unsw":(unsw_train,unsw_test)}
    for kind,(tr,te) in pairs.items():fit(tr,te,kind,f"models/{kind}.joblib",f"results/ml_{kind}.json")
    result={}
    for src,dst in [("cic","unsw"),("unsw","cic")]:
        b=joblib.load(f"models/{src}.joblib");d=read_csv(pairs[dst][1],dst)
        result[f"{src}_to_{dst}"]=metrics(d.label,b["model"].predict_proba(d[FEATURES])[:,1],b["threshold"])
    dump_json("results/cross_domain.json",{"warning":"Domaines et conventions de comptage différents; résultats de transfert, non de fusion.", "metrics":result})
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("cic-train","cic-test","unsw-train","unsw-test"):p.add_argument("--"+k,required=True)
    benchmark(**vars(p.parse_args()))
