"""MINI-TLS MAISON (pédagogique) : le même principe que TLS, écrit avec NOTRE crypto (AES, CMAC, RSA).

Poignée de main (handshake)                      Ensuite : canal sécurisé (record layer)
  1. Client -> Serveur : ClientHello (nonce)       chaque message = [n° de séquence][AES-CBC][tag AES-CMAC]
  2. Serveur -> Client : ServerHello (nonce + clé publique RSA)
  3. Client -> Serveur : pré-secret chiffré avec RSA-OAEP
  4. Les deux calculent les mêmes clés (dérivation avec AES-CMAC)
  5. Finished : chacun prouve qu'il a les bonnes clés et a vu les mêmes messages

Ce que fait le vrai TLS 1.3 en plus : certificats signés par une autorité, échange de clés éphémère (ECDHE),
AES-GCM, protection de la poignée de main, reprise de session... C'est un outil pour COMPRENDRE, pas pour protéger de vraies données.
"""
import hashlib, json, os, secrets, socket, struct, threading
from crypto_maison import (aes_cmac, encrypt_cbc, decrypt_cbc, rsa_chiffrer, rsa_dechiffrer,
                           pub_vers_json, pub_depuis_json)

class ErreurTLS(Exception):
    pass

# ---------- messages encadrés : 4 octets de longueur + contenu ----------
def lire_exactement(sock, n):
    donnees = b""
    while len(donnees) < n:
        morceau = sock.recv(n - len(donnees))
        if not morceau:
            raise ErreurTLS("connexion fermée")
        donnees += morceau
    return donnees

def envoyer_brut(sock, octets):
    sock.sendall(struct.pack(">I", len(octets)) + octets)

def recevoir_brut(sock):
    n = struct.unpack(">I", lire_exactement(sock, 4))[0]
    if n > 2_000_000:
        raise ErreurTLS("message trop grand")
    return lire_exactement(sock, n)

def empreinte(pub):
    """Empreinte SHA-256 de la clé publique du serveur (joue le rôle du certificat dans cette démo)."""
    return hashlib.sha256(f"{pub['n']:x}:{pub['e']:x}".encode()).hexdigest()

# ---------- dérivation des clés avec AES-CMAC ----------
def deriver_cles(pre_secret, nonce_c, nonce_s):
    sel = hashlib.sha256(nonce_c + nonce_s).digest()[:16]
    prk = aes_cmac(sel, pre_secret)                                   # "extraction" (16 octets)
    def bloc(nom, i):
        return aes_cmac(prk, bytes([i]) + nom)                        # "expansion" : 16 octets par appel
    return {
        "enc_c2s": bloc(b"c2s-enc", 1) + bloc(b"c2s-enc", 2),         # AES-256 client -> serveur
        "enc_s2c": bloc(b"s2c-enc", 1) + bloc(b"s2c-enc", 2),         # AES-256 serveur -> client
        "mac_c2s": bloc(b"c2s-mac", 1),                               # clé du tag client -> serveur
        "mac_s2c": bloc(b"s2c-mac", 1),
    }

# ---------- canal sécurisé ----------
class Canal:
    def __init__(self, sock, enc_envoi, mac_envoi, enc_recu, mac_recu, sens_envoi):
        self.sock, self.enc_e, self.mac_e, self.enc_r, self.mac_r = sock, enc_envoi, mac_envoi, enc_recu, mac_recu
        self.seq_e = self.seq_r = 0
        self.sens_e, self.sens_r = sens_envoi, (b"S" if sens_envoi == b"C" else b"C")

    def fabriquer(self, donnees):
        """[n° de séquence 8 octets][texte chiffré AES-CBC][tag AES-CMAC]. Le tag couvre le sens, le n° et le chiffré."""
        seq = self.seq_e.to_bytes(8, "big")
        corps = encrypt_cbc(donnees, self.enc_e)
        tag = aes_cmac(self.mac_e, self.sens_e + seq + corps)
        self.seq_e += 1
        return seq + corps + tag

    def envoyer(self, donnees):
        trame = self.fabriquer(donnees)
        envoyer_brut(self.sock, trame)
        return trame

    def ouvrir(self, trame):
        if len(trame) < 8 + 32 + 16:
            raise ErreurTLS("trame trop courte")
        seq, corps, tag = trame[:8], trame[8:-16], trame[-16:]
        if not secrets.compare_digest(aes_cmac(self.mac_r, self.sens_r + seq + corps), tag):   # tag vérifié AVANT de déchiffrer
            raise ErreurTLS("tag AES-CMAC invalide : message modifié en route")
        if int.from_bytes(seq, "big") != self.seq_r:
            raise ErreurTLS("numéro de séquence incorrect : message rejoué ou perdu")
        self.seq_r += 1
        return decrypt_cbc(corps, self.enc_r)

    def recevoir(self):
        return self.ouvrir(recevoir_brut(self.sock))

# ---------- poignée de main ----------
def _transcription(m1, m2, m3):
    return hashlib.sha256(m1 + m2 + m3).digest()

def poignee_client(sock, empreinte_attendue=None, trace=lambda t: None):
    nonce_c = os.urandom(16)
    m1 = json.dumps({"type": "ClientHello", "version": "MiniTLS-1", "nonce": nonce_c.hex()}).encode()
    envoyer_brut(sock, m1)
    trace(f"[CLIENT ] 1. ClientHello envoyé (nonce aléatoire {nonce_c.hex()[:16]}…)")
    m2 = recevoir_brut(sock)
    d = json.loads(m2)
    nonce_s, pub = bytes.fromhex(d["nonce"]), pub_depuis_json(d["pub"])
    trace(f"[CLIENT ] 2. ServerHello reçu : nonce {nonce_s.hex()[:16]}…, clé publique RSA {pub['n'].bit_length()} bits, empreinte {empreinte(pub)[:16]}…")
    if empreinte_attendue and empreinte(pub) != empreinte_attendue:
        raise ErreurTLS("empreinte inconnue : ce n'est pas le bon serveur (attaque de l'homme du milieu ?)")
    if empreinte_attendue:
        trace("[CLIENT ]    empreinte vérifiée : c'est bien le serveur attendu")
    pre = os.urandom(32)
    m3 = rsa_chiffrer(pre, pub)
    envoyer_brut(sock, m3)
    trace(f"[CLIENT ] 3. Pré-secret de 32 octets chiffré avec la clé publique RSA ({len(m3)} octets envoyés)")
    k = deriver_cles(pre, nonce_c, nonce_s)
    trace("[CLIENT ] 4. Clés calculées avec AES-CMAC (2 clés AES-256 + 2 clés de tag)")
    t = _transcription(m1, m2, m3)
    envoyer_brut(sock, aes_cmac(k["mac_c2s"], b"client finished" + t))
    fin_s = recevoir_brut(sock)
    if not secrets.compare_digest(fin_s, aes_cmac(k["mac_s2c"], b"server finished" + t)):
        raise ErreurTLS("Finished du serveur incorrect")
    trace("[CLIENT ] 5. Finished du serveur vérifié : le canal est sécurisé ✔")
    return Canal(sock, k["enc_c2s"], k["mac_c2s"], k["enc_s2c"], k["mac_s2c"], b"C")

def poignee_serveur(sock, pub, priv, trace=lambda t: None):
    m1 = recevoir_brut(sock)
    nonce_c = bytes.fromhex(json.loads(m1)["nonce"])
    trace(f"[SERVEUR] 1. ClientHello reçu (nonce {nonce_c.hex()[:16]}…)")
    nonce_s = os.urandom(16)
    m2 = json.dumps({"type": "ServerHello", "nonce": nonce_s.hex(), "pub": pub_vers_json(pub)}).encode()
    envoyer_brut(sock, m2)
    trace(f"[SERVEUR] 2. ServerHello envoyé (nonce + clé publique RSA, empreinte {empreinte(pub)[:16]}…)")
    m3 = recevoir_brut(sock)
    try:
        pre = rsa_dechiffrer(m3, priv)
    except ValueError:
        raise ErreurTLS("pré-secret illisible")
    trace("[SERVEUR] 3. Pré-secret déchiffré avec la clé privée RSA")
    k = deriver_cles(pre, nonce_c, nonce_s)
    trace("[SERVEUR] 4. Mêmes clés calculées avec AES-CMAC")
    t = _transcription(m1, m2, m3)
    fin_c = recevoir_brut(sock)
    if not secrets.compare_digest(fin_c, aes_cmac(k["mac_c2s"], b"client finished" + t)):
        raise ErreurTLS("Finished du client incorrect")
    envoyer_brut(sock, aes_cmac(k["mac_s2c"], b"server finished" + t))
    trace("[SERVEUR] 5. Finished du client vérifié : le canal est sécurisé ✔")
    return Canal(sock, k["enc_s2c"], k["mac_s2c"], k["enc_c2s"], k["mac_c2s"], b"S")

# ---------- serveur : une connexion = une poignée de main puis des échanges ----------
class ServeurMiniTLS:
    def __init__(self, pub, priv, traitement, hote="127.0.0.1", port=0, trace=lambda t: None):
        self.pub, self.priv, self.traitement, self.trace = pub, priv, traitement, trace
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((hote, port))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self.actif = True

    def demarrer(self):
        threading.Thread(target=self._boucle, daemon=True).start()

    def arreter(self):
        self.actif = False
        try: self.sock.close()
        except OSError: pass

    def _boucle(self):
        while self.actif:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._client, args=(conn,), daemon=True).start()

    def _client(self, conn):
        conn.settimeout(10)
        try:
            canal = poignee_serveur(conn, self.pub, self.priv, self.trace)
            while True:
                requete = canal.recevoir()
                canal.envoyer(self.traitement(requete))
        except ErreurTLS as e:
            if str(e) == "connexion fermée":
                self.trace("[SERVEUR] le client a coupé la connexion (il n'a pas fait confiance au serveur)")
            else:
                self.trace(f"[SERVEUR] ✘ message refusé, connexion fermée : {e}")
        except (OSError, ValueError):
            pass
        finally:
            conn.close()

def connecter(hote, port, empreinte_attendue=None, trace=lambda t: None):
    s = socket.create_connection((hote, port), timeout=10)
    try:
        return poignee_client(s, empreinte_attendue, trace)
    except Exception:
        s.close()
        raise
