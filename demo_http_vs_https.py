"""DÉMONSTRATION "ESPION" : la même présence envoyée en HTTP puis en HTTPS (TLS 1.3).
Un espion (relais TCP) se place entre le téléphone et le serveur et affiche tout ce qui passe.
Aucun droit administrateur ni Wireshark nécessaire."""
import http.client, json, socket, ssl, threading, time
from werkzeug.serving import make_server
import serveur_presence as SP

class Espion:
    """Relais TCP transparent : il transmet tout, mais garde une copie de ce qu'il voit."""
    def __init__(self, port_cible, hote="127.0.0.1"):
        self.cible, self.hote = port_cible, hote
        self.capture = bytearray()
        self.ecoute = socket.socket(); self.ecoute.bind((hote, 0)); self.ecoute.listen(5)
        self.port = self.ecoute.getsockname()[1]
        threading.Thread(target=self._boucle, daemon=True).start()

    def _boucle(self):
        while True:
            try:
                client, _ = self.ecoute.accept()
            except OSError:
                return
            serveur = socket.create_connection((self.hote, self.cible))
            threading.Thread(target=self._pompe, args=(client, serveur), daemon=True).start()
            threading.Thread(target=self._pompe, args=(serveur, client), daemon=True).start()

    def _pompe(self, a, b):
        try:
            while True:
                d = a.recv(65536)
                if not d: break
                self.capture += d
                b.sendall(d)
        except OSError:
            pass
        finally:
            for s in (a, b):
                try: s.close()
                except OSError: pass

def lisible(octets, n=700):
    return "".join(chr(c) if 32 <= c < 127 or c in (10, 13) else "·" for c in octets[:n])

def main():
    appli = SP.Appli(pin="000000")
    appli.demarrer("Démonstration espion")
    app = SP.creer_app(appli)
    http_srv = make_server("127.0.0.1", 0, app, threaded=True)
    https_srv = make_server("127.0.0.1", 0, app, threaded=True, ssl_context=SP.contexte_tls())
    for s in (http_srv, https_srv):
        threading.Thread(target=s.serve_forever, daemon=True).start()
    espion_http, espion_https = Espion(http_srv.server_port), Espion(https_srv.server_port)
    donnees = {"nom": "Sara Alami", "cne": "K123456", "code": appli.code_courant()[0]}
    corps = json.dumps(donnees)

    print("=" * 72 + "\n  CAS 1 : HTTP (sans TLS)\n" + "=" * 72)
    h = http.client.HTTPConnection("127.0.0.1", espion_http.port)
    h.request("POST", "/api/presence", corps, {"Content-Type": "application/json"}); h.getresponse().read(); h.close()
    time.sleep(0.3)
    print("Ce que l'espion voit passer :\n")
    print(lisible(espion_http.capture))
    http_lisible = b"Sara Alami" in espion_http.capture and donnees["code"].encode() in espion_http.capture

    # un deuxième étudiant pour HTTPS
    donnees2 = {"nom": "Omar Idrissi", "cne": "K654321", "code": appli.code_courant()[0]}
    print("\n" + "=" * 72 + "\n  CAS 2 : HTTPS (TLS 1.3)\n" + "=" * 72)
    ctx = ssl.create_default_context(cafile="certificat.pem"); ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    h = http.client.HTTPSConnection("localhost", espion_https.port, context=ctx)
    h.connect(); version = h.sock.version()
    h.request("POST", "/api/presence", json.dumps(donnees2), {"Content-Type": "application/json"}); rep = h.getresponse().read(); h.close()
    time.sleep(0.3)
    print(f"Connexion négociée : {version}")
    print("Ce que l'espion voit passer :\n")
    print(lisible(espion_https.capture, 500))
    https_lisible = b"Omar Idrissi" in espion_https.capture or donnees2["code"].encode() in espion_https.capture
    print("\n" + "=" * 72 + "\n  RÉSULTAT\n" + "=" * 72)
    print(f"HTTP  : l'espion lit le nom ET le code ? {'OUI  ← dangereux' if http_lisible else 'non'}")
    print(f"HTTPS : l'espion lit le nom ou le code ? {'OUI' if https_lisible else 'NON  ← protégé par TLS'}")
    print("Réponse du serveur à l'étudiant en HTTPS :", rep.decode().strip())
    for s in (http_srv, https_srv): s.shutdown()
    return http_lisible, https_lisible

if __name__ == "__main__":
    main()
