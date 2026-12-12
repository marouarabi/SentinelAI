# Sources externes (non incluses)
Les données synthétiques autonomes figurent dans ../demo/ et sont explicitement étiquetées.
- CICIDS2017 : https://www.unb.ca/cic/datasets/ids-2017.html
- UNSW-NB15 : https://research.unsw.edu.au/projects/unsw-nb15-dataset

Télécharger les CSV et captures autorisées depuis les sites institutionnels. Ne jamais fusionner les deux datasets comme observations simultanées. Pour CIC, grouper les journées d'entraînement et de test disjointes; conserver les classes normale et intrusion dans chaque partition. Pour UNSW, utiliser les fichiers train/test officiels. La validation est stratifiée au sein du train, sans utiliser le test pour sélectionner le modèle. Si possible, choisir une validation chronologique distincte supplémentaire.

Exemple vérité terrain pour une PCAP :
src,sport,dst,dport,proto,time,label,scenario
192.0.2.1,12345,198.51.100.2,443,tcp,1760000000,0,benign
Temps Unix UTC de début; 0 bénin, 1 intrusion; l'exemple n'est pas une vérité terrain de capture réelle.
La construction de cette vérité est spécifique à chaque capture et doit être documentée (timezone, orientation du flux, fenêtres d'incidents, ambiguïtés).
