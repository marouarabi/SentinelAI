"""Générateur déterministe de fixtures SYNTHÉTIQUES, jamais du trafic offensif."""
import random,json,csv,datetime
from pathlib import Path
from .schema import FEATURES
def make(root="data/demo",n=240,seed=2026):
    root=Path(root);root.mkdir(parents=True,exist_ok=True); rng=random.Random(seed)
    def sample(y):
        # Distribution volontairement recouvrante, aucune prétention de réalisme réseau.
        return [round(max(.01,rng.gammavariate(2,1.3 if y else 2.5)),4),
                max(1,int(rng.gauss(46 if y else 16,17 if y else 11))),
                max(0,int(rng.gauss(5 if y else 13,7)))]
    with (root/"train_synthetic.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(FEATURES+["label"])
        for i in range(1800):
            y=int(rng.random()<.32);w.writerow(sample(y)+[y])
    with (root/"zeek.jsonl").open("w",encoding="utf-8",newline="") as z,(root/"eve.jsonl").open("w",encoding="utf-8",newline="") as s,(root/"truth.csv").open("w",encoding="utf-8",newline="") as g:
        w=csv.writer(g);w.writerow(["src","sport","dst","dport","proto","time","label","scenario"])
        for i in range(n):
            y=int(rng.random()<.32); d,f,b=sample(y); t=1760000000+i*100
            src=f"192.0.2.{1+i%48}"; dst="198.51.100.20"; p=20000+i; q=443
            scenario="suspect" if y else "benign"
            row={"ts":t,"uid":f"C{i}","id.orig_h":src,"id.orig_p":p,"id.resp_h":dst,"id.resp_p":q,"proto":"tcp","duration":d,"orig_pkts":f,"resp_pkts":b,"conn_state":"SF"}
            z.write(json.dumps(row)+"\n")
            if rng.random()<(.58 if y else .06):
                nt={**row,"ts":t+1,"note":"Scan::Port_Scan" if y else "Policy::Notice"}
                z.write(json.dumps(nt)+"\n")
            if rng.random()<(.68 if y else .15):
                a={"timestamp":datetime.datetime.fromtimestamp(t+2,datetime.timezone.utc).isoformat(),"event_type":"alert","src_ip":src,"src_port":p,"dest_ip":dst,"dest_port":q,"proto":"TCP","alert":{"severity":2 if y else 3,"signature":"SYNTHETIC suspicious network activity" if y else "SYNTHETIC policy alert"}}
                s.write(json.dumps(a)+"\n")
                if i%6==0: s.write(json.dumps(a)+"\n")
            w.writerow([src,p,dst,q,"tcp",t,y,scenario])
if __name__=="__main__":make()
