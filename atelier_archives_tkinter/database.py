"""
Couche base de données.

Ouvre/ferme les connexions SQLite, crée le schéma au premier lancement et
insère les données de référence par défaut (postes, motifs d'absence,
compte administrateur). Toutes les autres couches passent par
`connexion()` pour accéder aux données.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import config
from auth import hacher_mot_de_passe

SCHEMA = """
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS postes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    libelle TEXT NOT NULL,
    type_poste TEXT NOT NULL CHECK(type_poste IN ('preparation', 'numerisation')),
    objectif_jour INTEGER NOT NULL DEFAULT 0,
    actif INTEGER NOT NULL DEFAULT 1,
    ordre INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS motifs_absence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    libelle TEXT UNIQUE NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT UNIQUE NOT NULL,
    mot_de_passe_hash TEXT NOT NULL,
    sel TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'agent')),
    agent_id INTEGER REFERENCES agents(id),
    actif INTEGER NOT NULL DEFAULT 1,
    doit_changer_mdp INTEGER NOT NULL DEFAULT 0,
    date_creation TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS affectations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL REFERENCES agents(id),
    poste_id INTEGER NOT NULL REFERENCES postes(id),
    date_jour TEXT NOT NULL,
    UNIQUE(agent_id, date_jour)
);

CREATE TABLE IF NOT EXISTS saisies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL REFERENCES agents(id),
    poste_id INTEGER NOT NULL REFERENCES postes(id),
    date_jour TEXT NOT NULL,
    dossiers_recus INTEGER NOT NULL DEFAULT 0,
    dossiers_traites INTEGER NOT NULL DEFAULT 0,
    UNIQUE(agent_id, poste_id, date_jour)
);

CREATE TABLE IF NOT EXISTS absences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL REFERENCES agents(id),
    date_jour TEXT NOT NULL,
    motif_id INTEGER REFERENCES motifs_absence(id),
    commentaire TEXT,
    UNIQUE(agent_id, date_jour)
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connexion():
    """Fournit une connexion transactionnelle : commit si tout se passe
    bien, rollback automatique en cas d'exception."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _seed_postes(conn: sqlite3.Connection) -> None:
    existant = conn.execute("SELECT COUNT(*) AS n FROM postes").fetchone()["n"]
    if existant:
        return
    for ordre, (code, libelle, type_poste, objectif) in enumerate(config.POSTES_DEFAUT):
        conn.execute(
            "INSERT INTO postes (code, libelle, type_poste, objectif_jour, actif, ordre) "
            "VALUES (?, ?, ?, ?, 1, ?)",
            (code, libelle, type_poste, objectif, ordre),
        )


def _seed_motifs(conn: sqlite3.Connection) -> None:
    existant = conn.execute("SELECT COUNT(*) AS n FROM motifs_absence").fetchone()["n"]
    if existant:
        return
    for libelle in config.MOTIFS_ABSENCE_DEFAUT:
        conn.execute("INSERT INTO motifs_absence (libelle, actif) VALUES (?, 1)", (libelle,))


def _seed_admin(conn: sqlite3.Connection) -> None:
    existant = conn.execute(
        "SELECT COUNT(*) AS n FROM utilisateurs WHERE role = 'admin'"
    ).fetchone()["n"]
    if existant:
        return
    hash_mdp, sel = hacher_mot_de_passe(config.DEFAULT_ADMIN_PASSWORD)
    conn.execute(
        "INSERT INTO utilisateurs "
        "(login, mot_de_passe_hash, sel, role, agent_id, actif, doit_changer_mdp, date_creation) "
        "VALUES (?, ?, ?, 'admin', NULL, 1, 1, ?)",
        (config.DEFAULT_ADMIN_LOGIN, hash_mdp, sel, datetime.now().isoformat(timespec="seconds")),
    )


def initialiser_base() -> None:
    """Crée le schéma s'il n'existe pas et insère les données de référence
    par défaut. Idempotent : peut être appelée à chaque lancement."""
    with connexion() as conn:
        conn.executescript(SCHEMA)
        _seed_postes(conn)
        _seed_motifs(conn)
        _seed_admin(conn)
