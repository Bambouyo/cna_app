"""
Couche authentification.

Gère le hachage et la vérification des mots de passe. Utilise bcrypt
lorsque le paquet est disponible dans l'environnement, et se replie sinon
sur hashlib.pbkdf2_hmac (SHA-256, 200 000 itérations) avec un sel
aléatoire propre à chaque utilisateur. Aucun mot de passe en clair n'est
jamais stocké en base.
"""
import hashlib
import secrets

try:
    import bcrypt
    BCRYPT_DISPONIBLE = True
except ImportError:
    BCRYPT_DISPONIBLE = False

ITERATIONS_PBKDF2 = 200_000


def _hash_pbkdf2(mot_de_passe: str, sel: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", mot_de_passe.encode("utf-8"), sel.encode("utf-8"), ITERATIONS_PBKDF2
    ).hex()


def hacher_mot_de_passe(mot_de_passe: str, sel: str | None = None) -> tuple[str, str]:
    """Retourne (hash, sel). Génère un nouveau sel si aucun n'est fourni."""
    if sel is None:
        sel = secrets.token_hex(16)
    if BCRYPT_DISPONIBLE:
        hash_bytes = bcrypt.hashpw((mot_de_passe + sel).encode("utf-8"), bcrypt.gensalt())
        return hash_bytes.decode("utf-8"), sel
    return _hash_pbkdf2(mot_de_passe, sel), sel


def verifier_mot_de_passe(mot_de_passe: str, hash_stocke: str, sel: str) -> bool:
    """Vérifie un mot de passe face au hash stocké, quel que soit l'algorithme
    utilisé au moment de la création du compte."""
    if hash_stocke.startswith(("$2a$", "$2b$", "$2y$")):
        if not BCRYPT_DISPONIBLE:
            return False
        try:
            return bcrypt.checkpw((mot_de_passe + sel).encode("utf-8"), hash_stocke.encode("utf-8"))
        except ValueError:
            return False
    return secrets.compare_digest(_hash_pbkdf2(mot_de_passe, sel), hash_stocke)


def mot_de_passe_valide(mot_de_passe: str) -> tuple[bool, str]:
    """Règles minimales de robustesse : au moins 6 caractères."""
    if not mot_de_passe or len(mot_de_passe) < 6:
        return False, "Le mot de passe doit contenir au moins 6 caractères."
    return True, ""
