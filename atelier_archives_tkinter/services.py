"""
Couche logique métier.

Toutes les règles de gestion (agents, postes, affectations, saisies,
absences, calcul des indicateurs) sont centralisées ici. L'interface
graphique n'exécute jamais de SQL directement : elle appelle ces
fonctions, qui valident les données et lèvent `ErreurMetier` en cas de
problème (valeur négative, droits insuffisants, etc.).
"""
import calendar
from datetime import date, datetime, timedelta

import config
from auth import hacher_mot_de_passe, verifier_mot_de_passe
from database import connexion


class ErreurMetier(Exception):
    """Erreur de validation ou de règle métier destinée à être affichée
    telle quelle à l'utilisateur."""


class ErreurDroits(ErreurMetier):
    """Tentative d'accès à une fonction réservée à un autre rôle."""


# ---------------------------------------------------------------------
# Utilitaires de dates / périodes
# ---------------------------------------------------------------------

def aujourdhui() -> date:
    return date.today()


def borne_periode(type_periode: str, date_ref: date, debut_plage: date | None = None,
                   fin_plage: date | None = None) -> tuple[date, date]:
    """Calcule (date_debut, date_fin) inclusives pour le type de période
    demandé : jour, semaine (lundi-dimanche), mois, ou plage libre."""
    if type_periode == config.PERIODE_JOUR:
        return date_ref, date_ref
    if type_periode == config.PERIODE_SEMAINE:
        debut = date_ref - timedelta(days=date_ref.weekday())
        return debut, debut + timedelta(days=6)
    if type_periode == config.PERIODE_MOIS:
        debut = date_ref.replace(day=1)
        dernier_jour = calendar.monthrange(date_ref.year, date_ref.month)[1]
        return debut, date_ref.replace(day=dernier_jour)
    if type_periode == config.PERIODE_PLAGE:
        if not debut_plage or not fin_plage:
            raise ErreurMetier("Veuillez indiquer une date de début et une date de fin.")
        if debut_plage > fin_plage:
            raise ErreurMetier("La date de début doit précéder la date de fin.")
        return debut_plage, fin_plage
    raise ErreurMetier(f"Type de période inconnu : {type_periode}")


def _iso(d: date) -> str:
    return d.strftime(config.DATE_FMT)


def _plage_jours(debut: date, fin: date):
    jour = debut
    while jour <= fin:
        yield jour
        jour += timedelta(days=1)


# ---------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------

def lister_agents(actifs_seulement: bool = False) -> list[dict]:
    with connexion() as conn:
        requete = "SELECT * FROM agents"
        if actifs_seulement:
            requete += " WHERE actif = 1"
        requete += " ORDER BY nom, prenom"
        return [dict(r) for r in conn.execute(requete).fetchall()]


def obtenir_agent(agent_id: int) -> dict | None:
    with connexion() as conn:
        r = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        return dict(r) if r else None


def creer_agent(nom: str, prenom: str) -> int:
    nom, prenom = nom.strip(), prenom.strip()
    if not nom or not prenom:
        raise ErreurMetier("Le nom et le prénom de l'agent sont obligatoires.")
    with connexion() as conn:
        curseur = conn.execute(
            "INSERT INTO agents (nom, prenom, actif) VALUES (?, ?, 1)", (nom, prenom)
        )
        return curseur.lastrowid


def modifier_agent(agent_id: int, nom: str, prenom: str, actif: bool) -> None:
    nom, prenom = nom.strip(), prenom.strip()
    if not nom or not prenom:
        raise ErreurMetier("Le nom et le prénom de l'agent sont obligatoires.")
    with connexion() as conn:
        conn.execute(
            "UPDATE agents SET nom = ?, prenom = ?, actif = ? WHERE id = ?",
            (nom, prenom, int(actif), agent_id),
        )


# ---------------------------------------------------------------------
# Postes
# ---------------------------------------------------------------------

def lister_postes(actifs_seulement: bool = False) -> list[dict]:
    with connexion() as conn:
        requete = "SELECT * FROM postes"
        if actifs_seulement:
            requete += " WHERE actif = 1"
        requete += " ORDER BY ordre, id"
        return [dict(r) for r in conn.execute(requete).fetchall()]


def obtenir_poste(poste_id: int) -> dict | None:
    with connexion() as conn:
        r = conn.execute("SELECT * FROM postes WHERE id = ?", (poste_id,)).fetchone()
        return dict(r) if r else None


def modifier_poste(poste_id: int, libelle: str, objectif_jour: int, actif: bool) -> None:
    libelle = libelle.strip()
    if not libelle:
        raise ErreurMetier("Le libellé du poste est obligatoire.")
    if objectif_jour < 0:
        raise ErreurMetier("L'objectif journalier ne peut pas être négatif.")
    with connexion() as conn:
        conn.execute(
            "UPDATE postes SET libelle = ?, objectif_jour = ?, actif = ? WHERE id = ?",
            (libelle, int(objectif_jour), int(actif), poste_id),
        )


def creer_poste(code: str, libelle: str, type_poste: str, objectif_jour: int) -> int:
    code, libelle = code.strip().upper(), libelle.strip()
    if not code or not libelle:
        raise ErreurMetier("Le code et le libellé du poste sont obligatoires.")
    if type_poste not in config.TYPES_POSTE:
        raise ErreurMetier("Type de poste invalide.")
    if objectif_jour < 0:
        raise ErreurMetier("L'objectif journalier ne peut pas être négatif.")
    with connexion() as conn:
        existant = conn.execute("SELECT 1 FROM postes WHERE code = ?", (code,)).fetchone()
        if existant:
            raise ErreurMetier(f"Le code de poste « {code} » existe déjà.")
        ordre_max = conn.execute("SELECT COALESCE(MAX(ordre), -1) AS m FROM postes").fetchone()["m"]
        curseur = conn.execute(
            "INSERT INTO postes (code, libelle, type_poste, objectif_jour, actif, ordre) "
            "VALUES (?, ?, ?, ?, 1, ?)",
            (code, libelle, type_poste, int(objectif_jour), ordre_max + 1),
        )
        return curseur.lastrowid


# ---------------------------------------------------------------------
# Motifs d'absence
# ---------------------------------------------------------------------

def lister_motifs(actifs_seulement: bool = False) -> list[dict]:
    with connexion() as conn:
        requete = "SELECT * FROM motifs_absence"
        if actifs_seulement:
            requete += " WHERE actif = 1"
        requete += " ORDER BY libelle"
        return [dict(r) for r in conn.execute(requete).fetchall()]


def creer_motif(libelle: str) -> int:
    libelle = libelle.strip()
    if not libelle:
        raise ErreurMetier("Le libellé du motif est obligatoire.")
    with connexion() as conn:
        existant = conn.execute(
            "SELECT 1 FROM motifs_absence WHERE libelle = ?", (libelle,)
        ).fetchone()
        if existant:
            raise ErreurMetier(f"Le motif « {libelle} » existe déjà.")
        curseur = conn.execute(
            "INSERT INTO motifs_absence (libelle, actif) VALUES (?, 1)", (libelle,)
        )
        return curseur.lastrowid


def modifier_motif(motif_id: int, libelle: str, actif: bool) -> None:
    libelle = libelle.strip()
    if not libelle:
        raise ErreurMetier("Le libellé du motif est obligatoire.")
    with connexion() as conn:
        conn.execute(
            "UPDATE motifs_absence SET libelle = ?, actif = ? WHERE id = ?",
            (libelle, int(actif), motif_id),
        )


# ---------------------------------------------------------------------
# Utilisateurs / authentification
# ---------------------------------------------------------------------

def lister_utilisateurs() -> list[dict]:
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT u.*, a.nom AS agent_nom, a.prenom AS agent_prenom
            FROM utilisateurs u
            LEFT JOIN agents a ON a.id = u.agent_id
            ORDER BY u.login
            """
        ).fetchall()
        return [dict(r) for r in lignes]


def creer_utilisateur(login: str, mot_de_passe: str, role: str, agent_id: int | None) -> int:
    login = login.strip()
    if not login:
        raise ErreurMetier("L'identifiant est obligatoire.")
    if role not in config.ROLES:
        raise ErreurMetier("Rôle invalide.")
    ok, message = auth_mot_de_passe_valide(mot_de_passe)
    if not ok:
        raise ErreurMetier(message)
    if role == config.ROLE_AGENT and not agent_id:
        raise ErreurMetier("Un compte « agent » doit être associé à un agent.")
    hash_mdp, sel = hacher_mot_de_passe(mot_de_passe)
    with connexion() as conn:
        existant = conn.execute("SELECT 1 FROM utilisateurs WHERE login = ?", (login,)).fetchone()
        if existant:
            raise ErreurMetier(f"L'identifiant « {login} » est déjà utilisé.")
        curseur = conn.execute(
            "INSERT INTO utilisateurs "
            "(login, mot_de_passe_hash, sel, role, agent_id, actif, doit_changer_mdp, date_creation) "
            "VALUES (?, ?, ?, ?, ?, 1, 1, ?)",
            (login, hash_mdp, sel, role, agent_id, datetime.now().isoformat(timespec="seconds")),
        )
        return curseur.lastrowid


def auth_mot_de_passe_valide(mot_de_passe: str) -> tuple[bool, str]:
    from auth import mot_de_passe_valide
    return mot_de_passe_valide(mot_de_passe)


def modifier_utilisateur(user_id: int, role: str, agent_id: int | None, actif: bool) -> None:
    if role not in config.ROLES:
        raise ErreurMetier("Rôle invalide.")
    if role == config.ROLE_AGENT and not agent_id:
        raise ErreurMetier("Un compte « agent » doit être associé à un agent.")
    with connexion() as conn:
        conn.execute(
            "UPDATE utilisateurs SET role = ?, agent_id = ?, actif = ? WHERE id = ?",
            (role, agent_id, int(actif), user_id),
        )


def reinitialiser_mot_de_passe(user_id: int, nouveau_mdp: str, forcer_changement: bool = True) -> None:
    ok, message = auth_mot_de_passe_valide(nouveau_mdp)
    if not ok:
        raise ErreurMetier(message)
    hash_mdp, sel = hacher_mot_de_passe(nouveau_mdp)
    with connexion() as conn:
        conn.execute(
            "UPDATE utilisateurs SET mot_de_passe_hash = ?, sel = ?, doit_changer_mdp = ? WHERE id = ?",
            (hash_mdp, sel, int(forcer_changement), user_id),
        )


def changer_son_mot_de_passe(user_id: int, ancien_mdp: str, nouveau_mdp: str) -> None:
    with connexion() as conn:
        u = conn.execute("SELECT * FROM utilisateurs WHERE id = ?", (user_id,)).fetchone()
        if not u or not verifier_mot_de_passe(ancien_mdp, u["mot_de_passe_hash"], u["sel"]):
            raise ErreurMetier("L'ancien mot de passe est incorrect.")
        ok, message = auth_mot_de_passe_valide(nouveau_mdp)
        if not ok:
            raise ErreurMetier(message)
        hash_mdp, sel = hacher_mot_de_passe(nouveau_mdp)
        conn.execute(
            "UPDATE utilisateurs SET mot_de_passe_hash = ?, sel = ?, doit_changer_mdp = 0 WHERE id = ?",
            (hash_mdp, sel, user_id),
        )


def authentifier(login: str, mot_de_passe: str) -> dict:
    with connexion() as conn:
        u = conn.execute("SELECT * FROM utilisateurs WHERE login = ?", (login.strip(),)).fetchone()
        if not u or not verifier_mot_de_passe(mot_de_passe, u["mot_de_passe_hash"], u["sel"]):
            raise ErreurMetier("Identifiant ou mot de passe incorrect.")
        if not u["actif"]:
            raise ErreurMetier("Ce compte est désactivé. Contactez l'administrateur.")
        return dict(u)


def verifier_admin(utilisateur: dict) -> None:
    if not utilisateur or utilisateur.get("role") != config.ROLE_ADMIN:
        raise ErreurDroits("Cette action est réservée à un administrateur.")


# ---------------------------------------------------------------------
# Affectations agent -> poste
# ---------------------------------------------------------------------

def definir_affectation(agent_id: int, poste_id: int, jour: date) -> None:
    with connexion() as conn:
        conn.execute(
            "INSERT INTO affectations (agent_id, poste_id, date_jour) VALUES (?, ?, ?) "
            "ON CONFLICT(agent_id, date_jour) DO UPDATE SET poste_id = excluded.poste_id",
            (agent_id, poste_id, _iso(jour)),
        )


def supprimer_affectation(agent_id: int, jour: date) -> None:
    with connexion() as conn:
        conn.execute(
            "DELETE FROM affectations WHERE agent_id = ? AND date_jour = ?",
            (agent_id, _iso(jour)),
        )


def lister_affectations_du_jour(jour: date) -> list[dict]:
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT af.*, a.nom, a.prenom, p.libelle AS poste_libelle
            FROM affectations af
            JOIN agents a ON a.id = af.agent_id
            JOIN postes p ON p.id = af.poste_id
            WHERE af.date_jour = ?
            """,
            (_iso(jour),),
        ).fetchall()
        return [dict(r) for r in lignes]


def affectation_agent(agent_id: int, jour: date) -> dict | None:
    with connexion() as conn:
        r = conn.execute(
            "SELECT * FROM affectations WHERE agent_id = ? AND date_jour = ?",
            (agent_id, _iso(jour)),
        ).fetchone()
        return dict(r) if r else None


# ---------------------------------------------------------------------
# Absences
# ---------------------------------------------------------------------

def enregistrer_absence(agent_id: int, jour: date, motif_id: int, commentaire: str = "") -> None:
    if not motif_id:
        raise ErreurMetier("Veuillez sélectionner un motif d'absence.")
    with connexion() as conn:
        conn.execute(
            "INSERT INTO absences (agent_id, date_jour, motif_id, commentaire) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(agent_id, date_jour) DO UPDATE SET motif_id = excluded.motif_id, "
            "commentaire = excluded.commentaire",
            (agent_id, _iso(jour), motif_id, commentaire.strip()),
        )


def supprimer_absence(agent_id: int, jour: date) -> None:
    with connexion() as conn:
        conn.execute(
            "DELETE FROM absences WHERE agent_id = ? AND date_jour = ?", (agent_id, _iso(jour))
        )


def est_absent(agent_id: int, jour: date) -> bool:
    with connexion() as conn:
        r = conn.execute(
            "SELECT 1 FROM absences WHERE agent_id = ? AND date_jour = ?",
            (agent_id, _iso(jour)),
        ).fetchone()
        return r is not None


def lister_absences_du_jour(jour: date) -> list[dict]:
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT ab.*, a.nom, a.prenom, m.libelle AS motif_libelle
            FROM absences ab
            JOIN agents a ON a.id = ab.agent_id
            LEFT JOIN motifs_absence m ON m.id = ab.motif_id
            WHERE ab.date_jour = ?
            """,
            (_iso(jour),),
        ).fetchall()
        return [dict(r) for r in lignes]


def lister_absences_periode(debut: date, fin: date) -> list[dict]:
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT ab.*, a.nom, a.prenom, m.libelle AS motif_libelle
            FROM absences ab
            JOIN agents a ON a.id = ab.agent_id
            LEFT JOIN motifs_absence m ON m.id = ab.motif_id
            WHERE ab.date_jour BETWEEN ? AND ?
            ORDER BY ab.date_jour, a.nom
            """,
            (_iso(debut), _iso(fin)),
        ).fetchall()
        return [dict(r) for r in lignes]


# ---------------------------------------------------------------------
# Saisies (dossiers reçus / traités)
# ---------------------------------------------------------------------

def enregistrer_saisie(agent_id: int, poste_id: int, jour: date, recus: int, traites: int) -> None:
    if recus < 0 or traites < 0:
        raise ErreurMetier("Les quantités ne peuvent pas être négatives.")
    with connexion() as conn:
        conn.execute(
            "INSERT INTO saisies (agent_id, poste_id, date_jour, dossiers_recus, dossiers_traites) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(agent_id, poste_id, date_jour) DO UPDATE SET "
            "dossiers_recus = excluded.dossiers_recus, dossiers_traites = excluded.dossiers_traites",
            (agent_id, poste_id, _iso(jour), int(recus), int(traites)),
        )
        # Une saisie vaut affectation implicite au poste ce jour-là.
        conn.execute(
            "INSERT INTO affectations (agent_id, poste_id, date_jour) VALUES (?, ?, ?) "
            "ON CONFLICT(agent_id, date_jour) DO UPDATE SET poste_id = excluded.poste_id",
            (agent_id, poste_id, _iso(jour)),
        )


def obtenir_saisie(agent_id: int, poste_id: int, jour: date) -> dict | None:
    with connexion() as conn:
        r = conn.execute(
            "SELECT * FROM saisies WHERE agent_id = ? AND poste_id = ? AND date_jour = ?",
            (agent_id, poste_id, _iso(jour)),
        ).fetchone()
        return dict(r) if r else None


def lister_saisies_periode(debut: date, fin: date, poste_id: int | None = None) -> list[dict]:
    with connexion() as conn:
        requete = """
            SELECT s.*, a.nom, a.prenom, p.libelle AS poste_libelle, p.type_poste
            FROM saisies s
            JOIN agents a ON a.id = s.agent_id
            JOIN postes p ON p.id = s.poste_id
            WHERE s.date_jour BETWEEN ? AND ?
        """
        params: list = [_iso(debut), _iso(fin)]
        if poste_id:
            requete += " AND s.poste_id = ?"
            params.append(poste_id)
        requete += " ORDER BY s.date_jour, p.ordre"
        return [dict(r) for r in conn.execute(requete, params).fetchall()]


# ---------------------------------------------------------------------
# Indicateurs et tableau de bord
# ---------------------------------------------------------------------

def _agents_presents_affectes(conn, poste_id: int, jour: date) -> int:
    """Nombre d'agents affectés à ce poste ce jour-là et non marqués absents."""
    lignes = conn.execute(
        "SELECT agent_id FROM affectations WHERE poste_id = ? AND date_jour = ?",
        (poste_id, _iso(jour)),
    ).fetchall()
    total = 0
    for ligne in lignes:
        absent = conn.execute(
            "SELECT 1 FROM absences WHERE agent_id = ? AND date_jour = ?",
            (ligne["agent_id"], _iso(jour)),
        ).fetchone()
        if not absent:
            total += 1
    return total


def calculer_indicateurs_periode(debut: date, fin: date) -> dict:
    """Calcule, pour chaque poste actif et pour l'ensemble, le réalisé,
    l'objectif ajusté au nombre d'agents présents, le taux d'atteinte et
    l'écart, ainsi que l'évolution quotidienne et les absences de la
    période. Gère explicitement les périodes sans donnée (division par
    zéro) et les journées où l'agent est absent toute la journée."""
    postes = lister_postes(actifs_seulement=True)
    with connexion() as conn:
        resultats_postes = []
        realise_global = 0
        objectif_global = 0
        for poste in postes:
            realise = conn.execute(
                "SELECT COALESCE(SUM(dossiers_traites), 0) AS s FROM saisies "
                "WHERE poste_id = ? AND date_jour BETWEEN ? AND ?",
                (poste["id"], _iso(debut), _iso(fin)),
            ).fetchone()["s"]
            objectif_ajuste = 0
            for jour in _plage_jours(debut, fin):
                nb_presents = _agents_presents_affectes(conn, poste["id"], jour)
                objectif_ajuste += nb_presents * poste["objectif_jour"]
            taux = (realise / objectif_ajuste * 100) if objectif_ajuste > 0 else None
            resultats_postes.append(
                {
                    "poste_id": poste["id"],
                    "libelle": poste["libelle"],
                    "type_poste": poste["type_poste"],
                    "objectif_jour": poste["objectif_jour"],
                    "realise": realise,
                    "objectif_ajuste": objectif_ajuste,
                    "ecart": realise - objectif_ajuste,
                    "taux": taux,
                }
            )
            realise_global += realise
            objectif_global += objectif_ajuste

        taux_global = (realise_global / objectif_global * 100) if objectif_global > 0 else None

        # Évolution quotidienne (pour la courbe)
        evolution = []
        for jour in _plage_jours(debut, fin):
            r = conn.execute(
                "SELECT COALESCE(SUM(dossiers_traites), 0) AS s FROM saisies WHERE date_jour = ?",
                (_iso(jour),),
            ).fetchone()["s"]
            obj_jour = sum(
                _agents_presents_affectes(conn, p["id"], jour) * p["objectif_jour"] for p in postes
            )
            evolution.append({"date": jour, "realise": r, "objectif": obj_jour})

    absences = lister_absences_periode(debut, fin)

    return {
        "debut": debut,
        "fin": fin,
        "postes": resultats_postes,
        "global": {
            "realise": realise_global,
            "objectif_ajuste": objectif_global,
            "ecart": realise_global - objectif_global,
            "taux": taux_global,
        },
        "evolution": evolution,
        "absences": absences,
    }


def calculer_productivite_agents(debut: date, fin: date) -> list[dict]:
    """Productivité moyenne (dossiers traités / jour travaillé) par agent
    sur la période. Un agent sans aucune saisie n'apparaît pas (évite la
    division par zéro)."""
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT a.id, a.nom, a.prenom,
                   COUNT(DISTINCT s.date_jour) AS jours_travailles,
                   COALESCE(SUM(s.dossiers_traites), 0) AS total_traites
            FROM agents a
            JOIN saisies s ON s.agent_id = a.id
            WHERE s.date_jour BETWEEN ? AND ?
            GROUP BY a.id, a.nom, a.prenom
            ORDER BY a.nom, a.prenom
            """,
            (_iso(debut), _iso(fin)),
        ).fetchall()
    resultats = []
    for l in lignes:
        d = dict(l)
        d["moyenne_jour"] = (d["total_traites"] / d["jours_travailles"]) if d["jours_travailles"] else 0
        resultats.append(d)
    return resultats
