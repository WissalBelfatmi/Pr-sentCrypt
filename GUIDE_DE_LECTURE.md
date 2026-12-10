# Guide de lecture : comprendre le projet en 7 petites étapes

Chaque étape = 1 fichier, 1 mot à chercher (Ctrl+F), 1 expérience à lancer, 1 phrase à savoir dire.
Fais une étape à la fois (10 minutes). Lance toujours les commandes dans le terminal, quand tu vois `PS C:\...>`.

| # | Où regarder | Chercher | Expérience | Phrase à savoir dire |
|---|---|---|---|---|
| 1 | `crypto_maison.py` | `def aes_cmac` | `python experiences.py 1` | « AES-CMAC mélange une clé secrète et un message pour donner un tag. Sans la clé, on ne peut pas le refaire. » |
| 2 | `crypto_maison.py` | `def code_temporaire` | `python experiences.py 2` | « Le code = AES-CMAC(clé de séance, numéro de tranche de 30 s), réduit à 6 chiffres. » |
| 3 | `serveur_presence.py` | `def enregistrer` | `python experiences.py 3` | « Le serveur contrôle : séance ouverte, réseau, essais, code, doublon, puis retard ou présent. » |
| 4 | `crypto_maison.py` | `class JournalScelle` | `python experiences.py 4` | « Chaque ligne du journal a un tag qui dépend du tag d'avant : une modification casse la chaîne. » |
| 5 | `serveur_presence.py` | `def dans_la_salle` | `python experiences.py 5` | « Le serveur n'accepte que les adresses IP du Wi-Fi de la salle. Un ami absent est refusé, même avec le bon code. » |
| 6 | `serveur_presence.py` | `def contexte_tls` | `python demo_http_vs_https.py` | « TLS 1.3 est obligatoire. En HTTP un espion lit tout, en HTTPS il ne voit rien. » |
| 7 | `mini_tls.py` | `def poignee_client` | `python demo_mini_tls.py` | « Mon mini-TLS fait ce que fait TLS : échange de clés avec RSA, puis messages chiffrés avec un tag CMAC. » |

## Comment faire une étape
1. Ouvre le fichier et cherche le mot avec Ctrl+F. Lis seulement la fonction trouvée, pas tout le fichier.
2. Lance l'expérience et lis ce qui s'affiche : chaque ligne est expliquée.
3. Dis la phrase avec tes mots (à voix haute, ou à Claude).

## Ce que tu peux dire à la prof sur qui a fait quoi
« J'ai construit ce projet avec l'aide de Claude. J'ai choisi l'idée et ses fonctions, je l'ai testé sur mon PC et mon téléphone, et je sais expliquer chaque partie. »

## Démo d'attaque réelle (pour la présentation)
1. Lance le serveur, ouvre `/prof` : le « Journal en direct » est en bas de la page.
2. Ouvre un 2e terminal et lance le pirate : `python attaquant.py https://localhost:5443 1` (puis 2, 3, 4).
   - 1 = code inventé · 2 = force brute (30 essais) · 3 = ancien code (attend 65 s) · 4 = rejeu d'une présence.
3. Regarde la page du professeur : chaque attaque apparaît en rouge, en direct.
4. Ami absent (réseau de la salle) : lance `python serveur_presence.py --reseau 10.99.0.0/24`, puis ouvre la page étudiant sur ton téléphone connecté au hotspot : « Tu n'es pas sur le réseau Wi-Fi de la salle ».
