"""Ouvre l'export scellé (presence.sceau) avec la clé PRIVÉE RSA de l'administration.
Usage :  python ouvrir_export.py [presence.sceau] [admin_privee.txt]
Le fichier est refusé s'il a été modifié (tag AES-CMAC)."""
import sys
from crypto_maison import ouvrir_octets, charger_priv

fichier = sys.argv[1] if len(sys.argv) > 1 else "presence.sceau"
cle = sys.argv[2] if len(sys.argv) > 2 else "admin_privee.txt"
try:
    contenu = ouvrir_octets(open(fichier, "rb").read(), charger_priv(cle))
    print(contenu.decode("utf-8"))
except ValueError as e:
    print("Impossible d'ouvrir le fichier :", e)
except FileNotFoundError as e:
    print("Fichier introuvable :", e.filename)
