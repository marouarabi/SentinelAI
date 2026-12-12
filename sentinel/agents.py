"""Six rôles, outils autorisés en lecture; aucune exécution d'instruction issue des logs."""
import math
import pandas as pd,numpy as np
from .schema import Event,FEATURES,uid
from .sensors import collect
class Collector:
    def run(self,paths):return collect(paths)
class Detector:
    def __init__(self,bundle):self.b=bundle
    def infer(self,e):
        x=pd.DataFrame([e.features()],columns=FEATURES)
        p=float(self.b["model"].predict_proba(x)[0,1]); threshold=float(self.b["threshold"])
        return Event(uid(["ml",e.event_id]),e.time,"ml",e.src,e.sport,e.dst,e.dport,e.proto,"prediction",p,e.duration_s,e.fwd_packets,e.bwd_packets,f'{self.b["name"]}; seuil={threshold:.2f}')
    def anomaly(self,e):
        x=pd.DataFrame([e.features()],columns=FEATURES)
        return float(np.clip((-self.b["anomaly"].decision_function(x)[0]-self.b["lo"])/(self.b["hi"]-self.b["lo"]),0,1))
    def explanation(self,e):
        x=pd.DataFrame([e.features()],columns=FEATURES); p=float(self.b["model"].predict_proba(x)[0,1]); out={}
        for name in FEATURES:
            other=x.copy();other[name]=float(self.b["reference"][name]);out[name]=round(p-float(self.b["model"].predict_proba(other)[0,1]),4)
        return out
class Correlator:
    def __init__(self,window=30):self.window=window
    def group(self,events):
        buckets={}
        for e in sorted(events,key=lambda e:e.time):
            groups=buckets.setdefault(e.key(),[])
            # Anchor prevents single-link chaining; long flow end can be matched within bounded time.
            if not groups or e.time-groups[-1][0].time>self.window:groups.append([e])
            else:groups[-1].append(e)
        return sorted([g for groups in buckets.values() for g in groups],key=lambda g:g[0].time)
    def score(self,events,threshold):
        signals={}
        for e in events:
            if e.kind=="flow":continue
            if e.source=="ml" and e.signal<threshold:continue
            signals[e.source]=max(signals.get(e.source,0),e.signal)
        # Noisy-OR as heuristic, not a calibrated probability; ML derived from Zeek is dependent.
        score=max(signals.values(),default=0)
        if len(signals)>=2:score=min(1,score+.09*(len(signals)-1))
        return round(score,4),signals
class Investigator:
    def __init__(self,detector,memory):self.detector=detector;self.memory=memory
    def run(self,state):
        events=state["events"]; flow=next((e for e in events if e.kind=="flow"),None)
        steps=list(state.get("trace",[])); evidence=dict(state.get("investigation",{})); i=state.get("iterations",0)
        if i==0:
            if flow is not None:
                evidence["anomaly_score"]=round(self.detector.anomaly(flow),4)
                evidence["feature_ablation"]=self.detector.explanation(flow)
                steps.append({"agent":"investigator","tool":"isolation_forest + feature_ablation","decision":"analyse complémentaire"})
            else:steps.append({"agent":"investigator","tool":"flow_lookup","decision":"flux absent; abstention possible"})
        else:
            prior=self.memory.history(events[0].src,events[0].time)
            evidence["prior_incidents"]=[x["id"] for x in prior]
            ids=set(evidence["prior_incidents"])
            evidence["prior_feedback"]=[{k:v for k,v in x.items() if k!="note"} for x in self.memory.feedbacks() if x["incident"] in ids]
            steps.append({"agent":"investigator","tool":"memory_search","decision":"contexte historique; ne constitue pas une preuve directe"})
        return {**state,"trace":steps,"investigation":evidence,"iterations":i+1}
class Supervisor:
    def run(self,state):
        score=state["score"]; signals=state["signals"]; inv=state.get("investigation",{}); n=state.get("iterations",0)
        uncertainty=(.48<=score<.86 and len(signals)<2) or (.60<=score<.76)
        if uncertainty and n<2: route="investigate"
        else:route="report"
        # Signal secondaire ML non indépendant : ne pas compter une seconde source.
        risk=score
        if "anomaly_score" in inv and len(signals)==1:
            risk=round(min(1,max(0,score+.10*(inv["anomaly_score"]-.5))),4)
        status="alert" if risk>=.76 else "review" if risk>=.50 else "observe"
        # Historical human feedback does not silently alter classifications.
        # It can escalate a currently ambiguous case to human review.
        if status=="observe" and risk>=.45 and any(f["verdict"]=="confirmed" for f in inv.get("prior_feedback",[])):status="review"
        steps=state.get("trace",[])+[{"agent":"supervisor","tool":"bounded_policy","decision":route,"risk":risk,"status":status}]
        return {**state,"route":route,"risk":risk,"status":status,"trace":steps}
class Reporter:
    def __init__(self,memory):self.memory=memory
    def run(self,state):
        group=state["events"]; first=group[0]; inv=state.get("investigation",{}); risk=state["risk"]
        # Retrieval local, exact trigger; not automatic attribution.
        from .knowledge import retrieve
        mappings=retrieve([e.detail for e in group])
        inc={"id":"INC-"+uid([e.event_id for e in group])[:12],"src":first.src,"sport":first.sport,"dst":first.dst,"dport":first.dport,"proto":first.proto,"time":first.time,"score":risk,"status":state["status"],"severity":"critical" if risk>=.9 else "high" if risk>=.76 else "medium" if risk>=.5 else "low","signals":state["signals"],"events":[e.dict() for e in group],"investigation":inv,"iterations":state.get("iterations",0),"trace":state["trace"],"mitre":mappings,"recommendation":"Vérifier les preuves dans le SOC; aucune action automatique sur le réseau.","uncertainty":"Score heuristique non calibré; les signaux ML et Zeek peuvent être dépendants."}
        inc["trace"].append({"agent":"reporter","tool":"structured_report + memory","decision":"persisted evidence"})
        self.memory.save(inc)
        return {**state,"incident":inc}
