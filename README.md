# Présence en classe — code temporaire AES-CMAC + HTTPS/TLS 1.3

Projet de cryptographie (ENSA Tétouan). AES, RSA, CMAC écrits à la main (FIPS 197, RFC 4493).

## Installation
    pip install -r requirements.txt

## Vérifier que tout marche (39 tests)
    python tests_projet.py

## Lancer l'application (HTTPS, TLS 1.3)
    python serveur_presence.py --ip 192.168.1.20
(remplace par l'IP de ton PC : `ipconfig`). Le PIN du professeur s'affiche dans la console.

- Professeur (PC) : https://localhost:5443/prof
- Étudiants (téléphone, même Wi-Fi/hotspot) : https://IP:5443/etudiant
- Mode attaque : https://localhost:5443/attaque
- Le navigateur affiche « connexion non sécurisée » : certificat auto-signé, normal pour la démo → Avancé → Continuer.
- Si le téléphone n'accède pas : autoriser Python dans le pare-feu Windows (réseau privé).
- Sans TLS (démonstration seulement) : `python serveur_presence.py --http`

## Fonctionnement
- Séance de 90 min ; présent avant 15 min, « retard » après ; la séance se ferme seule.
- Code à 6 chiffres = AES-CMAC(clé de séance, tranche de 30 s), change toutes les 30 s.
- Anti-triche : code expiré refusé, un seul passage par CNE, 5 erreurs/minute → blocage.
- Journal scellé : chaque ligne chaînée par un tag AES-CMAC ; toute modification est détectée.
- Export scellé : AES + RSA (`admin_publique.txt` / `admin_privee.txt`, générés automatiquement au 1er lancement ; garde la privée AILLEURS). Ouverture : `python ouvrir_export.py`.

## Présence seulement depuis le réseau de la salle (idée originale n°2)
Lance : `python serveur_presence.py --salle` (réseau détecté automatiquement, par exemple le point d'accès mobile Windows 192.168.137.0/24),
ou `--reseau 192.168.137.0/24` pour le choisir. Une requête qui vient d'ailleurs est refusée **même avec le bon code**, et notée dans le journal.
Le PC du professeur (127.0.0.1) reste toujours accepté. Attaque n°7 dans le mode attaque : « ami absent ».
Limite : quelqu'un connecté au même Wi-Fi mais hors de la salle passe aussi. Cela supprime l'ami chez lui, pas l'ami dans le couloir.

## Attaque réelle : le pirate
`python attaquant.py https://localhost:5443 1|2|3|4` lance de vraies attaques par le réseau (code inventé, force brute, ancien code, rejeu).
Le « Journal en direct » de la page /prof les montre en rouge, en temps réel.

## Démos pour la présentation
    python demo_http_vs_https.py   # HTTP lisible par un espion, HTTPS illisible
    python demo_mini_tls.py        # mini-TLS écrit à la main + 3 attaques bloquées

## Limites (honnêteté)
- HTTPS/TLS 1.3 réel = OpenSSL via le module `ssl` de Python (non réécrit). Le mini-TLS est pédagogique.
- CMAC prouve l'intégrité, pas l'identité de l'émetteur (une signature RSA le ferait).
- Un étudiant présent peut donner le code à un ami pendant 30 s.
- Application mobile = application web adaptée au téléphone (pas d'APK).
