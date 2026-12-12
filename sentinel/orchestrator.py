"""Graphe LangGraph optionnel; fallback déterministe aux mêmes transitions, auditable."""
from typing import TypedDict,Any
from .agents import *
class State(TypedDict,total=False):
    events:list;trace:list;iterations:int;score:float;signals:dict;investigation:dict;route:str;risk:float;status:str;incident:dict
class Engine:
    def __init__(self,bundle,memory,window=30,backend="auto"):
        self.detector=Detector(bundle);self.correlator=Correlator(window);self.investigator=Investigator(self.detector,memory);self.supervisor=Supervisor();self.reporter=Reporter(memory);self.threshold=float(bundle["threshold"])
        self.graph=None;self.backend="python"
        if backend!="python":
            try:
                from langgraph.graph import StateGraph,START,END
                g=StateGraph(State);g.add_node("detect",self.detect);g.add_node("correlate",self.correlate);g.add_node("supervise",self.supervisor.run);g.add_node("investigate",self.investigator.run);g.add_node("report",self.reporter.run)
                g.add_edge(START,"detect");g.add_edge("detect","correlate");g.add_edge("correlate","supervise");g.add_conditional_edges("supervise",lambda s:s["route"],{"investigate":"investigate","report":"report"});g.add_edge("investigate","supervise");g.add_edge("report",END)
                self.graph=g.compile();self.backend="langgraph"
            except ImportError:
                if backend=="langgraph":raise
    def detect(self,s):
        es=s["events"];flow=next((e for e in es if e.kind=="flow"),None)
        return {**s,"events":es+([self.detector.infer(flow)] if flow else []),"trace":s["trace"]+[{"agent":"detector","tool":"predict_proba","decision":"inference" if flow else "missing flow"}]}
    def correlate(self,s):
        risk,signals=self.correlator.score(s["events"],self.threshold)
        return {**s,"score":risk,"signals":signals,"trace":s["trace"]+[{"agent":"correlator","tool":"5tuple_time_window","decision":"fusion","signals":signals}]}
    def run(self,events):
        state={"events":events,"iterations":0,"trace":[{"agent":"collector","tool":"normalize_deduplicate","decision":"events collected","count":len(events)}],"investigation":{}}
        if self.graph:return self.graph.invoke(state,config={"recursion_limit":15})["incident"]
        state=self.correlate(self.detect(state))
        while True:
            state=self.supervisor.run(state)
            if state["route"]=="report":return self.reporter.run(state)["incident"]
            state=self.investigator.run(state)
    def process(self,paths):
        events,errors,sources=Collector().run(paths)
        return {"engine":self.backend,"sources":sources,"errors":errors,"normalized_events":len(events),"incidents":[self.run(g) for g in self.correlator.group(events)]}
