"""LE PIRATE : un vrai programme séparé qui attaque le serveur par le réseau, comme un vrai attaquant.
Il n'a PAS le PIN du professeur ni la clé secrète : il utilise seulement la page publique de présence.
Regarde la page /prof pendant l'attaque : le journal en direct se remplit en rouge.

Lancer (dans un 2e terminal) :  python attaquant.py https://localhost:5443 1     (1, 2, 3 ou 4)
  1 = code inventé        2 = force brute (30 essais)
  3 = ancien code (attend vraiment que le code expire)       4 = rejouer une présence"""
import json, ssl, sys, time, urllib.request, urllib.error

def envoyer(url, nom, cne, code):
    contexte = ssl._create_unverified_context()          # le pirate se moque du certificat
    requete = urllib.request.Request(url + "/api/presence", method="POST",
                                     data=json.dumps({"nom": nom, "cne": cne, "code": code}).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, context=contexte, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def montrer(num, code, statut, rep):
    verdict = "ACCEPTÉ (attaque réussie !)" if statut == 200 else "REFUSÉ"
    print(f"  essai {num:>2} | code {code} | HTTP {statut} | {verdict} | {rep.get('message')}")

def attaque1(url):
    print("ATTAQUE 1 : le pirate invente un code")
    montrer(1, "123456", *envoyer(url, "Pirate", "PIRATE1", "123456"))

def attaque2(url):
    print("ATTAQUE 2 : force brute, le pirate essaie 30 codes à la suite")
    bloques = 0
    for i in range(30):
        code = f"{i:06d}"
        statut, rep = envoyer(url, "Pirate", "PIRATE2", code)
        montrer(i + 1, code, statut, rep)
        bloques += statut == 429
        time.sleep(0.2)
    print(f"-> {bloques} essais bloqués par la limite de 5 erreurs par minute")

def attaque3(url, attente=65):
    print("ATTAQUE 3 : le pirate a vu le code à l'écran et le garde pour plus tard")
    code = input("Tape le code affiché maintenant sur la page du professeur : ").strip()
    print(f"Le pirate attend {attente} secondes (le code expire)…")
    for s in range(attente, 0, -1):
        print(f"\r  {s:>3} s ", end="", flush=True); time.sleep(1)
    print()
    montrer(1, code, *envoyer(url, "Pirate", "PIRATE3", code))

def attaque4(url):
    print("ATTAQUE 4 : rejeu. Sara valide sa présence, le pirate copie sa requête et la renvoie")
    code = input("Tape le code affiché maintenant sur la page du professeur : ").strip()
    print("Sara envoie sa présence :")
    montrer(1, code, *envoyer(url, "Sara Alami", "K123456", code))
    print("Le pirate renvoie exactement la même requête :")
    montrer(2, code, *envoyer(url, "Sara Alami", "K123456", code))

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[2] not in "1234":
        print(__doc__); sys.exit()
    {"1": attaque1, "2": attaque2, "3": attaque3, "4": attaque4}[sys.argv[2]](sys.argv[1].rstrip("/"))
