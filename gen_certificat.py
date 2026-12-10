"""Crée un certificat TLS auto-signé pour le serveur de présence (certificat.pem + cle_serveur.pem).

Usage :  python gen_certificat.py                -> valable pour localhost et 127.0.0.1
         python gen_certificat.py 192.168.1.20   -> ajoute l'adresse IP (ou le nom) du PC qui héberge le serveur

Le certificat prouve l'identité du serveur. Le client le garde comme "certificat de confiance".
(La génération du certificat utilise la bibliothèque 'cryptography' ou l'outil 'openssl' ;
 ce n'est pas du code à écrire à la main : seul le contenu des messages l'est.)
"""
import sys, ipaddress, datetime, subprocess

def noms_demandes():
    noms = ["localhost", "127.0.0.1"] + sys.argv[1:]
    return list(dict.fromkeys(noms))

def est_ip(x):
    try:
        ipaddress.ip_address(x); return True
    except ValueError:
        return False

def avec_cryptography(noms):
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    cle = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nom = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "serveur-presence")])
    san = [x509.IPAddress(ipaddress.ip_address(n)) if est_ip(n) else x509.DNSName(n) for n in noms]
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nom).issuer_name(nom).public_key(cle.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(maintenant - datetime.timedelta(minutes=1))
            .not_valid_after(maintenant + datetime.timedelta(days=365))
            .add_extension(x509.SubjectAlternativeName(san), critical=False)
            .sign(cle, hashes.SHA256()))
    open("certificat.pem", "wb").write(cert.public_bytes(serialization.Encoding.PEM))
    open("cle_serveur.pem", "wb").write(cle.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))

def avec_openssl(noms):
    san = ",".join(("IP:" if est_ip(n) else "DNS:") + n for n in noms)
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "cle_serveur.pem",
                    "-out", "certificat.pem", "-days", "365", "-subj", "/CN=serveur-presence",
                    "-addext", "subjectAltName=" + san], check=True, capture_output=True)

def generer(noms=None):
    noms = noms or noms_demandes()
    try:
        avec_cryptography(noms); outil = "cryptography"
    except ImportError:
        avec_openssl(noms); outil = "openssl"
    print(f"Certificat créé avec {outil} pour : {', '.join(noms)}")
    print("Fichiers : certificat.pem (public) et cle_serveur.pem (SECRET, reste sur le serveur)")

if __name__ == "__main__":
    generer()
