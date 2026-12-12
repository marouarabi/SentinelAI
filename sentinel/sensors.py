"""Adaptateurs Zeek conn.log/notice.log JSON et Suricata EVE JSON; aucune écoute réseau."""
from .schema import *
def zeek_event(r):
    notice="note" in r
    t=timestamp(r["ts"]); src=r["id.orig_h"]; dst=r["id.resp_h"]
    p=int(r.get("id.orig_p",0)); q=int(r.get("id.resp_p",0)); proto=r.get("proto","tcp")
    duration=max(0,float(r.get("duration",0) or 0)); f=max(0,int(r.get("orig_pkts",0) or 0)); b=max(0,int(r.get("resp_pkts",0) or 0))
    # conn.log est une observation, non une alerte IDS. notice.log est un signal indépendant.
    score=.72 if notice else 0.
    return Event(uid(["zeek",r]),t,"zeek",src,p,dst,q,proto,"notice" if notice else "flow",score,duration,f,b,str(r.get("note",r.get("conn_state","")))[:240])
def suricata_event(r):
    if r.get("event_type")!="alert": return None
    a=r["alert"]; sev=int(a.get("severity",3)); score={1:.92,2:.76,3:.55}.get(sev,.40)
    return Event(uid(["suricata",r]),timestamp(r["timestamp"]),"suricata",r["src_ip"],int(r.get("src_port",0)),r["dest_ip"],int(r.get("dest_port",0)),r.get("proto","tcp").lower(),"alert",score,detail=str(a.get("signature",""))[:240])
def collect(paths):
    out={}; errors=[]; sources=set()
    for source,path in paths:
        sources.add(source)
        with open(path,encoding="utf-8") as f:
            for n,line in enumerate(f,1):
                if not line.strip(): continue
                try:
                    r=json.loads(line); e=(zeek_event if source=="zeek" else suricata_event)(r)
                    if e:
                        e.key()
                        if not all(math.isfinite(float(x)) for x in e.features().values()): raise ValueError("feature non finie")
                        out[e.event_id]=e
                except (ValueError,KeyError,TypeError,OverflowError) as exc: errors.append({"source":source,"line":n,"error":type(exc).__name__})
    return sorted(out.values(),key=lambda e:(e.time,e.event_id)),errors,sorted(sources)
