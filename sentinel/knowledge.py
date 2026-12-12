"""Mini-base locale traçable. Les correspondances sont des hypothèses, non des attributions."""
KB=[{"trigger":"scan::port_scan","id":"T1046","title":"Network Service Discovery","url":"https://attack.mitre.org/techniques/T1046/","context":"Recherche de services réseau; confirmer par les preuves."},{"trigger":"ssh::password_guesser","id":"T1110","title":"Brute Force","url":"https://attack.mitre.org/techniques/T1110/","context":"Tentatives d'authentification répétées; vérifier les journaux."}]
def retrieve(details):
    return [{k:v for k,v in x.items() if k!="trigger"} for x in KB if any(x["trigger"] in s.lower() for s in details)]
