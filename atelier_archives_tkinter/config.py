"""
Constantes de configuration de l'application.

Centralise les chemins, libellés par défaut et paramètres utilisés par
les différentes couches (base de données, authentification, interface).
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "atelier_archives.db"

APP_TITLE = "Atelier de préparation et de numérisation — Tableau de bord"

# Rôles applicatifs
ROLE_ADMIN = "admin"
ROLE_AGENT = "agent"
ROLES = (ROLE_ADMIN, ROLE_AGENT)

# Types de poste
TYPE_PREPARATION = "preparation"
TYPE_NUMERISATION = "numerisation"
TYPES_POSTE = (TYPE_PREPARATION, TYPE_NUMERISATION)

# Périodes prédéfinies pour les indicateurs du tableau de bord
PERIODE_JOUR = "jour"
PERIODE_SEMAINE = "semaine"
PERIODE_MOIS = "mois"
PERIODE_PLAGE = "plage"

# Compte administrateur créé automatiquement au premier lancement
DEFAULT_ADMIN_LOGIN = "admin"
DEFAULT_ADMIN_PASSWORD = "Admin@123"

# Motifs d'absence par défaut (paramétrables ensuite depuis l'interface)
MOTIFS_ABSENCE_DEFAUT = ["Congé", "Maladie", "Formation", "Mission", "Autre"]

# Postes créés par défaut au premier lancement : (code, libellé, type, objectif/jour)
POSTES_DEFAUT = [
    ("PREP1", "Préparation 1", TYPE_PREPARATION, 20),
    ("PREP2", "Préparation 2", TYPE_PREPARATION, 20),
    ("PREP3", "Préparation 3", TYPE_PREPARATION, 20),
    ("PREP4", "Préparation 4", TYPE_PREPARATION, 20),
    ("NUM1", "Numérisation", TYPE_NUMERISATION, 100),
]

# Formats de date
DATE_FMT = "%Y-%m-%d"
DATE_FMT_AFFICHAGE = "%d/%m/%Y"
