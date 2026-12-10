# Présentation (2 minutes)

**Problème.** La feuille de présence se triche : un ami signe pour toi, ou on envoie une photo du code.

**Idée.** Le professeur affiche un code à 6 chiffres qui change toutes les 30 secondes. L'étudiant le saisit sur son téléphone. Ce code est calculé avec **AES-CMAC** (RFC 4493), écrit à la main, à partir d'une clé secrète de séance : on ne peut ni le deviner ni le réutiliser.

**Séance.** 90 minutes. Présent avant 15 min, « retard » ensuite, puis la séance se ferme seule.

**Sécurité.**
1. HTTPS / TLS 1.3 : le réseau ne voit rien (démo : HTTP lisible, HTTPS illisible).
2. Code CMAC temporaire : un ancien code est refusé.
3. Un seul passage par numéro étudiant, 5 erreurs par minute puis blocage.
4. Journal scellé : chaque ligne est chaînée par un tag CMAC ; si quelqu'un modifie une ligne, on voit laquelle.
5. Export scellé : AES + RSA, seul le professeur l'ouvre.

**Mon idée originale : le réseau de la salle.** Le serveur n'accepte les présences que depuis le Wi-Fi de la salle. Un ami absent, même avec le bon code, est refusé, et la tentative est écrite dans le journal.

**Ce que j'ai écrit moi-même.** AES 128/192/256, CBC, RSA-OAEP, Miller-Rabin, CMAC, et un mini-TLS (échange de clé RSA, dérivation par CMAC, tag sur chaque message).

**Limites (je les assume).** Le vrai TLS vient d'OpenSSL via Python. CMAC prouve l'intégrité, pas qui a envoyé (une signature RSA le ferait). Un présent peut donner le code 30 s.

## Ordre de démo
1. `python tests_projet.py` → 24 tests OK.
2. Lancer le serveur, ouvrir /prof sur le PC, /etudiant sur le téléphone, valider une présence.
3. Réessayer : refusé (doublon). Mauvais code : refusé.
4. /attaque : les 5 attaques sont bloquées.
5. `python demo_http_vs_https.py` puis `python demo_mini_tls.py`.

## Questions probables
- **HTTPS et TLS, la différence ?** TLS est le protocole de chiffrement ; HTTPS = HTTP à l'intérieur de TLS.
- **Pourquoi CMAC ?** Un MAC à partir d'AES : une seule primitive pour le code, le journal et les tags.
- **Pourquoi pas un certificat officiel ?** Auto-signé pour la démo ; en vrai : Let's Encrypt.
- **Pourquoi pas GCM ?** Mini-TLS pédagogique : CBC + CMAC (encrypt-then-MAC) pour réutiliser ce qu'on a écrit.
- **Et un ami dans le couloir ?** Il est sur le même Wi-Fi, donc il passe. Le réseau supprime l'ami absent, pas l'ami proche. Pour aller plus loin : une clé personnelle par étudiant.
- **Application mobile ?** Web adaptée au téléphone, installable (manifest) ; une APK serait l'étape suivante.
