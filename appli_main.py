"""Application de présence 100 % faite à la main (sans Flask, sans ssl).
Utilise : crypto_maison.py (AES, RSA, CMAC) + mini_tls.py (canal protégé).
Lancer :  python appli_main.py serveur     (professeur)
          python appli_main.py etudiant    (étudiant)"""
import json, sys, time
from crypto_maison import (generer_cles_rsa, cle_de_seance, code_temporaire, tranche_actuelle,
                           JournalScelle)
from mini_tls import ServeurMiniTLS, connecter, empreinte

PORT = 6000
DUREE = 90 * 60       # séance de 90 minutes
RETARD = 15 * 60      # retard après 15 minutes
ESSAIS_MAX = 5        # erreurs permises par minute

class Presence:
    """Toute la logique : séance, code, doublons, essais, journal."""
    def __init__(self):
        self.debut = time.time()
        self.cle = cle_de_seance(b"cle-maitre-du-prof-0123456789ab", "S1")   # clé secrète de séance
        self.liste = {}                    # cne -> (nom, heure, statut)
        self.erreurs = {}                  # ip -> [heures des erreurs]
        self.journal = JournalScelle(self.cle)

    def code(self):
        return code_temporaire(self.cle, tranche_actuelle())

    def valide(self, code):                # accepte le code actuel et le précédent
        t = tranche_actuelle()
        return code in (code_temporaire(self.cle, t), code_temporaire(self.cle, t - 1))

    def enregistrer(self, nom, cne, code, ip):
        maintenant = time.time()
        essais = [h for h in self.erreurs.get(ip, []) if maintenant - h < 60]
        if len(essais) >= ESSAIS_MAX:
            return "Trop d'essais, attends 60 secondes."
        if maintenant - self.debut > DUREE:
            return "Séance terminée."
        if not self.valide(code):
            self.erreurs[ip] = essais + [maintenant]
            return "Code incorrect ou expiré."
        if cne in self.liste:
            return "Présence déjà enregistrée."
        statut = "retard" if maintenant - self.debut > RETARD else "présent"
        self.liste[cne] = (nom, time.strftime("%H:%M:%S"), statut)
        self.journal.ajouter(f"{nom};{cne};{statut}")
        return f"Présence enregistrée ({statut}) ✔"

def serveur():
    print("Création des clés RSA du serveur (à la main, quelques secondes)…")
    pub, priv = generer_cles_rsa(2048)
    p = Presence()
    def traitement(requete):               # une requête = JSON {nom, cne, code}
        d = json.loads(requete)
        return p.enregistrer(d["nom"], d["cne"], d["code"], "client").encode()
    srv = ServeurMiniTLS(pub, priv, traitement, hote="0.0.0.0", port=PORT)
    srv.demarrer()
    print("\nEMPREINTE DU SERVEUR (à donner aux étudiants) :", empreinte(pub))
    print("Le code change toutes les 30 secondes. Ctrl+C pour arrêter.\n")
    try:
        while True:
            print(f"\rCode : {p.code()}   présents : {len(p.liste)}   ", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nListe finale :")
        for cne, (nom, h, s) in p.liste.items():
            print(" ", nom, cne, h, s)
        print("Journal intact :", p.journal.verifier()[0])

def etudiant():
    hote = input("Adresse IP du professeur (127.0.0.1 sur le même PC) : ") or "127.0.0.1"
    emp = input("Empreinte du serveur : ").strip()
    nom = input("Nom et prénom : ")
    cne = input("CNE : ")
    code = input("Code affiché par le professeur : ")
    canal = connecter(hote, PORT, emp)     # refuse un faux serveur
    canal.envoyer(json.dumps({"nom": nom, "cne": cne, "code": code}).encode())
    print(canal.recevoir().decode())

if __name__ == "__main__":
    {"serveur": serveur, "etudiant": etudiant}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
