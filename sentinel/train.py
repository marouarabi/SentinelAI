import argparse, json, time, hashlib
from pathlib import Path
import pandas as pd,numpy as np,joblib
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier,IsolationForest,HistGradientBoostingClassifier
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score,recall_score,f1_score,average_precision_score,roc_auc_score,confusion_matrix
from .schema import FEATURES,dump_json
def read_csv(path,kind):
    df=pd.read_csv(path,low_memory=False);df.columns=df.columns.str.strip().str.lower()
    if kind=="cic":
        mapping={"flow duration":"duration_s","total fwd packets":"fwd_packets","total backward packets":"bwd_packets","tot fwd pkts":"fwd_packets","tot bwd pkts":"bwd_packets"}
        df=df.rename(columns=mapping);df["duration_s"]=pd.to_numeric(df["duration_s"],errors="coerce")/1e6
        valid=df["label"].notna() & df["label"].astype(str).str.strip().ne("")
        df=df.loc[valid].copy();df["label"]=(df["label"].astype(str).str.strip().str.upper()!="BENIGN").astype(int)
    elif kind=="unsw": df=df.rename(columns={"dur":"duration_s","spkts":"fwd_packets","dpkts":"bwd_packets"})
    x=df[FEATURES].apply(pd.to_numeric,errors="coerce").replace([np.inf,-np.inf],np.nan)
    x=x.mask(x<0); y=pd.to_numeric(df["label"],errors="coerce")
    ok=y.isin([0,1])&x.notna().any(axis=1); d=x.loc[ok].assign(label=y.loc[ok].astype(int)).drop_duplicates()
    # Écarter les triplets aux étiquettes contradictoires avant split.
    conflicting=d.groupby(FEATURES,dropna=False)["label"].transform("nunique")>1
    return d.loc[~conflicting].reset_index(drop=True)
def metrics(y,p,threshold=.5):
    pred=np.asarray(p)>=threshold; tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {"precision":float(precision_score(y,pred,zero_division=0)),"recall":float(recall_score(y,pred,zero_division=0)),"f1":float(f1_score(y,pred,zero_division=0)),"pr_auc":float(average_precision_score(y,p)),"roc_auc":float(roc_auc_score(y,p)) if len(set(y))==2 else None,"fpr":float(fp/max(1,fp+tn)),"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)}
def fit(train,test=None,kind="synthetic",output="models/model.joblib",results="results/ml_synthetic.json"):
    d=read_csv(train,kind)
    if test:
        tr,va=train_test_split(d,test_size=.25,stratify=d.label,random_state=42)
        te=read_csv(test,kind)
        # Aucun triplet exact commun au train/validation et test.
        seen=pd.util.hash_pandas_object(d[FEATURES],index=False)
        te=te.loc[~pd.util.hash_pandas_object(te[FEATURES],index=False).isin(seen)]
    else:
        tr,rest=train_test_split(d,test_size=.4,stratify=d.label,random_state=42)
        va,te=train_test_split(rest,test_size=.5,stratify=rest.label,random_state=42)
    if min(len(set(x.label)) for x in (tr,va,te))<2: raise ValueError("Deux classes nécessaires dans chaque partition")
    X=tr[FEATURES];y=tr.label; V=va[FEATURES];T=te[FEATURES]
    base={"logistic":LogisticRegression(max_iter=500,class_weight="balanced"),"random_forest":RandomForestClassifier(n_estimators=100,min_samples_leaf=4,class_weight="balanced",random_state=42,n_jobs=2),"hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=80,random_state=42)}
    try:
        from xgboost import XGBClassifier
        base["xgboost"]=XGBClassifier(n_estimators=80,max_depth=4,n_jobs=2,random_state=42)
    except ImportError: pass
    scores={}; fitted={}
    for name,est in base.items():
        model=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),est); model.fit(X,y)
        v=model.predict_proba(V)[:,1]; threshold=max(np.arange(.25,.81,.05),key=lambda a:f1_score(va.label,v>=a,zero_division=0))
        scores[name]={"validation_f1":float(f1_score(va.label,v>=threshold)),"threshold":float(threshold)}
        fitted[name]=model
    best=max(scores,key=lambda k:scores[k]["validation_f1"]); threshold=scores[best]["threshold"]
    for name,model in fitted.items(): scores[name]["test"]=metrics(te.label,model.predict_proba(T)[:,1],scores[name]["threshold"])
    benign=X.loc[y==0]; anomaly=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),IsolationForest(n_estimators=80,contamination=.08,random_state=42,n_jobs=2));anomaly.fit(benign)
    # Quantiles fixés sur validation normale, pas sur le test.
    raw=-anomaly.decision_function(V); lo,hi=np.quantile(raw[va.label.to_numpy()==0],[.05,.95]); hi=max(hi,lo+1e-6)
    ap=np.clip((-anomaly.decision_function(T)-lo)/(hi-lo),0,1)
    scores["isolation_forest"]={"test":metrics(te.label,ap,.9),"threshold":.9}
    # Reconstruction non supervisée (petit autoencodeur de caractéristiques).
    transform=make_pipeline(SimpleImputer(strategy="median"),StandardScaler()); B=transform.fit_transform(benign); auto=MLPRegressor(hidden_layer_sizes=(8,2,8),max_iter=250,random_state=42);auto.fit(B,B)
    vv=transform.transform(V); tt=transform.transform(T); q=float(np.quantile(((auto.predict(vv)-vv)**2).mean(axis=1)[va.label.to_numpy()==0],.95)); err=((auto.predict(tt)-tt)**2).mean(axis=1)
    scores["autoencoder"]={"test":metrics(te.label,err/max(q,1e-9),1.),"threshold":q}
    bundle={"model":fitted[best],"name":best,"threshold":threshold,"anomaly":anomaly,"lo":float(lo),"hi":float(hi),"kind":kind,"features":FEATURES,"reference":X.median().to_dict()}
    Path(output).parent.mkdir(parents=True,exist_ok=True);joblib.dump(bundle,output)
    report={"provenance":kind,"source":str(train),"sha256":hashlib.sha256(Path(train).read_bytes()).hexdigest(),"external_test":str(test) if test else None,"split":{"train":len(tr),"validation":len(va),"test":len(te)},"class_counts":d.label.value_counts().to_dict(),"selected":best,"models":scores}
    dump_json(results,report);return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",required=True);p.add_argument("--test");p.add_argument("--kind",choices=["synthetic","cic","unsw"],default="synthetic");p.add_argument("--output",default="models/model.joblib");p.add_argument("--results",default="results/ml_synthetic.json");a=p.parse_args(); print(json.dumps(fit(a.train,a.test,a.kind,a.output,a.results),indent=2))
