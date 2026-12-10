"""Tests automatiques du projet : python tests_projet.py
Ils vérifient la cryptographie (normes officielles), la logique de présence, TLS 1.3 et le mini-TLS."""
import os, shutil, ssl, tempfile, threading, unittest, http.client
import crypto_maison as C
import serveur_presence as SP
import mini_tls as M
from werkzeug.serving import make_server

DOSSIER = os.getcwd()
TMP = tempfile.mkdtemp(prefix="presence_tests_")
for f in ("crypto_maison.py",):
    pass
os.chdir(TMP)
import gen_certificat  # noqa: E402  (importé depuis le dossier du projet via sys.path)
gen_certificat.generer(["localhost", "127.0.0.1"])
PUB_ADMIN, PRIV_ADMIN = C.generer_cles_rsa(2048)
C.sauver_cles_rsa(PUB_ADMIN, PRIV_ADMIN)

def appli_ouverte(t0=1_700_000_000.0):
    t = [t0]
    a = SP.Appli(horloge=lambda: t[0], pin="123456")
    a.demarrer("Test")
    return a, t

class TestCrypto(unittest.TestCase):
    def test_aes_fips197_annexe_c(self):
        clair = bytes.fromhex("00112233445566778899aabbccddeeff")
        cas = [("000102030405060708090a0b0c0d0e0f", "69c4e0d86a7b0430d8cdb78070b4c55a"),
               ("000102030405060708090a0b0c0d0e0f1011121314151617", "dda97ca4864cdfe06eaf70a0ec0d7191"),
               ("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f", "8ea2b7ca516745bfeafc49904b496089")]
        for cle, attendu in cas:
            rk = C.key_expansion(bytes.fromhex(cle))
            ch = C.encrypt_block(clair, rk)
            self.assertEqual(ch.hex(), attendu)
            self.assertEqual(C.decrypt_block(ch, rk), clair)

    def test_cmac_rfc4493(self):
        k = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
        m = bytes.fromhex("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e5130c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")
        _, k1, k2 = C.sous_cles_cmac(k)
        self.assertEqual(k1.hex(), "fbeed618357133667c85e08f7236a8de")
        self.assertEqual(k2.hex(), "f7ddac306ae266ccf90bc11ee46d513b")
        for n, att in [(0, "bb1d6929e95937287fa37d129b756746"), (16, "070a16b46b4d4144f79bdd9dd04a287c"),
                       (40, "dfa66747de9ae63030ca32611497c827"), (64, "51f0bebf7e3b9d92fc49741779363cfe")]:
            self.assertEqual(C.aes_cmac(k, m[:n]).hex(), att)

    def test_rsa_oaep(self):
        pub, priv = C.generer_cles_rsa(2048)
        cle = C.generate_key(256)
        self.assertEqual(C.rsa_dechiffrer(C.rsa_chiffrer(cle, pub), priv), cle)
        autre_pub, autre_priv = C.generer_cles_rsa(2048)
        with self.assertRaises(ValueError):
            C.rsa_dechiffrer(C.rsa_chiffrer(cle, pub), {"n": pub["n"], "d": autre_priv["d"]})

    def test_code_temporaire(self):
        maitre = C.generate_key(256)
        ks = C.cle_de_seance(maitre, "aaaa")
        t = 1_000_000
        code = C.code_temporaire(ks, t)
        self.assertEqual(len(code), 6); self.assertTrue(code.isdigit())
        self.assertEqual(code, C.code_temporaire(ks, t))                       # déterministe
        self.assertTrue(C.verifier_code(ks, code, maintenant=t * 30 + 1))
        self.assertTrue(C.verifier_code(ks, code, maintenant=(t + 1) * 30 + 1))  # tolérance d'une tranche
        self.assertFalse(C.verifier_code(ks, code, maintenant=(t + 2) * 30 + 1)) # expiré
        autre = C.cle_de_seance(maitre, "bbbb")
        self.assertNotEqual(code, C.code_temporaire(autre, t))                  # une autre séance a d'autres codes

    def test_journal_scelle(self):
        j = C.JournalScelle(C.generate_key(256))
        for i in range(5): j.ajouter(f"evenement {i}")
        self.assertEqual(j.verifier(), (True, None))
        modif = list(j.lignes); modif[2] = ("evenement truque", modif[2][1])
        self.assertEqual(j.verifier(modif), (False, 3))                           # modification
        self.assertFalse(j.verifier(j.lignes[:1] + j.lignes[2:])[0])              # suppression
        self.assertFalse(j.verifier([j.lignes[1], j.lignes[0]] + j.lignes[2:])[0])  # réordonnancement

    def test_export_scelle(self):
        blob = C.emballer_octets("nom;cne\nÉlève;1\n".encode(), PUB_ADMIN)
        self.assertEqual(C.ouvrir_octets(blob, PRIV_ADMIN).decode(), "nom;cne\nÉlève;1\n")
        faux = bytearray(blob); faux[-30] ^= 1
        with self.assertRaises(ValueError):
            C.ouvrir_octets(bytes(faux), PRIV_ADMIN)

class TestPresence(unittest.TestCase):
    def test_present_retard_doublon(self):
        a, t = appli_ouverte()
        code = a.code_courant()[0]
        self.assertEqual(a.enregistrer("Sara", "k1", code, "ip1")[1]["statut"], "present")
        self.assertEqual(a.enregistrer("Sara", "K1", code, "ip1")[0], 409)       # même numéro étudiant
        t[0] += 16 * 60
        self.assertEqual(a.enregistrer("Omar", "k2", a.code_courant()[0], "ip2")[1]["statut"], "retard")

    def test_code_expire_et_faux(self):
        a, t = appli_ouverte()
        vieux = a.code_courant()[0]
        t[0] += 120
        self.assertEqual(a.enregistrer("P", "x1", vieux, "ip")[0], 403)
        self.assertEqual(a.enregistrer("P", "x2", "123456" if a.code_courant()[0] != "123456" else "654321", "ip")[0], 403)

    def test_force_brute_bloquee(self):
        a, t = appli_ouverte()
        for i in range(SP.ESSAIS_MAX):
            a.enregistrer("P", f"x{i}", f"{i:06d}" if f"{i:06d}" != a.code_courant()[0] else "999999", "pirate")
        self.assertEqual(a.enregistrer("P", "y", a.code_courant()[0], "pirate")[0], 429)   # même le bon code est refusé
        self.assertEqual(a.enregistrer("Sara", "k9", a.code_courant()[0], "autre-ip")[0], 200)
        t[0] += 61
        self.assertEqual(a.enregistrer("P", "z", a.code_courant()[0], "pirate")[0], 200)  # débloqué après 60 s

    def test_fin_automatique_90_minutes(self):
        a, t = appli_ouverte()
        t[0] += 90 * 60 + 1
        self.assertIsNone(a.seance_ouverte())
        self.assertEqual(a.enregistrer("Sara", "k1", "123456", "ip")[0], 400)
        self.assertTrue(a.journal.verifier()[0])

    def test_api_protegee_et_export(self):
        a, t = appli_ouverte()
        c = SP.creer_app(a).test_client()
        self.assertEqual(c.get("/api/code").status_code, 401)                      # sans PIN
        c.post("/api/prof/login", json={"pin": "000000"}); self.assertEqual(c.get("/api/code").status_code, 401)
        c.post("/api/prof/login", json={"pin": "123456"}); self.assertEqual(c.get("/api/code").status_code, 200)
        c.post("/api/presence", json={"nom": "Sara", "cne": "K1", "code": a.code_courant()[0]})
        self.assertIn("Sara", c.get("/api/export").get_data(as_text=True))
        sceau = c.get("/api/export_scelle").data
        self.assertNotIn(b"Sara", sceau)                                           # illisible
        self.assertIn("Sara", C.ouvrir_octets(sceau, PRIV_ADMIN).decode())          # lisible avec la clé privée RSA
        self.assertTrue(c.get("/api/attaque/journal_falsifie").get_json()["detecte"])

class TestReseauSalle(unittest.TestCase):
    def test_dans_et_hors_salle(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="1", reseau_salle="192.168.137.0/24")
        a.demarrer("Test")
        code = a.code_courant()[0]
        self.assertEqual(a.enregistrer("Ami", "A1", code, "203.0.113.50")[0], 403)      # hors salle, même avec le bon code
        self.assertEqual(a.enregistrer("Ami", "A2", code, "pas-une-ip")[0], 403)
        self.assertEqual(a.enregistrer("Sara", "K1", code, "192.168.137.25")[0], 200)  # dans la salle
        self.assertEqual(a.enregistrer("Prof", "P1", code, "127.0.0.1")[0], 200)       # le PC du professeur
        self.assertTrue(any("hors reseau" in l for l, _ in a.journal.lignes))

    def test_sans_restriction(self):
        a, t = appli_ouverte()
        self.assertEqual(a.enregistrer("X", "X1", a.code_courant()[0], "203.0.113.50")[0], 200)

    def test_attaque_ami_absent_api(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="123456", reseau_salle="192.168.137.0/24")
        a.demarrer("Test")
        c = SP.creer_app(a).test_client(); c.post("/api/prof/login", json={"pin": "123456"})
        r = c.get("/api/attaque/hors_reseau").get_json()
        self.assertTrue(r["actif"] and r["bloque"])

    def test_reseau_automatique(self):
        reseau, ip = SP.reseau_local_automatique()
        self.assertTrue(reseau.endswith("/24"))

class TestAjoutManuel(unittest.TestCase):
    def test_retardataire_ajoute_apres_la_fenetre(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="123456"); a.demarrer("T", fenetre_min=5)
        t[0] += 6 * 60
        self.assertEqual(a.enregistrer("X", "X1", a.code_courant()[0], "192.168.0.5")[0], 403)   # fenêtre fermée
        st, rep = a.ajouter_a_la_main("Retard Etudiant", "x1")
        self.assertEqual(st, 200)
        self.assertEqual(a.presents[0]["statut"], "retard"); self.assertTrue(a.presents[0]["manuel"])
        self.assertEqual(a.ajouter_a_la_main("Autre", "X1")[0], 409)                              # pas deux fois
        self.assertEqual(a.ajouter_a_la_main("", "Z")[0], 400)
        self.assertIn("(ajout manuel)", a.csv())
        ok, _ = a.journal.verifier(); self.assertTrue(ok)
        self.assertTrue(any("ajoute a la main" in l for _, l in a.journal.lignes) or any("ajoute a la main" in str(x) for x in a.journal.lignes))

    def test_ajout_manuel_reserve_au_prof(self):
        a, t = appli_ouverte()
        c = SP.creer_app(a).test_client()
        self.assertEqual(c.post("/api/ajout_manuel", json={"nom": "A", "cne": "A1"}).status_code, 401)

class TestControleSurprise(unittest.TestCase):
    def test_tirage_et_annulation(self):
        a, t = appli_ouverte()
        for i in range(8):
            a.enregistrer(f"E{i}", f"C{i}", a.code_courant()[0], f"192.168.0.{10+i}")
        tires = a.tirage(5)
        self.assertEqual(len(tires), 5); self.assertEqual(len({x["cne"] for x in tires}), 5)
        cne = tires[0]["cne"]
        self.assertTrue(a.resultat_controle(cne, False))
        self.assertEqual(next(p for p in a.presents if p["cne"] == cne)["statut"], "annule")
        self.assertEqual(a.enregistrer("E", cne, a.code_courant()[0], "192.168.0.99")[0], 409)   # il ne peut pas revalider
        ok, _ = a.journal.verifier(); self.assertTrue(ok)

    def test_controle_reserve_au_prof(self):
        a, t = appli_ouverte()
        c = SP.creer_app(a).test_client()
        self.assertEqual(c.post("/api/controle").status_code, 401)

class TestFenetrePresence(unittest.TestCase):
    def test_fenetre_ferme_les_presences(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="123456")
        a.demarrer("Test", fenetre_min=10)
        code = a.code_courant()[0]
        self.assertEqual(a.enregistrer("A", "A1", code, "192.168.0.5")[0], 200)
        t[0] += 9 * 60 + 50                                   # 9 min 50 s : encore ouvert
        self.assertEqual(a.enregistrer("B", "B1", a.code_courant()[0], "192.168.0.6")[0], 200)
        t[0] += 11                                            # 10 min 01 s : fermé
        self.assertEqual(a.fenetre_restante_s(), 0)
        st, rep = a.enregistrer("C", "C1", a.code_courant()[0], "192.168.0.7")
        self.assertEqual(st, 403); self.assertIn("fermée", rep["message"])
        self.assertEqual(len(a.presents), 2)
        self.assertTrue(a.seance_ouverte())                   # la séance, elle, continue

    def test_sans_fenetre_toute_la_seance(self):
        a, t = appli_ouverte()
        self.assertIsNone(a.fenetre_restante_s())
        t[0] += 80 * 60
        self.assertEqual(a.enregistrer("A", "A1", a.code_courant()[0], "192.168.0.5")[0], 200)

    def test_fenetre_via_api(self):
        a, t = appli_ouverte(); a.terminer()
        c = SP.creer_app(a).test_client()
        c.post("/api/prof/login", json={"pin": "123456"})
        c.post("/api/seance/demarrer", json={"nom": "X", "fenetre": 15})
        self.assertEqual(c.get("/api/code").get_json()["fenetre_restante_s"], 15 * 60)

class TestClesPersonnelles(unittest.TestCase):
    """Version 2 : chaque élève a SA clé AES ; le code de la salle ne suffit plus."""
    def app(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="123456", cles_perso=True)
        a.demarrer("Test")
        return a, t

    @staticmethod
    def tag(cle_hex, cne, code):
        return C.aes_cmac(bytes.fromhex(cle_hex), b"PRES" + cne.encode() + code.encode())[:8].hex()

    def test_inscription_puis_presence(self):
        a, t = self.app()
        st, r = a.inscrire("Sara Alami", "k123456", "192.168.0.20")
        self.assertEqual(st, 200); self.assertEqual(len(r["cle"]), 32)
        code = a.code_courant()[0]
        st, rep = a.enregistrer("n'importe quoi", "K123456", code, "192.168.0.20", self.tag(r["cle"], "K123456", code))
        self.assertEqual(st, 200); self.assertEqual(a.presents[0]["nom"], "Sara Alami")

    def test_ami_avec_le_bon_code_mais_sans_la_cle(self):
        a, t = self.app()
        a.inscrire("Sara", "K1", "192.168.0.20")
        code = a.code_courant()[0]
        st, _ = a.enregistrer("Pirate", "K1", code, "192.168.0.21", "")
        self.assertEqual(st, 403)
        st, _ = a.enregistrer("Pirate", "K1", code, "192.168.0.21", "0" * 16)
        self.assertEqual(st, 403); self.assertEqual(a.presents, [])

    def test_cne_non_inscrit_refuse(self):
        a, t = self.app()
        code = a.code_courant()[0]
        st, _ = a.enregistrer("Pirate", "ZZ99", code, "192.168.0.30", "0" * 16)
        self.assertEqual(st, 403)

    def test_la_signature_ne_sert_que_pour_son_code_et_son_cne(self):
        a, t = self.app()
        r1 = a.inscrire("A", "A1", "192.168.0.20")[1]; r2 = a.inscrire("B", "B1", "192.168.0.21")[1]
        code = a.code_courant()[0]
        # la clé de B ne signe pas pour A
        st, _ = a.enregistrer("A", "A1", code, "192.168.0.99", self.tag(r2["cle"], "A1", code))
        self.assertEqual(st, 403)
        # une signature faite pour un ancien code ne marche pas avec un autre code
        vieille = self.tag(r1["cle"], "A1", "000000")
        st, _ = a.enregistrer("A", "A1", code, "192.168.0.99", vieille)
        self.assertEqual(st, 403)

    def test_un_appareil_une_inscription(self):
        a, t = self.app()
        self.assertEqual(a.inscrire("A", "A1", "192.168.0.20")[0], 200)
        self.assertEqual(a.inscrire("B", "B1", "192.168.0.20")[0], 429)
        self.assertEqual(a.inscrire("A bis", "A1", "192.168.0.50")[0], 409)       # même CNE : déjà pris
        self.assertEqual(a.inscrire("C", "C1", "127.0.0.1")[0], 200)              # localhost (tests du prof) : libre
        self.assertEqual(a.inscrire("D", "D1", "127.0.0.1")[0], 200)

    def test_inscription_seulement_dans_la_salle(self):
        t = [1_700_000_000.0]
        a = SP.Appli(horloge=lambda: t[0], pin="123456", cles_perso=True, reseau_salle="192.168.0.0/24")
        a.demarrer("Test")
        self.assertEqual(a.inscrire("A", "A1", "10.0.0.5")[0], 403)
        self.assertEqual(a.inscrire("A", "A1", "192.168.0.5")[0], 200)

    def test_cles_sauvegardees_dans_un_fichier(self):
        f = os.path.join(TMP, "eleves_test.json")
        if os.path.exists(f): os.remove(f)
        a = SP.Appli(pin="123456", cles_perso=True, fichier_eleves=f); a.demarrer("T")
        cle = a.inscrire("A", "A1", "192.168.0.20")[1]["cle"]
        b = SP.Appli(pin="123456", cles_perso=True, fichier_eleves=f)
        self.assertEqual(b.eleves["A1"]["cle"], cle)

    def test_javascript_et_python_donnent_la_meme_signature(self):
        import shutil, subprocess
        if not shutil.which("node"): self.skipTest("node absent")
        import pages
        js = pages.CMAC_JS + ";console.log(AESJS.signature('000102030405060708090a0b0c0d0e0f','K123456','424242'))"
        sortie = subprocess.run(["node", "-e", js], capture_output=True, text=True).stdout.strip()
        self.assertEqual(sortie, self.tag("000102030405060708090a0b0c0d0e0f", "K123456", "424242"))

class TestJournalDirect(unittest.TestCase):
    def test_journal_recent(self):
        a, t = appli_ouverte()
        c = SP.creer_app(a).test_client()
        self.assertEqual(c.get("/api/journal/recent").status_code, 401)
        c.post("/api/prof/login", json={"pin": "123456"})
        c.post("/api/presence", json={"nom": "P", "cne": "X1", "code": "000000"})
        j = c.get("/api/journal/recent").get_json()
        self.assertTrue(any("REFUS" in l for l in j["lignes"]))

class TestTLS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = make_server("127.0.0.1", 0, SP.creer_app(SP.Appli()), threaded=True, ssl_context=SP.contexte_tls())
        cls.port = cls.srv.server_port
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def ctx(self, maxi=None):
        c = ssl.create_default_context(cafile="certificat.pem"); c.minimum_version = ssl.TLSVersion.TLSv1_2
        if maxi: c.maximum_version = maxi
        return c

    def test_tls13_accepte(self):
        h = http.client.HTTPSConnection("localhost", self.port, context=self.ctx()); h.connect()
        self.assertEqual(h.sock.version(), "TLSv1.3"); h.close()

    def test_tls12_refuse(self):
        with self.assertRaises((ssl.SSLError, OSError)):
            http.client.HTTPSConnection("localhost", self.port, context=self.ctx(ssl.TLSVersion.TLSv1_2)).connect()

    def test_certificat_inconnu_refuse(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            http.client.HTTPSConnection("localhost", self.port, context=ssl.create_default_context(), timeout=5).connect()

    def test_espion_http_vs_https(self):
        import demo_http_vs_https as D
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            http_lisible, https_lisible = D.main()
        self.assertTrue(http_lisible); self.assertFalse(https_lisible)

class TestMiniTLS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub, cls.priv = C.generer_cles_rsa(2048)
        cls.srv = M.ServeurMiniTLS(cls.pub, cls.priv, lambda r: b"echo:" + r); cls.srv.demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.srv.arreter()

    def test_echange(self):
        c = M.connecter("127.0.0.1", self.srv.port, M.empreinte(self.pub))
        c.envoyer(b"bonjour"); self.assertEqual(c.recevoir(), b"echo:bonjour")
        c.envoyer(b"deuxieme"); self.assertEqual(c.recevoir(), b"echo:deuxieme")

    def test_modification_detectee(self):
        c = M.connecter("127.0.0.1", self.srv.port)
        t = bytearray(c.fabriquer(b"x" * 20)); t[10] ^= 1
        M.envoyer_brut(c.sock, bytes(t)); c.sock.settimeout(2)
        with self.assertRaises((M.ErreurTLS, OSError)): c.recevoir()                 # le serveur ferme la connexion

    def test_rejeu_detecte(self):
        c = M.connecter("127.0.0.1", self.srv.port)
        t = c.envoyer(b"a"); c.recevoir()
        M.envoyer_brut(c.sock, t); c.sock.settimeout(2)
        with self.assertRaises((M.ErreurTLS, OSError)): c.recevoir()

    def test_faux_serveur_refuse(self):
        pub2, priv2 = C.generer_cles_rsa(2048)
        faux = M.ServeurMiniTLS(pub2, priv2, lambda r: r); faux.demarrer()
        with self.assertRaises(M.ErreurTLS):
            M.connecter("127.0.0.1", faux.port, M.empreinte(self.pub))
        faux.arreter()

if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        os.chdir(DOSSIER); shutil.rmtree(TMP, ignore_errors=True)
