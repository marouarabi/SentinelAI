# Architecture / contrats
```mermaid
flowchart TD
 Z[Zeek conn / notice] --> C[Collecteur]
 S[Suricata EVE] --> C
 C --> G[Groupement temporel]
 G --> D[Détecteur ML]
 D --> F[Corrélateur]
 F --> V[Superviseur]
 V -->|incertitude et budget restant| I[Investigateur]
 I --> V
 V -->|preuve suffisante ou budget épuisé| R[Rapporteur]
 I <--> M[(SQLite : historique / feedback)]
 R --> M
 R --> E[Elasticsearch / Kibana]
 M --> A[FastAPI / SOC]
 A -->|validation humaine| M
```
## Séquence
```mermaid
sequenceDiagram
 participant C as Collecteur
 participant D as Détecteur
 participant F as Corrélateur
 participant S as Superviseur
 participant I as Investigateur
 participant M as Mémoire
 participant R as Rapporteur
 C->>D: groupe d'événements
 D->>F: observations + prédiction
 F->>S: signaux et score
 loop au plus deux investigations
 S->>I: manque de preuve / incertitude
 I->>M: contexte et feedback antérieurs
 I-->>S: analyses et trace
 end
 S->>R: statut et risque
 R->>M: incident structuré et preuves
```
## Contrat d'événement
event_id (hash déterministe), time (UTC Unix), source (zeek/suricata/ml), src, sport, dst, dport, proto, kind, signal, duration_s, fwd_packets, bwd_packets, detail. Données non fiables : validation des adresses, ports et valeurs numériques, troncature texte, déduplication.
## Contrat incident
id, score, severity, status, signals, events, trace, investigations, MITRE, recommendation, uncertainty.
## Architecture logicielle
Class Collector -> normalise; Detector -> modèle sérialisé de confiance locale; Correlator -> clé 5-tuple bidirectionnelle + fenêtre ancrée; Investigator -> outils ML/mémoire; Supervisor -> route et seuils; Reporter -> persistance. Engine orchestre les rôles. LangGraph si installé, boucle Python sinon. Le collecteur agit avant le graphe par lot.
## Sécurité
Replay uniquement; aucun scan, exploit, sniffing ou blocage. Ne pas charger un joblib inconnu. Ne pas exposer les ports au réseau. Les services de démonstration ne disposent pas d'authentification de production. Ne pas traiter des PCAP privées sans autorisation.
