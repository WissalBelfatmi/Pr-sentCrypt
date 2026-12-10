"""Petites expériences pour COMPRENDRE le projet, une par une.
Lancer :  python experiences.py 1     (puis 2, 3, 4, 5)"""
import sys
import crypto_maison as C

CLE = bytes.fromhex("000102030405060708090a0b0c0d0e0f")   # clé secrète d'exemple

def titre(t):
    print("\n" + "=" * 60 + "\n" + t + "\n" + "=" * 60)

def exp1():
    titre("1. AES-CMAC : la machine à tags")
    a = C.aes_cmac(CLE, b"bonjour")
    print("tag de 'bonjour'          :", a.hex())
    print("même message, même clé    :", C.aes_cmac(CLE, b"bonjour").hex(), " -> identique")
    print("une lettre change (bonjouR):", C.aes_cmac(CLE, b"bonjouR").hex(), " -> tout est différent")
    print("autre clé                  :", C.aes_cmac(bytes(16), b"bonjour").hex(), " -> différent aussi")
    print("\nA retenir : sans la clé, impossible de calculer le bon tag.")

def exp2():
    titre("2. Le code à 6 chiffres")
    cle_seance = C.cle_de_seance(CLE, "S1")
    t = C.tranche_actuelle()
    print("numéro de la tranche de 30 s (temps // 30) :", t)
    code = C.code_temporaire(cle_seance, t)
    print("code de cette tranche      :", code)
    print("code de la tranche suivante:", C.code_temporaire(cle_seance, t + 1), " -> il change")
    print("le serveur accepte", code, "?", C.verifier_code(cle_seance, code))
    print("le serveur accepte 000000 ?", C.verifier_code(cle_seance, "000000"))
    print("\nA retenir : le serveur refait le même calcul et compare.")

def appli(**kw):
    import serveur_presence as SP
    t = [1_700_000_000.0]
    a = SP.Appli(horloge=lambda: t[0], pin="1", **kw)
    a.demarrer("Test")
    return a, t

def exp3():
    titre("3. Les règles du serveur (classe Appli, fonction enregistrer)")
    a, t = appli()
    code = a.code_courant()[0]
    print("bon code, Sara          ->", a.enregistrer("Sara", "K1", code, "ip1")[1]["message"])
    print("Sara essaie encore      ->", a.enregistrer("Sara", "K1", code, "ip1")[1]["message"])
    print("code faux               ->", a.enregistrer("Omar", "K2", "000000", "ip2")[1]["message"])
    for i in range(5):
        a.enregistrer("Pirate", f"X{i}", "111111", "ip3")
    print("après 5 erreurs, bon code ->", a.enregistrer("Pirate", "X9", code, "ip3")[1]["message"])
    t[0] += 16 * 60
    code2 = a.code_courant()[0]
    print("arrivée 16 min après    ->", a.enregistrer("Lina", "K3", code2, "ip4")[1]["statut"], "(retard après 15 min)")

def exp4():
    titre("4. Le journal scellé")
    j = C.JournalScelle(CLE)
    j.ajouter("Sara present"); j.ajouter("Omar retard"); j.ajouter("Lina present")
    print("journal intact ?", j.verifier()[0])
    j.lignes[1] = ("Omar present", j.lignes[1][1])
    print("on change la ligne 2 (retard -> present)")
    ok, ligne = j.verifier()
    print("journal intact ?", ok, "| première ligne fausse :", ligne)
    print("\nA retenir : chaque tag dépend du tag d'avant, donc toute modification casse la chaîne.")

def exp5():
    titre("5. Le réseau de la salle")
    a, t = appli(reseau_salle="192.168.137.0/24")
    code = a.code_courant()[0]
    print("réseau autorisé : 192.168.137.0/24 (le hotspot du PC)")
    print("téléphone de Sara  192.168.137.25 ->", a.enregistrer("Sara", "K1", code, "192.168.137.25")[1]["message"])
    print("ami chez lui       203.0.113.50   ->", a.enregistrer("Ami", "A1", code, "203.0.113.50")[1]["message"], "(même avec le BON code)")
    print("\nA retenir : le serveur regarde l'adresse IP de chaque téléphone.")

if __name__ == "__main__":
    n = sys.argv[1] if len(sys.argv) > 1 else ""
    exps = {"1": exp1, "2": exp2, "3": exp3, "4": exp4, "5": exp5}
    exps.get(n, lambda: print(__doc__))()
