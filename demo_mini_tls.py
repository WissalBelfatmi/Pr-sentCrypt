"""DÉMONSTRATION du mini-TLS maison : poignée de main, échange protégé, puis 3 attaques."""
import json, socket, time
from crypto_maison import generer_cles_rsa, tranche_actuelle
from mini_tls import (ServeurMiniTLS, connecter, ErreurTLS, empreinte, envoyer_brut, recevoir_brut)
import serveur_presence as SP

def titre(t):
    print("\n" + "=" * 72 + f"\n  {t}\n" + "=" * 72)

def main():
    print("Création des clés RSA du serveur (écrites à la main)…")
    pub, priv = generer_cles_rsa(2048)
    appli = SP.Appli()
    appli.demarrer("Démonstration mini-TLS")
    journal_serveur = []
    def trace(t):
        journal_serveur.append(t)
        print(t)

    def traitement(requete):            # "mini-HTTPS" : une requête = "POST /presence" + JSON
        ligne, _, corps = requete.partition(b"\n")
        if ligne != b"POST /presence":
            return json.dumps({"message": "route inconnue"}).encode()
        d = json.loads(corps)
        statut, rep = appli.enregistrer(d["nom"], d["cne"], d["code"], "mini-tls")
        return json.dumps(rep).encode()

    serveur = ServeurMiniTLS(pub, priv, traitement, trace=trace)
    serveur.demarrer()
    code = appli.code_courant()[0]

    titre("1. POIGNÉE DE MAIN (client et serveur construisent les mêmes clés)")
    canal = connecter("127.0.0.1", serveur.port, empreinte(pub), trace)

    titre("2. ÉCHANGE PROTÉGÉ (mini-HTTPS : la même requête de présence que l'application)")
    requete = b"POST /presence\n" + json.dumps({"nom": "Sara", "cne": "K123", "code": code}).encode()
    print("Requête en clair      :", requete.decode())
    trame = canal.envoyer(requete)
    print("Ce que l'espion voit  :", trame.hex()[:96], "…", f"({len(trame)} octets, illisible)")
    print("Réponse du serveur    :", canal.recevoir().decode())

    titre("3. ATTAQUE A : un pirate modifie 1 bit du message")
    c = connecter("127.0.0.1", serveur.port, empreinte(pub))
    bonne = c.fabriquer(requete.replace(b"Sara", b"Omar"))
    fausse = bytearray(bonne); fausse[12] ^= 1
    envoyer_brut(c.sock, bytes(fausse)); time.sleep(0.3)
    c.sock.close()

    titre("4. ATTAQUE B : un pirate rejoue un ancien message")
    c = connecter("127.0.0.1", serveur.port, empreinte(pub))
    code2 = appli.code_courant()[0]
    m = c.envoyer(b"POST /presence\n" + json.dumps({"nom": "Lina", "cne": "K456", "code": code2}).encode())
    print("Premier envoi        :", c.recevoir().decode())
    envoyer_brut(c.sock, m); time.sleep(0.3)          # même trame renvoyée par le pirate
    c.sock.close()

    titre("5. ATTAQUE C : un faux serveur (homme du milieu) se fait passer pour le vrai")
    pub2, priv2 = generer_cles_rsa(2048)
    faux = ServeurMiniTLS(pub2, priv2, traitement, trace=trace); faux.demarrer()
    faux_refuse = False
    try:
        connecter("127.0.0.1", faux.port, empreinte(pub), trace)
        print("PROBLÈME : le faux serveur a été accepté")
    except ErreurTLS as e:
        faux_refuse = True
        print("[CLIENT ] ✘", e)
    faux.arreter(); serveur.arreter()

    titre("RÉSUMÉ")
    print("Poignée de main RSA + clés AES-CMAC : OK  |  Message chiffré AES-CBC + tag CMAC : OK")
    print("Modification détectée :", any("tag AES-CMAC invalide" in t for t in journal_serveur))
    print("Rejeu détecté         :", any("rejoué" in t for t in journal_serveur))
    print("Faux serveur refusé   :", faux_refuse, "(empreinte différente)")
    print("\nDifférence avec le vrai TLS 1.3 : pas d'autorité de certification, pas d'échange de clés éphémère (ECDHE),")
    print("AES-CBC + CMAC au lieu d'AES-GCM. C'est un modèle pour comprendre, pas pour protéger de vraies données.")

if __name__ == "__main__":
    main()
