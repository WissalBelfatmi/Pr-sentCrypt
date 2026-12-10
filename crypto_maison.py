# ======================================================================
#  CRYPTO MAISON : AES-128/192/256, CBC, RSA-OAEP et AES-CMAC écrits à la main
#   - clé tapée au clavier OU générée aléatoirement
#   - chiffrement / déchiffrement de textes et de fichiers (image, vidéo...)
#   - affichage des rounds (tableaux) pour un bloc de 16 octets
#   - RSA écrit à la main (Miller-Rabin, Euclide étendu, OAEP) : protège la clé AES
#  Mode CBC + padding PKCS#7 (fichier autonome, rien à installer)
# ======================================================================
import os, time, base64, hashlib

# ----------------------------------------------------------------------
# 1. S-box, S-box inverse et tables de multiplication dans GF(2^8)
# ----------------------------------------------------------------------
SBOX = [
    [0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76],
    [0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0],
    [0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15],
    [0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75],
    [0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84],
    [0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf],
    [0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8],
    [0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2],
    [0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73],
    [0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb],
    [0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79],
    [0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08],
    [0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a],
    [0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e],
    [0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf],
    [0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16],
]
INV_SBOX = [[0] * 16 for _ in range(16)]
for _x in range(16):
    for _y in range(16):
        _v = SBOX[_x][_y]
        INV_SBOX[_v >> 4][_v & 0x0f] = (_x << 4) | _y

RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]

def xtime(b):                          # multiplication par 2 dans GF(2^8)
    b <<= 1
    return (b ^ 0x11b) if b & 0x100 else b

def gmul(b, n):                        # multiplication par n dans GF(2^8)
    r = 0
    while n:
        if n & 1:
            r ^= b
        b = xtime(b)
        n >>= 1
    return r

# Tables précalculées (accélèrent MixColumns, sans changer le résultat)
MUL = {n: [gmul(x, n) for x in range(256)] for n in (2, 3, 9, 11, 13, 14)}

MIX     = [[2, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]]
INV_MIX = [[14, 11, 13, 9], [9, 14, 11, 13], [13, 9, 14, 11], [11, 13, 9, 14]]

# ----------------------------------------------------------------------
# 2. Les 4 opérations AES et leurs inverses
# ----------------------------------------------------------------------
def add_round_key(s, k):
    return [[s[r][c] ^ k[r][c] for c in range(4)] for r in range(4)]

def sub_bytes(s):
    return [[SBOX[b >> 4][b & 0x0f] for b in row] for row in s]

def inv_sub_bytes(s):
    return [[INV_SBOX[b >> 4][b & 0x0f] for b in row] for row in s]

def shift_rows(s):
    return [row[r:] + row[:r] for r, row in enumerate(s)]

def inv_shift_rows(s):
    return [row[-r:] + row[:-r] if r else row[:] for r, row in enumerate(s)]

def _mix(s, matrix):
    res = [[0] * 4 for _ in range(4)]
    for c in range(4):
        col = [s[i][c] for i in range(4)]
        for r in range(4):
            v = 0
            for i in range(4):
                n = matrix[r][i]
                v ^= col[i] if n == 1 else MUL[n][col[i]]
            res[r][c] = v
    return res

def mix_columns(s):     return _mix(s, MIX)
def inv_mix_columns(s): return _mix(s, INV_MIX)

# ----------------------------------------------------------------------
# 3. Étape 1 : génération de la clé / Étape 2 : Key Expansion
# ----------------------------------------------------------------------
def generate_key(bits=128):
    return os.urandom(bits // 8)       # 16, 24 ou 32 octets aléatoires

def key_expansion(key):
    """clé de 16, 24 ou 32 octets -> (Nr + 1) clés de round (tableaux 4x4)"""
    nk = len(key) // 4                 # 4 mots (128 bits), 6 (192 bits) ou 8 (256 bits)
    nr = nk + 6                        # 10, 12 ou 14 rounds
    w = [list(key[4*i:4*i+4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        temp = w[i-1][:]
        if i % nk == 0:
            temp = temp[1:] + temp[:1]                          # RotWord
            temp = [SBOX[b >> 4][b & 0x0f] for b in temp]       # SubWord
            temp[0] ^= RCON[i // nk - 1]                        # Rcon
        elif nk > 6 and i % nk == 4:                            # seulement AES-256
            temp = [SBOX[b >> 4][b & 0x0f] for b in temp]
        w.append([w[i-nk][j] ^ temp[j] for j in range(4)])
    return [[[w[4*n + c][r] for c in range(4)] for r in range(4)] for n in range(nr + 1)]

# ----------------------------------------------------------------------
# 4. Étapes 3 et 4 : chiffrement / déchiffrement d'un bloc de 16 octets
# ----------------------------------------------------------------------
def bytes_to_state(b):
    return [[b[r + 4*c] for c in range(4)] for r in range(4)]

def state_to_bytes(s):
    return bytes(s[r][c] for c in range(4) for r in range(4))

def encrypt_block(block, rk):
    nr = len(rk) - 1                   # 10, 12 ou 14 rounds
    s = add_round_key(bytes_to_state(block), rk[0])
    for rnd in range(1, nr + 1):
        s = shift_rows(sub_bytes(s))
        if rnd < nr:                   # pas de MixColumns au dernier round
            s = mix_columns(s)
        s = add_round_key(s, rk[rnd])
    return state_to_bytes(s)

def decrypt_block(block, rk):
    nr = len(rk) - 1
    s = add_round_key(bytes_to_state(block), rk[nr])
    s = inv_sub_bytes(inv_shift_rows(s))
    for rnd in range(nr - 1, 0, -1):
        s = add_round_key(s, rk[rnd])
        s = inv_mix_columns(s)
        s = inv_sub_bytes(inv_shift_rows(s))
    return state_to_bytes(add_round_key(s, rk[0]))

# ----------------------------------------------------------------------
# 5. Étape 5 : padding PKCS#7 + mode CBC (messages de taille quelconque)
# ----------------------------------------------------------------------
def pad(data):
    n = 16 - len(data) % 16
    return data + bytes([n]) * n

def unpad(data):
    n = data[-1]
    if not 1 <= n <= 16 or data[-n:] != bytes([n]) * n:
        raise ValueError("Padding invalide : mauvaise clé ou données corrompues")
    return data[:-n]

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def encrypt_cbc_lent(data, key, iv=None):
    rk = key_expansion(key)
    iv = iv or os.urandom(16)                      # IV aléatoire
    data, prev, out = pad(data), iv, []
    for i in range(0, len(data), 16):
        prev = encrypt_block(xor(data[i:i+16], prev), rk)
        out.append(prev)
    return iv + b"".join(out)                      # IV placé devant

def decrypt_cbc_lent(blob, key):
    rk = key_expansion(key)
    iv, data = blob[:16], blob[16:]
    prev, out = iv, []
    for i in range(0, len(data), 16):
        block = data[i:i+16]
        out.append(xor(decrypt_block(block, rk), prev))
        prev = block
    return unpad(b"".join(out))

# Textes et fichiers
def encrypt_text(text, key):
    return base64.b64encode(encrypt_cbc(text.encode("utf-8"), key)).decode()

def decrypt_text(token, key):
    return decrypt_cbc(base64.b64decode(token), key).decode("utf-8")

def encrypt_file(src, dst, key):
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(encrypt_cbc(data, key))

def decrypt_file(src, dst, key):
    with open(src, "rb") as f:
        blob = f.read()
    with open(dst, "wb") as f:
        f.write(decrypt_cbc(blob, key))

def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

# ----------------------------------------------------------------------
# 6. Affichage
# ----------------------------------------------------------------------
def titre(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)

def show_state(b, nom):
    s = bytes_to_state(b)
    print(nom)
    for row in s:
        print("   " + " ".join(f"{x:02x}" for x in row))

resultats = []
def check(nom, ok):
    resultats.append((nom, ok))
    print(("  [OK]   " if ok else "  [ECHEC] ") + nom)

# ======================================================================
#  VERSION RAPIDE : SubBytes + MixColumns fusionnés dans des tables
#  (même algorithme, même résultat, environ 6 fois plus rapide)
# ======================================================================
S  = [SBOX[x >> 4][x & 0x0f] for x in range(256)]
Si = [INV_SBOX[x >> 4][x & 0x0f] for x in range(256)]
M  = MUL

def _w(a, b, c, d):
    return (a << 24) | (b << 16) | (c << 8) | d

T0 = [_w(M[2][S[x]], S[x], S[x], M[3][S[x]]) for x in range(256)]
T1 = [_w(M[3][S[x]], M[2][S[x]], S[x], S[x]) for x in range(256)]
T2 = [_w(S[x], M[3][S[x]], M[2][S[x]], S[x]) for x in range(256)]
T3 = [_w(S[x], S[x], M[3][S[x]], M[2][S[x]]) for x in range(256)]

D0 = [_w(M[14][Si[x]], M[9][Si[x]],  M[13][Si[x]], M[11][Si[x]]) for x in range(256)]
D1 = [_w(M[11][Si[x]], M[14][Si[x]], M[9][Si[x]],  M[13][Si[x]]) for x in range(256)]
D2 = [_w(M[13][Si[x]], M[11][Si[x]], M[14][Si[x]], M[9][Si[x]])  for x in range(256)]
D3 = [_w(M[9][Si[x]],  M[13][Si[x]], M[11][Si[x]], M[14][Si[x]]) for x in range(256)]

def round_key_words(key):
    rk = key_expansion(key)                                   # même Key Expansion
    return [[_w(k[0][c], k[1][c], k[2][c], k[3][c]) for c in range(4)] for k in rk]

def inv_mix_word(w):
    a = [(w >> 24) & 255, (w >> 16) & 255, (w >> 8) & 255, w & 255]
    return _w(*[M[14][a[0]] ^ M[11][a[1]] ^ M[13][a[2]] ^ M[9][a[3]],
                M[9][a[0]]  ^ M[14][a[1]] ^ M[11][a[2]] ^ M[13][a[3]],
                M[13][a[0]] ^ M[9][a[1]]  ^ M[14][a[2]] ^ M[11][a[3]],
                M[11][a[0]] ^ M[13][a[1]] ^ M[9][a[2]]  ^ M[14][a[3]]])

def prepare(key):
    rk = round_key_words(key)
    nr = len(rk) - 1
    dk = [rk[0]] + [[inv_mix_word(w) for w in rk[i]] for i in range(1, nr)] + [rk[nr]]
    return rk, dk, nr

def enc_words(s0, s1, s2, s3, rk, nr):
    s0 ^= rk[0][0]; s1 ^= rk[0][1]; s2 ^= rk[0][2]; s3 ^= rk[0][3]
    for r in range(1, nr):
        k = rk[r]
        t0 = T0[s0 >> 24] ^ T1[(s1 >> 16) & 255] ^ T2[(s2 >> 8) & 255] ^ T3[s3 & 255] ^ k[0]
        t1 = T0[s1 >> 24] ^ T1[(s2 >> 16) & 255] ^ T2[(s3 >> 8) & 255] ^ T3[s0 & 255] ^ k[1]
        t2 = T0[s2 >> 24] ^ T1[(s3 >> 16) & 255] ^ T2[(s0 >> 8) & 255] ^ T3[s1 & 255] ^ k[2]
        t3 = T0[s3 >> 24] ^ T1[(s0 >> 16) & 255] ^ T2[(s1 >> 8) & 255] ^ T3[s2 & 255] ^ k[3]
        s0, s1, s2, s3 = t0, t1, t2, t3
    k = rk[nr]                                   # dernier round : pas de MixColumns
    return (_w(S[s0 >> 24], S[(s1 >> 16) & 255], S[(s2 >> 8) & 255], S[s3 & 255]) ^ k[0],
            _w(S[s1 >> 24], S[(s2 >> 16) & 255], S[(s3 >> 8) & 255], S[s0 & 255]) ^ k[1],
            _w(S[s2 >> 24], S[(s3 >> 16) & 255], S[(s0 >> 8) & 255], S[s1 & 255]) ^ k[2],
            _w(S[s3 >> 24], S[(s0 >> 16) & 255], S[(s1 >> 8) & 255], S[s2 & 255]) ^ k[3])

def dec_words(s0, s1, s2, s3, dk, nr):
    s0 ^= dk[nr][0]; s1 ^= dk[nr][1]; s2 ^= dk[nr][2]; s3 ^= dk[nr][3]
    for r in range(nr - 1, 0, -1):
        k = dk[r]
        t0 = D0[s0 >> 24] ^ D1[(s3 >> 16) & 255] ^ D2[(s2 >> 8) & 255] ^ D3[s1 & 255] ^ k[0]
        t1 = D0[s1 >> 24] ^ D1[(s0 >> 16) & 255] ^ D2[(s3 >> 8) & 255] ^ D3[s2 & 255] ^ k[1]
        t2 = D0[s2 >> 24] ^ D1[(s1 >> 16) & 255] ^ D2[(s0 >> 8) & 255] ^ D3[s3 & 255] ^ k[2]
        t3 = D0[s3 >> 24] ^ D1[(s2 >> 16) & 255] ^ D2[(s1 >> 8) & 255] ^ D3[s0 & 255] ^ k[3]
        s0, s1, s2, s3 = t0, t1, t2, t3
    k = dk[0]
    return (_w(Si[s0 >> 24], Si[(s3 >> 16) & 255], Si[(s2 >> 8) & 255], Si[s1 & 255]) ^ k[0],
            _w(Si[s1 >> 24], Si[(s0 >> 16) & 255], Si[(s3 >> 8) & 255], Si[s2 & 255]) ^ k[1],
            _w(Si[s2 >> 24], Si[(s1 >> 16) & 255], Si[(s0 >> 8) & 255], Si[s3 & 255]) ^ k[2],
            _w(Si[s3 >> 24], Si[(s2 >> 16) & 255], Si[(s1 >> 8) & 255], Si[s0 & 255]) ^ k[3])

def _split(b):
    return (int.from_bytes(b[0:4], "big"), int.from_bytes(b[4:8], "big"),
            int.from_bytes(b[8:12], "big"), int.from_bytes(b[12:16], "big"))

def _join(w):
    return b"".join(x.to_bytes(4, "big") for x in w)

def encrypt_cbc(data, key, iv=None):
    rk, dk, nr = prepare(key)
    iv = iv or os.urandom(16)
    data = pad(data)
    p0, p1, p2, p3 = _split(iv)
    out = []
    for i in range(0, len(data), 16):
        a, b, c, d = _split(data[i:i+16])
        p0, p1, p2, p3 = enc_words(a ^ p0, b ^ p1, c ^ p2, d ^ p3, rk, nr)
        out.append(_join((p0, p1, p2, p3)))
    return iv + b"".join(out)

def decrypt_cbc(blob, key):
    rk, dk, nr = prepare(key)
    iv, data = blob[:16], blob[16:]
    p0, p1, p2, p3 = _split(iv)
    out = []
    for i in range(0, len(data), 16):
        a, b, c, d = _split(data[i:i+16])
        x0, x1, x2, x3 = dec_words(a, b, c, d, dk, nr)
        out.append(_join((x0 ^ p0, x1 ^ p1, x2 ^ p2, x3 ^ p3)))
        p0, p1, p2, p3 = a, b, c, d
    return unpad(b"".join(out))


# ======================================================================
#  PROGRAMME INTERACTIF
# ======================================================================
def saisir_cle(bits=128):
    n = bits // 8
    while True:
        saisie = input(f"Tape ta clé AES-{bits} ({n} caractères, ou {2*n} caractères hexadécimaux) : ").strip()
        if len(saisie.encode("utf-8")) == n:
            return saisie.encode("utf-8")
        if len(saisie) == 2 * n:
            try:
                return bytes.fromhex(saisie)
            except ValueError:
                pass
        print(f"Clé invalide : il faut exactement {n} caractères ou {2*n} chiffres hexadécimaux. Recommence.")

def afficher_cle(cle):
    print(f"\nClé utilisée (AES-{len(cle) * 8}, {len(cle) // 4 + 6} rounds) :")
    print("  en hexadécimal :", cle.hex())
    print("  taille         :", len(cle), "octets =", len(cle) * 8, "bits")

def nom_dechiffre(chemin):
    if chemin.endswith(".enc"):
        chemin = chemin[:-4]
    base, ext = os.path.splitext(chemin)
    return base + "_dechiffre" + ext

# ---------- Affichage des tableaux 4x4 (deux par ligne) ----------
def montrer(tableaux):
    """tableaux : liste de (titre, tableau 4x4) affichés deux par ligne"""
    for i in range(0, len(tableaux), 2):
        groupe = tableaux[i:i+2]
        print("".join(titre.ljust(20) for titre, _ in groupe))
        for r in range(4):
            print("".join((" ".join(f"{b:02x}" for b in tab[r])).ljust(20) for _, tab in groupe))
        print()

def trace_rounds(bloc, cle):
    """Affiche, round par round, les mêmes tableaux que dans l'image du cours."""
    rk = key_expansion(cle)
    nr = len(rk) - 1
    s = bytes_to_state(bloc)
    print(f"\n########## AES-{len(cle) * 8} : {nr} rounds ##########\n")
    montrer([("Input", s), ("Round Key 0", rk[0])])
    s = add_round_key(s, rk[0])
    for rnd in range(1, nr + 1):
        print(f"=============== ROUND {rnd} ===============")
        sb = sub_bytes(s)
        sr = shift_rows(sb)
        tableaux = [("Start of Round", s), ("After SubBytes", sb), ("After ShiftRows", sr)]
        if rnd < nr:
            mc = mix_columns(sr)
            tableaux.append(("After MixColumns", mc))
        else:
            mc = sr
            tableaux.append(("(pas de MixColumns)", [[0] * 4 for _ in range(4)]))
            tableaux.pop()
        tableaux.append((f"Round Key {rnd}", rk[rnd]))
        montrer(tableaux)
        s = add_round_key(mc, rk[rnd])
    montrer([("OUTPUT", s)])
    return state_to_bytes(s)

# ======================================================================
# RSA écrit à la main (aucune bibliothèque) : il protège la clé AES
#   Principe : AES chiffre le fichier (rapide), RSA chiffre seulement la clé AES.
#   - clé PUBLIQUE (n, e) : sert à chiffrer la clé AES
#   - clé PRIVÉE  (n, d) : sert à la retrouver
# ======================================================================
import secrets

PETITS_PREMIERS = [p for p in range(3, 2000) if all(p % q for q in range(2, int(p ** 0.5) + 1))]

def est_premier(n, tours=40):
    """Test de Miller-Rabin : dit si n est premier (probabilité d'erreur négligeable)."""
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    for p in PETITS_PREMIERS:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, r = n - 1, 0
    while d % 2 == 0:                    # n - 1 = 2^r * d
        d //= 2
        r += 1
    for _ in range(tours):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def generer_premier(bits):
    """Tire des nombres au hasard jusqu'à en trouver un premier de 'bits' bits."""
    while True:
        n = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if est_premier(n):
            return n

def pgcd(a, b):
    while b:
        a, b = b, a % b
    return a

def inverse_modulaire(e, m):
    """Algorithme d'Euclide étendu : trouve d tel que e*d = 1 (mod m)."""
    r0, r1, u0, u1 = m, e, 0, 1
    while r1:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        u0, u1 = u1, u0 - q * u1
    if r0 != 1:
        raise ValueError("pas d'inverse")
    return u0 % m

def generer_cles_rsa(bits=2048, e=65537):
    """1) deux grands premiers p et q  2) n = p*q  3) phi = (p-1)(q-1)  4) d = e^-1 mod phi."""
    while True:
        p = generer_premier(bits // 2)
        q = generer_premier(bits // 2)
        if p == q:
            continue
        phi = (p - 1) * (q - 1)
        if pgcd(e, phi) == 1:
            break
    n = p * q
    d = inverse_modulaire(e, phi)
    return {"n": n, "e": e}, {"n": n, "d": d, "p": p, "q": q}

# --- Remplissage OAEP (SHA-256) : rend RSA sûr, à la main avec hashlib ---
def mgf1(graine, longueur):
    sortie = b""
    i = 0
    while len(sortie) < longueur:
        sortie += hashlib.sha256(graine + i.to_bytes(4, "big")).digest()
        i += 1
    return sortie[:longueur]

def xor_octets(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def oaep_encoder(message, k):
    h = hashlib.sha256(b"").digest()
    if len(message) > k - 2 * len(h) - 2:
        raise ValueError("message trop long pour cette clé RSA")
    bloc = h + b"\x00" * (k - len(message) - 2 * len(h) - 2) + b"\x01" + message
    graine = os.urandom(len(h))
    bloc_masque = xor_octets(bloc, mgf1(graine, k - len(h) - 1))
    graine_masquee = xor_octets(graine, mgf1(bloc_masque, len(h)))
    return b"\x00" + graine_masquee + bloc_masque

def oaep_decoder(em, k):
    h = hashlib.sha256(b"").digest()
    graine_masquee, bloc_masque = em[1:1 + len(h)], em[1 + len(h):]
    graine = xor_octets(graine_masquee, mgf1(bloc_masque, len(h)))
    bloc = xor_octets(bloc_masque, mgf1(graine, k - len(h) - 1))
    if em[0] != 0 or bloc[:len(h)] != h:
        raise ValueError("déchiffrement RSA impossible (mauvaise clé privée)")
    reste = bloc[len(h):].lstrip(b"\x00")
    if not reste or reste[0] != 1:
        raise ValueError("déchiffrement RSA impossible (mauvaise clé privée)")
    return reste[1:]

def rsa_chiffrer(message, publique):
    """c = m^e mod n   (avec la clé publique)"""
    k = (publique["n"].bit_length() + 7) // 8
    m = int.from_bytes(oaep_encoder(message, k), "big")
    return pow(m, publique["e"], publique["n"]).to_bytes(k, "big")

def rsa_dechiffrer(chiffre, privee):
    """m = c^d mod n   (avec la clé privée)"""
    k = (privee["n"].bit_length() + 7) // 8
    c = int.from_bytes(chiffre, "big")
    m = pow(c, privee["d"], privee["n"]).to_bytes(k, "big")
    return oaep_decoder(m, k)

# --- Sauvegarde / chargement des clés RSA (fichiers texte lisibles) ---
FICHIER_PUB, FICHIER_PRIV = "rsa_publique.txt", "rsa_privee.txt"
_cles_rsa = {}

def charger_ou_creer_cles_rsa():
    if _cles_rsa:
        return _cles_rsa["pub"], _cles_rsa["priv"]
    if os.path.exists(FICHIER_PUB) and os.path.exists(FICHIER_PRIV):
        pub = dict(l.split("=") for l in open(FICHIER_PUB).read().split())
        priv = dict(l.split("=") for l in open(FICHIER_PRIV).read().split())
        pub = {"n": int(pub["n"], 16), "e": int(pub["e"], 16)}
        priv = {"n": int(priv["n"], 16), "d": int(priv["d"], 16)}
        print("Clés RSA existantes chargées (%s, %s)." % (FICHIER_PUB, FICHIER_PRIV))
    else:
        print("Génération des clés RSA 2048 bits, écrite à la main (quelques secondes)...")
        t0 = time.time()
        pub, priv = generer_cles_rsa(2048)
        open(FICHIER_PUB, "w").write("n=%x\ne=%x\n" % (pub["n"], pub["e"]))
        open(FICHIER_PRIV, "w").write("n=%x\nd=%x\n" % (priv["n"], priv["d"]))
        print("Clés créées en %.1f s : %s (publique) et %s (SECRÈTE)." % (time.time() - t0, FICHIER_PUB, FICHIER_PRIV))
    _cles_rsa["pub"], _cles_rsa["priv"] = pub, priv
    return pub, priv

def rsa_etape(cle):
    """Étape automatique : la clé AES est chiffrée avec RSA puis retrouvée avec la clé privée."""
    pub, priv = charger_ou_creer_cles_rsa()
    chiffree = rsa_chiffrer(cle, pub)
    retrouvee = rsa_dechiffrer(chiffree, priv)
    print("\n--- RSA : protection de la clé AES ---")
    print("n (module, 2048 bits) :", hex(pub["n"])[:40] + "...")
    print("e (exposant public)   :", pub["e"])
    print("Clé AES en clair      :", cle.hex())
    print("Clé AES chiffrée RSA  :", chiffree.hex()[:48] + "...", "(%d octets)" % len(chiffree))
    print("Clé AES retrouvée     :", retrouvee.hex())
    print("Identique ?           :", retrouvee == cle)
    return retrouvee


# ======================================================================
# AES-CMAC écrit à la main (RFC 4493) + commandes protégées
# ======================================================================
import json

def doubler(b):
    n = (int.from_bytes(b, "big") << 1) & ((1 << 128) - 1)
    if b[0] & 0x80:
        n ^= 0x87
    return n.to_bytes(16, "big")

def sous_cles_cmac(cle):
    rk = key_expansion(cle)
    L = encrypt_block(bytes(16), rk)
    K1 = doubler(L)
    K2 = doubler(K1)
    return L, K1, K2

def aes_cmac(cle, message):
    rk = key_expansion(cle)
    _, K1, K2 = sous_cles_cmac(cle)
    n = max(1, (len(message) + 15) // 16)
    dernier_complet = len(message) > 0 and len(message) % 16 == 0
    debut = (n - 1) * 16
    if dernier_complet:
        dernier = xor(message[debut:], K1)
    else:
        reste = message[debut:]
        dernier = xor(reste + b"\x80" + bytes(15 - len(reste)), K2)
    x = bytes(16)
    for i in range(n - 1):
        x = encrypt_block(xor(x, message[16 * i:16 * i + 16]), rk)
    return encrypt_block(xor(x, dernier), rk)

def verifier_cmac(cle, message, tag):
    return secrets.compare_digest(aes_cmac(cle, message), tag)

def cle_mac_depuis(cle_aes):
    """Clé séparée pour le tag : AES-CMAC(cle_aes, étiquette)."""
    return aes_cmac(cle_aes, b"cle-pour-le-tag-cmac")

# --- clés RSA : sérialisation texte pour les échanger ---
def pub_vers_json(pub):
    return {"n": hex(pub["n"]), "e": pub["e"]}

def pub_depuis_json(d):
    return {"n": int(d["n"], 16), "e": int(d["e"])}


# ======================================================================
# CODE TEMPORAIRE (CMAC-OTP) : le coeur du projet "présence"
# ======================================================================
import time

PAS = 30          # un nouveau code toutes les 30 secondes

def cle_de_seance(cle_maitre, id_seance):
    """Chaque séance a sa propre clé : AES-CMAC(clé maître, "SEANCE" + id). Un code d'une séance ne marche pas dans une autre."""
    return aes_cmac(cle_maitre, b"SEANCE" + id_seance.encode())

def code_temporaire(cle_seance, tranche, chiffres=6):
    """Code à 6 chiffres = AES-CMAC(clé de séance, numéro de la tranche de 30 s), puis troncature (comme les codes de banque)."""
    mac = aes_cmac(cle_seance, b"CODE" + tranche.to_bytes(8, "big"))
    decalage = mac[-1] % 13                                   # position (0..12) pour prendre 4 octets dans les 16
    valeur = int.from_bytes(mac[decalage:decalage + 4], "big") & 0x7FFFFFFF
    return str(valeur % 10 ** chiffres).zfill(chiffres)

def tranche_actuelle(maintenant=None):
    return int((time.time() if maintenant is None else maintenant) // PAS)

def verifier_code(cle_seance, code, maintenant=None, tolerance=1):
    """Accepte le code de la tranche actuelle et des `tolerance` tranches précédentes (petit retard de saisie)."""
    t = tranche_actuelle(maintenant)
    ok = False
    for k in range(tolerance + 1):
        ok |= secrets.compare_digest(code_temporaire(cle_seance, t - k), code)   # pas de court-circuit : temps constant
    return ok

# ======================================================================
# JOURNAL SCELLÉ : chaque ligne est liée à la précédente par un tag AES-CMAC (chaîne)
# Si quelqu'un modifie, supprime ou réordonne une ligne, la vérification échoue.
# ======================================================================
def cle_journal(cle_maitre):
    return aes_cmac(cle_maitre, b"JOURNAL")

class JournalScelle:
    def __init__(self, cle_maitre):
        self.cle = cle_journal(cle_maitre)
        self.lignes = []                                      # liste de (texte, tag_hex)

    def ajouter(self, texte):
        precedent = bytes.fromhex(self.lignes[-1][1]) if self.lignes else bytes(16)
        tag = aes_cmac(self.cle, precedent + texte.encode("utf-8"))
        self.lignes.append((texte, tag.hex()))

    def verifier(self, lignes=None):
        """Retourne (True, None) si la chaîne est intacte, sinon (False, numéro de la première ligne fausse)."""
        precedent = bytes(16)
        for i, (texte, tag_hex) in enumerate(self.lignes if lignes is None else lignes):
            attendu = aes_cmac(self.cle, precedent + texte.encode("utf-8"))
            if not secrets.compare_digest(attendu, bytes.fromhex(tag_hex)):
                return False, i + 1
            precedent = attendu
        return True, None

# ======================================================================
# EXPORT SCELLÉ : AES-CBC + tag AES-CMAC, clé AES protégée par RSA (clé publique de l'administration)
# ======================================================================
def emballer_octets(donnees, pub, cle_aes=None):
    cle_aes = cle_aes or generate_key(256)
    corps = rsa_chiffrer(cle_aes, pub) + encrypt_cbc(donnees, cle_aes)
    return corps + aes_cmac(cle_mac_depuis(cle_aes), corps)

def ouvrir_octets(blob, priv):
    corps, tag = blob[:-16], blob[-16:]
    k = (priv["n"].bit_length() + 7) // 8
    cle_aes = rsa_dechiffrer(corps[:k], priv)
    if not verifier_cmac(cle_mac_depuis(cle_aes), corps, tag):
        raise ValueError("fichier modifié : le tag AES-CMAC ne correspond pas")
    return decrypt_cbc(corps[k:], cle_aes)

# --- sauvegarde des clés RSA de l'administration (fichiers texte) ---
def sauver_cles_rsa(pub, priv, fichier_pub="admin_publique.txt", fichier_priv="admin_privee.txt"):
    with open(fichier_pub, "w") as f:
        f.write(f"{pub['n']:x}:{pub['e']:x}")
    with open(fichier_priv, "w") as f:
        f.write(f"{priv['n']:x}:{priv['d']:x}")

def charger_pub(fichier="admin_publique.txt"):
    with open(fichier) as f:
        n, e = f.read().strip().split(":")
    return {"n": int(n, 16), "e": int(e, 16)}

def charger_priv(fichier="admin_privee.txt"):
    with open(fichier) as f:
        n, d = f.read().strip().split(":")
    return {"n": int(n, 16), "d": int(d, 16)}

