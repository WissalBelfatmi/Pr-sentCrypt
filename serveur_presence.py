"""Application de PRÉSENCE : codes temporaires AES-CMAC, séance de 90 minutes, HTTPS en TLS 1.3.

Lancer (HTTPS, recommandé) :  python serveur_presence.py
Autres options             :  --http (sans TLS, pour la démonstration "espion")  --port 5443  --pin 123456
                              --ip 192.168.1.20 (ajoute l'adresse du PC dans le certificat pour le téléphone)
"""
import argparse, csv, io, ipaddress, json, os, re, secrets, socket, ssl, sys, threading, time
from datetime import datetime
from flask import Flask, jsonify, request, session, Response
from crypto_maison import (generate_key, aes_cmac, cle_de_seance, code_temporaire, tranche_actuelle, verifier_code, PAS,
                           JournalScelle, emballer_octets, charger_pub, charger_priv, sauver_cles_rsa, generer_cles_rsa)
import pages

DUREE_SEANCE_MIN = 90        # une séance dure 1h30
RETARD_APRES_MIN = 15        # au-delà de 15 minutes : "en retard"
ESSAIS_MAX = 5               # 5 mauvais codes par minute et par appareil, puis blocage
FENETRE_S = 60

class Appli:
    """Toute la mémoire du serveur (une seule séance à la fois)."""
    def __init__(self, duree_min=DUREE_SEANCE_MIN, retard_min=RETARD_APRES_MIN, horloge=time.time, pin=None, cle_maitre=None, reseau_salle=None, cles_perso=False, fichier_eleves=None, fenetre_min=None):
        self.cle_maitre = cle_maitre or generate_key(256)            # secret du serveur, jamais envoyé
        self.journal = JournalScelle(self.cle_maitre)
        self.duree_min, self.retard_min, self.horloge = duree_min, retard_min, horloge
        self.pin = pin or f"{secrets.randbelow(10**6):06d}"
        self.seance = None                              # dict si une séance est ouverte
        self.presents = []                              # liste de dicts
        self.echecs = {}                                # ip -> [horodatages des mauvais codes]
        self.verrou = threading.Lock()
        self.blocages_notes = {}
        self.fenetre_min = fenetre_min                  # minutes pendant lesquelles on accepte les présences (None = toute la séance)
        self.cles_perso = cles_perso                    # vrai : chaque élève a SA clé AES (version 2)
        self.fichier_eleves = fichier_eleves            # ex. "eleves.json" (sinon : en mémoire seulement)
        self.eleves = {}                                # cne -> {"nom", "cle" (hex), "ip"}
        if fichier_eleves and os.path.exists(fichier_eleves):
            with open(fichier_eleves, encoding="utf-8") as f:
                self.eleves = json.load(f)
        self.reseau_salle = ipaddress.ip_network(reseau_salle, strict=False) if reseau_salle else None   # ex. 192.168.137.0/24

    # ---------- séance ----------
    def maintenant(self):
        return self.horloge()

    def seance_ouverte(self):
        s = self.seance
        if s and self.maintenant() >= s["fin"]:
            self.terminer("fin automatique après %d minutes" % self.duree_min)
        return self.seance

    def demarrer(self, nom, fenetre_min=None):
        with self.verrou:
            if self.seance_ouverte():
                return False
            ident = secrets.token_hex(4)
            t = self.maintenant()
            self.seance = {"id": ident, "nom": nom[:60] or "Séance", "debut": t, "fin": t + self.duree_min * 60,
                           "cle": cle_de_seance(self.cle_maitre, ident)}
            f = fenetre_min if fenetre_min is not None else self.fenetre_min
            self.seance["fenetre_fin"] = t + f * 60 if f else None          # fin de la fenêtre de présence
            if f:
                self.journal.ajouter(f"{self.stamp()} FENETRE presences acceptees pendant {f} min")
            self.presents = []
            self.journal.ajouter(f"{self.stamp()} DEBUT seance={ident} nom={self.seance['nom']} duree={self.duree_min}min")
            return True

    def terminer(self, raison="arrêtée par le professeur"):
        if self.seance:
            self.journal.ajouter(f"{self.stamp()} FIN seance={self.seance['id']} ({raison}) presents={len(self.presents)}")
            self.seance = None

    def stamp(self):
        return datetime.fromtimestamp(self.maintenant()).strftime("%Y-%m-%d %H:%M:%S")

    def fenetre_restante_s(self):
        """Secondes restantes dans la fenêtre de présence (None = pas de limite, 0 = fermée)."""
        s = self.seance
        if not s or not s.get("fenetre_fin"):
            return None
        return max(0, int(s["fenetre_fin"] - self.maintenant()))

    # ---------- codes ----------
    def code_courant(self):
        s = self.seance_ouverte()
        if not s:
            return None
        t = tranche_actuelle(self.maintenant())
        return code_temporaire(s["cle"], t), PAS - int(self.maintenant() % PAS)

    # ---------- présence ----------
    def dans_la_salle(self, ip):
        """Vrai si l'adresse IP vient du réseau de la salle (ou si aucune restriction n'est activée)."""
        if self.reseau_salle is None:
            return True
        try:
            adresse = ipaddress.ip_address(ip)
        except ValueError:
            return False
        return adresse.is_loopback or adresse in self.reseau_salle

    @staticmethod
    def est_local(ip):
        """Le PC du professeur (localhost) n'est pas limité à une inscription : c'est lui qui fait les tests."""
        try:
            return ipaddress.ip_address(ip).is_loopback
        except ValueError:
            return False

    def bloque(self, ip):
        t = self.maintenant()
        self.echecs[ip] = [x for x in self.echecs.get(ip, []) if t - x < FENETRE_S]
        return len(self.echecs[ip]) >= ESSAIS_MAX

    # ---------- inscription : chaque élève reçoit SA clé AES-128 ----------
    def inscrire(self, nom, cne, ip):
        nom, cne = nom.strip()[:60], cne.strip().upper()[:20]
        with self.verrou:
            if not self.seance_ouverte():
                return 400, {"message": "Aucune séance ouverte : inscris-toi en salle pendant la séance."}
            if not self.dans_la_salle(ip):
                self.journal.ajouter(f"{self.stamp()} REFUS inscription hors reseau de la salle ip={ip}")
                return 403, {"message": "Tu n'es pas sur le réseau Wi-Fi de la salle."}
            if not nom or not re.fullmatch(r"[A-Z0-9]{2,20}", cne):
                return 400, {"message": "Remplis ton nom et ton numéro étudiant (lettres et chiffres)."}
            if cne in self.eleves:
                self.journal.ajouter(f"{self.stamp()} REFUS inscription deja faite cne={cne} ip={ip}")
                return 409, {"message": "Ce numéro étudiant est déjà inscrit sur un autre appareil."}
            if not self.est_local(ip) and any(e["ip"] == ip for e in self.eleves.values()):
                self.journal.ajouter(f"{self.stamp()} REFUS inscription : cet appareil a deja inscrit un eleve cne={cne} ip={ip}")
                return 429, {"message": "Un appareil ne peut inscrire qu'un seul étudiant."}
            cle = generate_key(128)
            self.eleves[cne] = {"nom": nom, "cle": cle.hex(), "ip": ip}
            if self.fichier_eleves:
                with open(self.fichier_eleves, "w", encoding="utf-8") as f:
                    json.dump(self.eleves, f)
            self.journal.ajouter(f"{self.stamp()} INSCRIPTION cne={cne} nom={nom} ip={ip}")
            return 200, {"cle": cle.hex(), "nom": nom, "cne": cne, "message": "Appareil inscrit ✔"}

    def enregistrer(self, nom, cne, code, ip, tag=""):
        nom, cne, code = nom.strip()[:60], cne.strip().upper()[:20], code.strip()
        with self.verrou:
            s = self.seance_ouverte()
            if not s:
                return 400, {"statut": "refus", "message": "Aucune séance ouverte."}
            if self.fenetre_restante_s() == 0:
                self.journal.ajouter(f"{self.stamp()} REFUS fenetre de presence fermee cne={cne} ip={ip}")
                return 403, {"statut": "refus", "message": "La fenêtre de présence est fermée."}
            if not self.dans_la_salle(ip):
                self.journal.ajouter(f"{self.stamp()} REFUS hors reseau de la salle ip={ip}")
                return 403, {"statut": "refus", "message": "Tu n'es pas sur le réseau Wi-Fi de la salle."}
            if self.bloque(ip):
                dernier = self.blocages_notes.get(ip, -FENETRE_S)
                if self.maintenant() - dernier >= FENETRE_S:          # une seule ligne de journal par minute et par adresse
                    self.blocages_notes[ip] = self.maintenant()
                    self.journal.ajouter(f"{self.stamp()} BLOQUE ip={ip} (trop d'essais : 5 erreurs en moins d'une minute)")
                return 429, {"statut": "bloque", "message": f"Trop d'essais : patiente {FENETRE_S} secondes."}
            if not nom or not cne or not (code.isdigit() and len(code) == 6):
                return 400, {"statut": "refus", "message": "Remplis ton nom, ton numéro étudiant et le code à 6 chiffres."}
            if not verifier_code(s["cle"], code, self.maintenant()):
                self.echecs.setdefault(ip, []).append(self.maintenant())
                self.journal.ajouter(f"{self.stamp()} REFUS code invalide ou expire cne={cne} ip={ip}")
                return 403, {"statut": "refus", "message": "Code incorrect ou expiré."}
            if any(p["cne"] == cne for p in self.presents):
                self.journal.ajouter(f"{self.stamp()} REFUS deja enregistre cne={cne} ip={ip}")
                return 409, {"statut": "refus", "message": "Présence déjà enregistrée pour ce numéro étudiant."}
            if self.cles_perso:
                eleve = self.eleves.get(cne)
                if not eleve:
                    self.echecs.setdefault(ip, []).append(self.maintenant())
                    self.journal.ajouter(f"{self.stamp()} REFUS non inscrit cne={cne} ip={ip}")
                    return 403, {"statut": "refus", "message": "Ce numéro étudiant n'est pas inscrit sur un appareil."}
                attendu = aes_cmac(bytes.fromhex(eleve["cle"]), b"PRES" + cne.encode() + code.encode())[:8].hex()
                if not secrets.compare_digest(attendu.encode(), str(tag).strip().lower().encode("utf-8", "ignore")):
                    self.echecs.setdefault(ip, []).append(self.maintenant())
                    self.journal.ajouter(f"{self.stamp()} REFUS signature personnelle invalide cne={cne} ip={ip}")
                    return 403, {"statut": "refus", "message": "Signature personnelle invalide : il faut l'appareil de cet étudiant."}
                nom = eleve["nom"]
            minutes = (self.maintenant() - s["debut"]) / 60
            statut = "present" if minutes <= self.retard_min else "retard"
            heure = datetime.fromtimestamp(self.maintenant()).strftime("%H:%M:%S")
            self.presents.append({"nom": nom, "cne": cne, "heure": heure, "statut": statut})
            self.journal.ajouter(f"{self.stamp()} {statut.upper()} cne={cne} nom={nom} ip={ip}")
            return 200, {"statut": statut, "message": ("Présence enregistrée ✔" if statut == "present" else f"Présence enregistrée (en retard, {int(minutes)} min) ✔")}

    # ---------- ajout à la main par le professeur (retardataires) ----------
    def ajouter_a_la_main(self, nom, cne):
        nom, cne = nom.strip()[:60], cne.strip().upper()[:20]
        with self.verrou:
            if not self.seance_ouverte():
                return 400, {"message": "Aucune séance ouverte."}
            if not nom or not re.fullmatch(r"[A-Z0-9]{2,20}", cne):
                return 400, {"message": "Remplis le nom et le numéro étudiant (lettres et chiffres)."}
            if any(p["cne"] == cne for p in self.presents):
                return 409, {"message": "Ce numéro étudiant est déjà dans la liste."}
            heure = datetime.fromtimestamp(self.maintenant()).strftime("%H:%M:%S")
            self.presents.append({"nom": nom, "cne": cne, "heure": heure, "statut": "retard", "manuel": True})
            self.journal.ajouter(f"{self.stamp()} RETARD cne={cne} nom={nom} (ajoute a la main par le professeur)")
            return 200, {"message": f"{nom} ajouté(e) comme retardataire ✔"}

    # ---------- contrôle surprise ----------
    def tirage(self, n=5):
        """Tire au sort n étudiants présents : le professeur les appelle dans la salle."""
        with self.verrou:
            candidats = [p for p in self.presents if p["statut"] in ("present", "retard")]
            choisis = secrets.SystemRandom().sample(candidats, min(n, len(candidats)))
            if choisis:
                self.journal.ajouter(f"{self.stamp()} CONTROLE tirage au sort : " + ", ".join(p["cne"] for p in choisis))
            return [{"nom": p["nom"], "cne": p["cne"]} for p in choisis]

    def resultat_controle(self, cne, present):
        with self.verrou:
            p = next((x for x in self.presents if x["cne"] == cne), None)
            if not p:
                return False
            if present:
                self.journal.ajouter(f"{self.stamp()} CONTROLE OK cne={cne} (present dans la salle)")
            else:
                p["statut"] = "annule"
                self.journal.ajouter(f"{self.stamp()} CONTROLE ABSENT cne={cne} (presence annulee par le professeur)")
            return True

    def csv(self):
        sortie = io.StringIO()
        w = csv.writer(sortie, delimiter=";")
        w.writerow(["nom", "cne", "heure", "statut"])
        for p in self.presents:
            w.writerow([p["nom"], p["cne"], p["heure"], p["statut"] + (" (ajout manuel)" if p.get("manuel") else "")])
        ok, _ = self.journal.verifier()
        dernier = self.journal.lignes[-1][1] if self.journal.lignes else "-"
        w.writerow([]); w.writerow(["sceau_journal_AES-CMAC", dernier, "journal_intact", ok])
        return sortie.getvalue()


def creer_app(appli):
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict")

    def prof():
        return session.get("prof") is True

    def refuser():
        return jsonify({"message": "Réservé au professeur."}), 401

    @app.after_request
    def entetes(r):
        r.headers["Cache-Control"] = "no-store"
        r.headers["X-Content-Type-Options"] = "nosniff"
        if request.is_secure:
            r.headers["Strict-Transport-Security"] = "max-age=31536000"
        return r

    @app.get("/")
    @app.get("/etudiant")
    def etudiant():
        return pages.PAGE_ETUDIANT

    @app.get("/manifest.json")
    def manifest():
        return jsonify({"name": "Présence CMAC", "short_name": "Présence", "start_url": "/etudiant", "display": "standalone",
                        "background_color": "#0f1d1a", "theme_color": "#0f1d1a"})

    @app.get("/prof")
    def page_prof():
        return pages.PAGE_PROF if prof() else pages.PAGE_LOGIN

    @app.get("/attaque")
    def page_attaque():
        return pages.PAGE_ATTAQUE if prof() else pages.PAGE_LOGIN

    @app.post("/api/prof/login")
    def login():
        pin = str((request.get_json(silent=True) or {}).get("pin", ""))
        if secrets.compare_digest(pin, appli.pin):
            session["prof"] = True
            return jsonify({"ok": True})
        return jsonify({"ok": False}), 403

    @app.get("/api/etat")
    def etat():
        s = appli.seance_ouverte()
        if not s:
            return jsonify({"ouverte": False, "cles_perso": appli.cles_perso})
        return jsonify({"ouverte": True, "nom": s["nom"], "restant_min": max(0, int((s["fin"] - appli.maintenant()) / 60)),
                        "reseau": str(appli.reseau_salle) if appli.reseau_salle else None, "cles_perso": appli.cles_perso,
                        "fenetre_restante_s": appli.fenetre_restante_s()})

    @app.post("/api/inscription")
    def inscription():
        d = request.get_json(silent=True) or {}
        statut, rep = appli.inscrire(str(d.get("nom", "")), str(d.get("cne", "")), request.remote_addr or "?")
        return jsonify(rep), statut

    @app.post("/api/seance/demarrer")
    def demarrer():
        if not prof(): return refuser()
        d = request.get_json(silent=True) or {}
        try:
            f = int(d.get("fenetre") or 0)
        except (TypeError, ValueError):
            f = 0
        ok = appli.demarrer(str(d.get("nom", "")), f if 0 < f <= 90 else None)
        return jsonify({"ok": ok})

    @app.post("/api/seance/terminer")
    def terminer():
        if not prof(): return refuser()
        with appli.verrou:
            appli.terminer()
        return jsonify({"ok": True})

    @app.get("/api/code")
    def api_code():
        if not prof(): return refuser()
        s = appli.seance_ouverte()
        if not s:
            return jsonify({"ouverte": False})
        code, restant = appli.code_courant()
        return jsonify({"ouverte": True, "nom": s["nom"], "code": code, "restant_s": restant,
                        "restant_min": max(0, int((s["fin"] - appli.maintenant()) / 60)),
                        "reseau": str(appli.reseau_salle) if appli.reseau_salle else None,
                        "fenetre_restante_s": appli.fenetre_restante_s()})

    @app.post("/api/presence")
    def presence():
        d = request.get_json(silent=True) or {}
        ip = request.remote_addr or "?"
        statut, rep = appli.enregistrer(str(d.get("nom", "")), str(d.get("cne", "")), str(d.get("code", "")), ip, d.get("tag", ""))
        return jsonify(rep), statut

    @app.post("/api/ajout_manuel")
    def ajout_manuel():
        if not prof(): return refuser()
        d = request.get_json(silent=True) or {}
        statut, rep = appli.ajouter_a_la_main(str(d.get("nom", "")), str(d.get("cne", "")))
        return jsonify(rep), statut

    @app.post("/api/controle")
    def controle():
        if not prof(): return refuser()
        return jsonify({"tires": appli.tirage(5)})

    @app.post("/api/controle/resultat")
    def controle_resultat():
        if not prof(): return refuser()
        d = request.get_json(silent=True) or {}
        return jsonify({"ok": appli.resultat_controle(str(d.get("cne", "")), bool(d.get("present")))})

    @app.get("/api/liste")
    def liste():
        if not prof(): return refuser()
        ok, ligne = appli.journal.verifier()
        refus = sum(1 for t, _ in appli.journal.lignes if " REFUS " in t or " BLOQUE " in t)
        return jsonify({"lignes": appli.presents, "presents": sum(p["statut"] == "present" for p in appli.presents),
                        "retards": sum(p["statut"] == "retard" for p in appli.presents), "refus": refus,
                        "journal_ok": ok, "journal_ligne": ligne, "nb_lignes": len(appli.journal.lignes)})

    @app.get("/api/export")
    def export():
        if not prof(): return refuser()
        return Response(appli.csv(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=presence.csv"})

    @app.get("/api/export_scelle")
    def export_scelle():
        """Liste + journal chiffrés en AES, clé AES protégée par la clé publique RSA de l'administration."""
        if not prof(): return refuser()
        contenu = appli.csv() + "\n# JOURNAL\n" + "\n".join(f"{t};{tag}" for t, tag in appli.journal.lignes)
        blob = emballer_octets(contenu.encode("utf-8"), charger_pub())
        return Response(blob, mimetype="application/octet-stream",
                        headers={"Content-Disposition": "attachment; filename=presence.sceau"})

    @app.get("/api/journal/recent")
    def journal_recent():
        """Les dernières lignes du journal, pour l'affichage en direct sur la page du professeur."""
        if not prof(): return refuser()
        lignes = [t for t, _ in appli.journal.lignes[-12:]]
        return jsonify({"lignes": lignes[::-1], "total": len(appli.journal.lignes)})

    @app.get("/api/journal/verifier")
    def verifier():
        if not prof(): return refuser()
        ok, ligne = appli.journal.verifier()
        return jsonify({"intact": ok, "ligne": ligne})

    # ---------- aides pour la démonstration d'attaque ----------
    @app.get("/api/attaque/ancien_code")
    def ancien_code():
        if not prof(): return refuser()
        s = appli.seance_ouverte()
        if not s: return jsonify({"code": "000000"})
        return jsonify({"code": code_temporaire(s["cle"], tranche_actuelle(appli.maintenant()) - 4)})

    @app.get("/api/attaque/journal_falsifie")
    def journal_falsifie():
        if not prof(): return refuser()
        copie = list(appli.journal.lignes)
        if not copie:
            return jsonify({"detecte": False, "ligne": 0, "message": "journal vide"})
        i = len(copie) // 2
        copie[i] = (copie[i][0].replace("cne=", "cne=FAUX", 1) if "cne=" in copie[i][0] else copie[i][0] + " (modifié)", copie[i][1])
        ok, ligne = appli.journal.verifier(copie)
        return jsonify({"detecte": not ok, "ligne": i + 1, "message": f"FALSIFICATION DÉTECTÉE à la ligne {ligne}" if not ok else "non détectée"})

    @app.get("/api/attaque/hors_reseau")
    def hors_reseau():
        """Simule un ami absent : bonne personne, BON code, mais adresse IP hors de la salle."""
        if not prof(): return refuser()
        s = appli.seance_ouverte()
        if appli.reseau_salle is None:
            return jsonify({"actif": False, "message": "Restriction non activée : relance le serveur avec --salle"})
        if not s:
            return jsonify({"actif": False, "message": "Démarre d'abord une séance."})
        code = appli.code_courant()[0]
        statut, rep = appli.enregistrer("Ami absent", "AMI1", code, "203.0.113.50")
        return jsonify({"actif": True, "bloque": statut != 200, "code_utilise": code, "message": rep["message"]})

    return app


def reseau_local_automatique():
    """Trouve le réseau local du PC (ex. 192.168.137.0/24) : c'est le réseau Wi-Fi de la salle."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        s.close()
    return str(ipaddress.ip_network(f"{ip}/24", strict=False)), ip


def contexte_tls(certfile="certificat.pem", keyfile="cle_serveur.pem"):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3          # TLS 1.3 OBLIGATOIRE : TLS 1.2 et plus ancien sont refusés
    ctx.load_cert_chain(certfile, keyfile)
    return ctx


def preparer_fichiers(ips):
    if not (os.path.exists("certificat.pem") and os.path.exists("cle_serveur.pem")) or ips:
        import gen_certificat
        gen_certificat.generer(["localhost", "127.0.0.1"] + ips)
    if not os.path.exists("admin_publique.txt"):
        print("Création des clés RSA de l'administration (écrites à la main, quelques secondes)…")
        pub, priv = generer_cles_rsa(2048)
        sauver_cles_rsa(pub, priv)
        print("  admin_publique.txt (sur le serveur) / admin_privee.txt (à garder AILLEURS : c'est elle qui ouvre l'export scellé)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--http", action="store_true", help="sans TLS (démonstration uniquement)")
    p.add_argument("--port", type=int, default=None)
    p.add_argument("--pin", default=None)
    p.add_argument("--ip", action="append", default=[], help="adresse IP du PC (pour le téléphone)")
    p.add_argument("--salle", action="store_true", help="accepter les présences seulement depuis le réseau local du PC")
    p.add_argument("--fenetre", type=int, default=None, help="minutes pendant lesquelles les présences sont acceptées (ex. 15)")
    p.add_argument("--sans-cle", action="store_true", help="désactive les clés personnelles (version 1 : un code pour tous)")
    p.add_argument("--reseau", default=None, help="réseau autorisé, ex. 192.168.137.0/24")
    a = p.parse_args()
    reseau = a.reseau
    if a.salle and not reseau:
        reseau, ip_pc = reseau_local_automatique()
        if not a.ip:
            a.ip = [ip_pc]            # le certificat doit contenir l'adresse du PC
    preparer_fichiers(a.ip)
    appli = Appli(pin=a.pin, reseau_salle=reseau, fenetre_min=a.fenetre, cles_perso=not a.sans_cle, fichier_eleves=None if a.sans_cle else "eleves.json")
    app = creer_app(appli)
    port = a.port or (5000 if a.http else 5443)
    from werkzeug.serving import run_simple
    print("\n" + "=" * 64)
    print(f"  PIN PROFESSEUR : {appli.pin}")
    schema = "http" if a.http else "https"
    print(f"  Professeur : {schema}://localhost:{port}/prof")
    print(f"  Étudiants  : {schema}://<adresse-du-PC>:{port}/etudiant")
    print("  Protocole  :", "HTTP (non chiffré !)" if a.http else "HTTPS, TLS 1.3 obligatoire")
    print("  Réseau     :", f"présences acceptées seulement depuis {reseau}" if reseau else "pas de restriction (ajoute --salle)")
    print("=" * 64 + "\n")
    run_simple("0.0.0.0", port, app, ssl_context=None if a.http else contexte_tls(), threaded=True, use_reloader=False)
