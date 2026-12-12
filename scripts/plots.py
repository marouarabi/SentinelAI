import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np
root=Path("results");a=json.loads((root/"ablation.json").read_text(encoding="utf-8"));m=json.loads((root/"ml_synthetic.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
def save(fig,name):
    fig.tight_layout();fig.savefig(root/name,dpi=180,bbox_inches="tight",facecolor="white");plt.close(fig)
fig,ax=plt.subplots(figsize=(8.3,3.3));v=a["experiments"]["full"]["metrics"];names=["A / Signatures","B / ML","C / Statique","D / Agentique"];x=np.arange(4)
for j,(metric,c) in enumerate([("precision","#205077"),("recall","#0b9c91"),("f1","#e5a33d")]):
    bars=ax.bar(x+(j-1)*.24,[v[k][metric] for k in v],.23,label=metric.upper(),color=c)
ax.set_xticks(x,names);ax.set_ylim(0,1.06);ax.set_ylabel("Score");ax.legend(ncol=3,loc="upper left",bbox_to_anchor=(0,1.15));ax.grid(axis="y",alpha=.17);save(fig,"ablation.png")
fig,ax=plt.subplots(figsize=(7.8,3.4));vs=m["models"];names=list(vs);bars=ax.barh(names,[vs[k]["test"]["f1"] for k in names],color="#167e8b");ax.set_xlim(0,1.06);ax.bar_label(bars,fmt="%.3f",padding=4);ax.set_xlabel("F1-score test synthétique");ax.grid(axis="x",alpha=.2);save(fig,"ml.png")
fig,ax=plt.subplots(figsize=(7.8,3.2));vs=a["experiments"];labels=["Complet","Sans Suricata","Sans Zeek","Fenêtre 1 s","Fenêtre 60 s"];bars=ax.barh(labels,[vs[k]["metrics"]["D_agentic"]["f1"] for k in vs],color=["#0b9c91","#64839a","#64839a","#d7a33e","#64839a"]);ax.set_xlim(0,1.06);ax.bar_label(bars,fmt="%.3f",padding=4);ax.invert_yaxis();ax.set_xlabel("F1 agentique (fixtures)");save(fig,"robustness.png")
fig,ax=plt.subplots(figsize=(7.8,2.4));v=a["experiments"]["full"];bars=ax.barh(["Signaux distincts","Alertes prioritaires","Alertes + revue"],[v["raw_signals"],v["final_alerts"],v["final_alerts"]+v["review_queue"]],color=["#6c8194","#0b9c91","#df9e3a"]);ax.bar_label(bars,padding=5);ax.set_xlim(0,230);ax.invert_yaxis();ax.set_xlabel("Nombre");save(fig,"alerts.png")
