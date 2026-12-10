# Tester l'application, puis la présenter

Règle d'or : les **commandes** se tapent dans le **terminal** (en bas de VS Code, ligne qui commence par `PS C:\...>`).
Le **code Python** ne se colle jamais dans le terminal. Si tu vois `>>>`, tape `exit()`.

---
# PARTIE A : TESTER (à faire 2 fois avant le jour J)

## A1. Préparer le dossier (5 min)
1. Explorateur Windows → Téléchargements → clic droit sur `projet_presence.zip` → **Extraire tout…**
2. VS Code → **Fichier → Ouvrir le dossier** → choisis le dossier qui contient `crypto_maison.py`.
3. À gauche tu dois voir : `crypto_maison.py`, `serveur_presence.py`, `pages.py`, `attaquant.py`, `mini_tls.py`...
4. Terminal → **Nouveau terminal**, puis :
```
pip install -r requirements.txt
python tests_projet.py
```
Résultat attendu : `Ran 24 tests ... OK`. (Les messages « ResourceWarning » sont normaux.)

## A2. Tester sur le PC seul (10 min)
1. Terminal : `python serveur_presence.py`  → note le **PIN** (6 chiffres). Ne ferme pas ce terminal.
2. Navigateur : `https://localhost:5443/prof` → **Avancé → Continuer** → entre le PIN → **Démarrer une séance**.
   Tu vois le gros code et le compte à rebours de 30 secondes.
3. Nouvel onglet : `https://localhost:5443/etudiant` → nom, CNE, **le code affiché** → Valider.
   Attendu : « Présence enregistrée ✔ » et ton nom dans la liste du professeur.
4. Réessaie avec le même CNE → « déjà enregistrée ».
5. Mets un faux code (000000) avec un autre CNE → « Code incorrect ou expiré ».
6. Descends sur la page /prof : le **Journal en direct** montre ✔ et ✘.
7. Pour arrêter le serveur : clique dans le terminal, **Ctrl+C**.

## A3. Tester le pirate (10 min)
Serveur lancé et séance démarrée (A2). Ouvre un **2e terminal** (signe « + » du terminal) :
```
python attaquant.py https://localhost:5443 1      (code inventé)
python attaquant.py https://localhost:5443 2      (force brute : 30 essais, bloqué après 5)
python attaquant.py https://localhost:5443 4      (rejeu : il demande le code affiché)
python attaquant.py https://localhost:5443 3      (ancien code : il demande le code, attend 65 s)
```
Regarde la page /prof : chaque attaque apparaît **en rouge** dans le journal en direct.

## A4. Tester les démos de TLS (5 min), serveur arrêté ou lancé
```
python demo_http_vs_https.py
python demo_mini_tls.py
```
Attendu : en HTTP l'espion lit le nom et le code, en HTTPS il ne lit rien.

## A5. Tester avec le téléphone (15 min)
1. PC : **Paramètres → Réseau et Internet → Point d'accès sans fil mobile** → activer. Note le nom et le mot de passe du Wi-Fi.
2. Téléphone : connecte-le à ce Wi-Fi.
3. PC, terminal : `ipconfig` → dans la section du point d'accès (souvent « Connexion au réseau local* »), note l'**adresse IPv4** : en général `192.168.137.1`.
4. Lance le serveur avec TON adresse (remplace) :
```
python serveur_presence.py --ip 192.168.137.1 --reseau 192.168.137.0/24
```
   (si la fenêtre du pare-feu Windows s'ouvre : **Autoriser** sur les réseaux privés)
5. PC : ouvre `https://localhost:5443/prof`, entre le PIN, démarre la séance.
6. Téléphone : ouvre `https://192.168.137.1:5443/etudiant` → accepte l'avertissement
   (Chrome : Avancé → Continuer ; iPhone : Afficher les détails → Visiter ce site).
7. Valide une présence depuis le téléphone avec le code du PC.
8. **Ami absent :** coupe le Wi-Fi du téléphone (données mobiles) et recharge la page : elle ne s'ouvre pas, car le téléphone n'est pas sur le réseau de la salle.

Attention : n'utilise pas `--salle` avec le point d'accès : il peut choisir le mauvais réseau. Utilise `--ip` et `--reseau` comme ci-dessus.

---
# PARTIE B : DEVANT LE PROF (8 à 10 minutes)

## Avant qu'elle arrive (5 min)
- Point d'accès activé, téléphone connecté, `ipconfig` fait.
- **Terminal 1** : le serveur (commande A5-4) lancé. **Terminal 2** : ouvert, vide.
- Navigateur sur `/prof`, PIN entré, **séance démarrée**, journal en direct visible en bas.
- Téléphone : page `/etudiant` déjà ouverte.
- `PRESENTATION.md` ouvert sur le côté.

## Déroulé
| Temps | Tu fais | Tu dis |
|---|---|---|
| 0:00 | Écran sur la page /prof | « Le problème : la feuille de présence se triche. Mon application affiche un code à 6 chiffres qui change toutes les 30 secondes. Il est calculé avec AES-CMAC. » |
| 1:00 | Téléphone : tape nom, CNE, code → valider | « L'étudiant tape le code sur son téléphone. La connexion est en HTTPS sur TLS 1.3. » Montre « Présence enregistrée » et la liste. |
| 2:00 | Même CNE encore | « Un étudiant ne peut valider qu'une fois. » |
| 2:30 | Terminal 2 : attaque 1, puis 2 | « Maintenant j'attaque mon propre serveur avec un vrai programme. Code inventé : refusé. Force brute : bloqué après 5 erreurs. » Montre le journal rouge. |
| 4:00 | Terminal 2 : attaque 3 (65 s) | Pendant l'attente : « Le pirate a vu le code et attend. Un code de plus d'une minute n'est plus accepté. » |
| 5:30 | Téléphone : Wi-Fi coupé, recharge | « Un ami absent n'est pas sur le Wi-Fi de la salle. Il ne peut même pas atteindre le serveur. » |
| 6:30 | Terminal : `python demo_http_vs_https.py` | « En HTTP, un espion lit le nom et le code. En HTTPS, il ne voit rien. » |
| 7:30 | Montre « Journal intact » + `crypto_maison.py` | « Chaque ligne du journal est chaînée par un tag CMAC : une modification est détectée. AES, RSA et CMAC sont écrits à la main, ainsi que mon mini-TLS. » |
| 8:30 | Conclusion | « Limites : le vrai TLS vient d'OpenSSL, un étudiant présent peut donner son code 30 secondes, et le certificat est auto-signé pour la démo. » |

## Si quelque chose plante
| Problème | Solution |
|---|---|
| Le téléphone n'ouvre pas la page | Vérifie qu'il est sur le Wi-Fi du PC, l'adresse (`ipconfig`), le pare-feu. Sinon : fais la partie étudiant sur le PC, dans un 2e onglet (`https://localhost:5443/etudiant`). |
| Message de certificat | Normal : Avancé → Continuer. |
| « Code incorrect » alors qu'il est bon | Le code a changé : retape celui affiché maintenant. |
| Le pirate ne démarre pas | Vérifie que le serveur tourne et que l'adresse est `https://localhost:5443` (avec https). |
| Tout plante | Plan B : la page `https://localhost:5443/attaque` a des boutons d'attaque. |

## Si elle demande qui a écrit le code
« J'ai construit ce projet avec l'aide de Claude. J'ai choisi l'idée et ses fonctions, je l'ai testé sur mon PC et mon téléphone, et je sais expliquer chaque partie. »
