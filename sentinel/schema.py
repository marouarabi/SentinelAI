"""Contrats normalisés : timestamps Unix UTC, flux bidirectionnels, données non fiables."""
from dataclasses import dataclass, asdict
import datetime, hashlib, json, math, ipaddress
from pathlib import Path
FEATURES = ["duration_s", "fwd_packets", "bwd_packets"]
def timestamp(x):
    try: v=float(x)
    except (ValueError, TypeError): v=datetime.datetime.fromisoformat(str(x).replace("Z","+00:00")).timestamp()
    if not math.isfinite(v): raise ValueError("timestamp invalide")
    return v
def uid(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,default=str).encode()).hexdigest()[:20]
def endpoint(ip, port):
    ip=str(ipaddress.ip_address(ip)); port=int(port)
    if not 0<=port<=65535: raise ValueError("port invalide")
    return ip,port
@dataclass
class Event:
    event_id:str; time:float; source:str; src:str; sport:int; dst:str; dport:int; proto:str
    kind:str; signal:float; duration_s:float=0.; fwd_packets:int=0; bwd_packets:int=0; detail:str=""
    def key(self):
        return (self.proto.lower(), *sorted([endpoint(self.src,self.sport),endpoint(self.dst,self.dport)]))
    def features(self):
        return {"duration_s":self.duration_s,"fwd_packets":self.fwd_packets,"bwd_packets":self.bwd_packets}
    def dict(self): return asdict(self)
def load_jsonl(path):
    with open(path,encoding="utf-8") as f:
        for line in f:
            if line.strip(): yield json.loads(line)
def dump_json(path,obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
