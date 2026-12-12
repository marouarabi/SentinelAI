import json
from pathlib import Path
def md(x):return {"cell_type":"markdown","metadata":{},"source":x.splitlines(True)}
def code(x):return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":x.splitlines(True)}
def nb(name,cells):
    d={"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.12"}},"nbformat":4,"nbformat_minor":5}
    for i,c in enumerate(cells):c["id"]=f"cell-{i:02d}"
    Path("notebooks",name+".ipynb").write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
setup="""from pathlib import Path
import os,sys
ROOT=Path.cwd()
if ROOT.name=='notebooks': ROOT=ROOT.parent
os.chdir(ROOT);sys.path.insert(0,str(ROOT))
import pandas as pd, numpy as np, matplotlib.pyplot as plt
"""
nb("01_EDA_preprocessing",[md("# EDA et prétraitement | SentinelAI\nDémonstration synthétique. Pour un vrai benchmark, remplacer PATH et KIND; ne pas mélanger les datasets."),code(setup),code("""from sentinel.train import read_csv
PATH='data/demo/train_synthetic.csv'; KIND='synthetic'
raw=pd.read_csv(PATH)
display(raw.head(),raw.shape,raw.isna().sum(),raw.duplicated().sum())
"""),code("""d=read_csv(PATH,KIND)
display(d.describe(),d.label.value_counts())
d.label.value_counts().plot.bar(title='Distribution (provenance '+KIND+')');plt.show()
"""),code("""d.hist(column=['duration_s','fwd_packets','bwd_packets'],bins=30,figsize=(10,3));plt.tight_layout();plt.show()
display(d.corr(numeric_only=True))
"""),md("Les transformations statistiques (imputation, standardisation) sont ajustées sur le train uniquement. L'orientation de flux, le domaine et l'unité de durée doivent être vérifiés.")])
nb("02_entrainement_evaluation",[md("# Modèles et évaluation\nValidation pour choisir modèle/seuil, test isolé. Les métriques de ce notebook sont synthétiques par défaut."),code(setup),code("""from sentinel.train import fit
r=fit('data/demo/train_synthetic.csv',kind='synthetic',output='models/notebook_demo.joblib',results='results/notebook_ml.json')
display(r['split'],r['selected'])
"""),code("""tab=pd.DataFrame({k:v['test'] for k,v in r['models'].items()}).T
display(tab)
tab[['precision','recall','f1','pr_auc']].plot.bar(figsize=(10,4));plt.ylim(0,1);plt.tight_layout()
"""),code("""# Confusion matrices
fig,axs=plt.subplots(1,len(tab),figsize=(3*len(tab),3))
for ax,(name,row) in zip(axs,tab.iterrows()):
    m=np.array([[row.tn,row.fp],[row.fn,row.tp]])
    ax.imshow(m,cmap='Blues');ax.set_title(name,fontsize=8)
    for i in range(2):
        for j in range(2):ax.text(j,i,int(m[i,j]),ha='center',va='center')
    ax.set_xlabel('Prédit');ax.set_ylabel('Vérité')
plt.tight_layout()
"""),md("Option réelle : utiliser sentinel.benchmark (voir README) avec quatre fichiers distincts, puis lire les rapports ml_cic, ml_unsw et cross_domain.")])
nb("03_agents_correlation",[md("# Corrélation et investigation | replay de fixtures\nLe système n'émet aucun paquet réseau."),code(setup),code("""from sentinel.run import run
r=run('data/demo/zeek.jsonl','data/demo/eve.jsonl','models/model.joblib','results/notebook.db','results/notebook_run.json')
print({k:v for k,v in r.items() if k!='incidents'})
"""),code("""inc=next(x for x in r['incidents'] if x['iterations']>0)
display(pd.DataFrame(inc['events']))
display(pd.DataFrame(inc['trace']))
display(inc['investigation'])
"""),code("""from sentinel.memory import Memory
m=Memory('results/notebook.db');m.feedback(inc['id'],'uncertain','Exemple analyste notebook')
display(m.feedbacks())
""")])
nb("04_ablation_explicabilite",[md("# Ablation, robustesse et XAI\nRésultats de la démonstration, pas de résultats réseau réels."),code(setup),code("""import json
a=json.loads(Path('results/ablation.json').read_text(encoding='utf-8'))
tab=pd.DataFrame(a['experiments']['full']['metrics']).T
display(tab)
tab[['precision','recall','f1']].plot.bar(figsize=(9,4));plt.ylim(0,1);plt.tight_layout()
"""),code("""rob=pd.DataFrame({k:v['metrics']['D_agentic'] for k,v in a['experiments'].items()}).T
display(rob)
rob.f1.plot.bar();plt.ylim(0,1);plt.tight_layout()
"""),code("""r=json.loads(Path('results/run.json').read_text(encoding='utf-8'))
i=next(x for x in r['incidents'] if 'feature_ablation' in x['investigation'])
pd.Series(i['investigation']['feature_ablation']).plot.barh(title='Ablation locale (non SHAP)')
"""),md("Option SHAP : installer requirements-advanced.txt, puis lancer python -m sentinel.advanced --mode shap. Un F1 inférieur pour D est un résultat scientifique valable : analyser le coût de l'investigation.")])
