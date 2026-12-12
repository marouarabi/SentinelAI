# SENTINELAI · Agentic Network Defense
**Sujet 21 — Master d'Excellence Intelligence Artificielle, S3, FSBM / UH2C, 2026–2027.**  
Réalisé par **RABI Maroua et ELKHATIB Sara** | Encadrant : **Pr. CHEMLAL Yman**.

Projet défensif de recherche appliquée : réduire la fatigue d'alerte par corrélation multi-capteurs, investigation adaptative et mémoire. Ce dépôt est un prototype reproductible, pas un IDS de production.

## 1. Lancer la démonstration
Extraire tout le ZIP. Pour un aperçu sans installation, ouvrir Demo_SentinelAI.html (lecture seule, données synthétiques). Pour la version complète, ouvrir le dossier SentinelAI dans VS Code/terminal. Python 3.12 conseillé (version testée).
### Windows PowerShell
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn sentinel.api:app --host 127.0.0.1 --port 8000
```
Ouvrir http://127.0.0.1:8000. Documentation interactive : http://127.0.0.1:8000/docs.
Les résultats et le modèle de démonstration sont inclus. Si le modèle sérialisé est incompatible avec votre version scikit-learn, réentraîner avec le script ci-dessous. Aucun compte ni API payante. Sur Windows, si l'activation PowerShell est bloquée, utiliser directement `.venv\Scripts\python.exe`.
### Reproduire toute la chaîne
```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_demo.ps1
```
Linux/macOS : `bash scripts/run_demo.sh`. Chaque exécution génère les fixtures, entraîne les modèles, rejoue les capteurs, exécute les ablations et les tests. Les latences varient. Supprimer/archiver l'ancienne base uniquement si vous voulez un run de démonstration vierge (ne pas perdre des feedbacks). Pour une autre capture, utiliser un nouveau fichier DB et output.
Les IP utilisées appartiennent aux plages réservées à la documentation; aucune simulation n'envoie de paquet. Les données sont synthétiques, PAS un score de performance réel sur CICIDS/UNSW.

## 2. Vraie intégration LangGraph / extensions
```bash
pip install -r requirements-advanced.txt
python -m sentinel.run --zeek data/demo/zeek.jsonl --eve data/demo/eve.jsonl --backend langgraph
python -m sentinel.advanced --mode shap
```
La logique conditionnelle/langgraph est implémentée; si le package n'est pas installé, `auto` bascule vers une boucle Python équivalente, indiquée dans le dashboard. Le moteur Python a été testé; LangGraph, XGBoost et SHAP nécessitent une installation locale et validation supplémentaire.
SHAP exact sur 3 variables (baseline médiane) ou ablation locale par défaut; la seconde n'est pas SHAP. L'autoencodeur MLP est entraîné sur trafic normal et évalué par erreur de reconstruction; il n'est pas utilisé pour décider en production.
Pour générer un brouillon avec un LLM local : installer Ollama, télécharger un modèle compatible (`ollama pull qwen2.5:3b`), puis `python -m sentinel.advanced --mode ollama`. Les preuves structurées et la mini-base MITRE sont transmises; sortie non validée, jamais utilisée comme décision technique. Le mode structuré n'a pas besoin de LLM.

## 3. Benchmarks publics réels
Télécharger les jeux de données (voir data/raw/README.md). CIC : CSV de jours disjoints, train et test avec les deux classes; agréger dans chaque partition sans mélanger les jours de test. UNSW : train/test officiels.
```bash
python -m sentinel.benchmark --cic-train data/raw/cic_train.csv --cic-test data/raw/cic_test.csv --unsw-train data/raw/UNSW_NB15_training-set.csv --unsw-test data/raw/UNSW_NB15_testing-set.csv
```
Sorties : ml_cic.json, ml_unsw.json, cross_domain.json, modèles indépendants. Les notebooks offrent une version progressive.
Le modèle utilise 3 features comparables : durée (secondes), paquets aller et retour. La définition des flux reste dépendante de l'extracteur; les résultats de transfert ne garantissent pas la généralisation. La validation de la sélection du modèle précède le test. Le split aléatoire interne synthétique n'est PAS une preuve de robustesse temporelle réelle. Le SHA-256 d'entrée est tracé. Aucun dataset public n'est fourni ni prétendument entraîné dans l'environnement de livraison.

## 4. Capteurs réels : même PCAP, jamais deux datasets fusionnés
Sur Linux/WSL2 avec Zeek, Suricata, règles actives et EVE JSON configuré :
```bash
bash sensors/pcap_to_logs.sh data/raw/authorized.pcap data/real_capture
python -m sentinel.run --zeek data/real_capture/zeek/conn.log --eve data/real_capture/suricata/eve.json --model models/cic.joblib --output results/real.json --db results/real.db --backend langgraph
```
Ajouter `--notice data/real_capture/zeek/notice.log` si le fichier existe et contient des tuples. Une vérité terrain fiable, distincte des logs, est requise pour évaluer la corrélation. Le script ignore les événements EVE non-alertes et journalise les erreurs de parsing.
```bash
python -m sentinel.evaluate --zeek data/real_capture/zeek/conn.log --eve data/real_capture/suricata/eve.json --truth data/raw/ground_truth.csv --model models/cic.joblib --output results/real_ablation.json
```
Par défaut le dashboard ouvre les résultats synthétiques. Pour afficher une capture réelle, créer un dossier séparé contenant run.json, incidents.db, ablation.json et ml_synthetic.json (ce dernier nom est un contrat historique de l'API : copier les métriques du modèle benchmark et conserver provenance). Définir SENTINEL_RESULTS vers ce dossier avant uvicorn.
**Important** : l'alignement réel exige UTC cohérent, origine/retour, vérification du timestamp de début et durée, règles, validation manuelle des correspondances. Le prototype emploie une fenêtre ancrée simple; longues connexions et NAT sont des limites connues. L'absence de notice ne signifie pas absence d'attaque.

## 5. Elastic Stack / Docker
```bash
docker compose --profile elastic up -d elasticsearch kibana
python -m sentinel.elastic --path results/run.json
docker compose up --build soc
```
Kibana : http://127.0.0.1:5601, créer une Data View `sentinel-incidents*` (sans champ temps ou champ numérique time), visualiser les scores et statuts. Vérifier les services et mémoire Docker. Compose démo sans auth: boucle locale exclusivement; ne pas publier les services. Elastic/Kibana/Docker non lancés dans l'environnement de livraison.

## 6. Tests et résultats
`python -m unittest discover -s tests -v` depuis la racine. TestClient nécessite httpx. Dans results: train, replay, ablations, graphiques et modèle de démonstration. Les expériences A, B, C, D comparent signatures, ML, fusion statique, agentique; le test de robustesse retire un capteur et change la fenêtre. Aucun score ne prouve une réduction réelle de la fatigue humaine. Une réduction d'alertes peut masquer des vrais positifs; examiner Recall, FPR, file de revue, couverture et doublons.

## 7. Statut
Exécuté localement : génération, entraînement scikit-learn, replay JSON, engine Python, mémoire, ablations, tests API/PDF et cellules des 4 notebooks. JavaScript vérifié syntaxiquement; le navigateur local ne démarre pas, donc le rendu interactif doit être confirmé. L’autoencodeur a atteint max_iter sans converger complètement.
Implémenté mais nécessite exécution externe : benchmark public, Zeek/Suricata natifs, LangGraph, XGBoost/SHAP, Ollama, Elastic Stack, Docker. Les évaluations sur les jeux de données publics restent à réaliser.
