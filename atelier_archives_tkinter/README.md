# Atelier de préparation et de numérisation — Tableau de bord (Tkinter)

Application de bureau Python/Tkinter permettant de piloter l'activité
quotidienne d'un atelier d'archives composé de **4 postes de préparation**
(objectif : 20 dossiers/jour/poste) et **1 poste de numérisation**
(objectif : 100 dossiers/jour), avec suivi des présences, calcul
d'indicateurs et exports CSV / Excel / PDF.

## Sommaire

- [Architecture](#architecture)
- [Schéma de la base de données](#schéma-de-la-base-de-données)
- [Installation](#installation)
- [Première connexion](#première-connexion)
- [Utilisation](#utilisation)
- [Cas limites gérés](#cas-limites-gérés)

## Architecture

```
atelier_archives_tkinter/
├── main.py                      # Point d'entrée
├── config.py                    # Constantes (chemins, rôles, valeurs par défaut)
├── database.py                  # Connexion SQLite, création du schéma, données de référence
├── auth.py                      # Hachage / vérification des mots de passe (hashlib+sel, bcrypt si dispo)
├── services.py                  # Logique métier : agents, postes, saisies, absences, indicateurs
├── exports.py                    # Export CSV / Excel (openpyxl+pandas) / PDF (ReportLab)
├── ui/
│   ├── app_window.py             # Fenêtre principale, menu, onglets selon le rôle
│   ├── login_frame.py             # Écran de connexion + changement de mot de passe
│   ├── widgets.py                  # Composants réutilisables (date, entier validé)
│   ├── saisie_frame.py              # Saisie quotidienne (affectation + dossiers reçus/traités)
│   ├── absences_frame.py             # Gestion des présences / absences (admin)
│   ├── dashboard_frame.py             # Indicateurs, graphiques, exports
│   ├── admin_agents_frame.py           # Gestion des agents (admin)
│   ├── admin_utilisateurs_frame.py      # Gestion des comptes utilisateurs (admin)
│   └── admin_config_frame.py             # Configuration des postes et motifs d'absence (admin)
├── requirements.txt
└── README.md
```

La séparation respecte quatre couches : **base de données** (`database.py`),
**logique métier** (`services.py`), **authentification** (`auth.py`) et
**interface graphique** (`ui/`). L'interface n'exécute jamais de SQL
directement ; elle appelle uniquement les fonctions de `services`, qui
valident les données et lèvent `ErreurMetier` / `ErreurDroits` en cas de
problème.

La base SQLite (`atelier_archives.db`) est créée automatiquement au
premier lancement, à côté des fichiers du projet.

## Schéma de la base de données

| Table | Rôle | Colonnes principales |
|---|---|---|
| `agents` | Personnes physiques travaillant à l'atelier | `id`, `nom`, `prenom`, `actif` |
| `postes` | Les 5 postes (4 préparation + 1 numérisation), paramétrables | `id`, `code`, `libelle`, `type_poste`, `objectif_jour`, `actif`, `ordre` |
| `motifs_absence` | Liste paramétrable des motifs (congé, maladie, formation, mission, autre…) | `id`, `libelle`, `actif` |
| `utilisateurs` | Comptes de connexion (admin / agent) | `id`, `login`, `mot_de_passe_hash`, `sel`, `role`, `agent_id`, `actif`, `doit_changer_mdp` |
| `affectations` | Poste occupé par un agent à une date donnée (unique par agent+jour) | `id`, `agent_id`, `poste_id`, `date_jour` |
| `saisies` | Dossiers reçus/traités par agent, poste et jour (unique par agent+poste+jour) | `id`, `agent_id`, `poste_id`, `date_jour`, `dossiers_recus`, `dossiers_traites` |
| `absences` | Statut d'absence par agent et par jour (unique par agent+jour) | `id`, `agent_id`, `date_jour`, `motif_id`, `commentaire` |

Relations : `utilisateurs.agent_id → agents.id`,
`affectations.agent_id/poste_id → agents.id/postes.id`,
`saisies.agent_id/poste_id → agents.id/postes.id`,
`absences.agent_id → agents.id`, `absences.motif_id → motifs_absence.id`.

**Calcul de l'objectif ajusté** : pour chaque poste et chaque jour,
l'objectif ajusté = *objectif journalier du poste* × *nombre d'agents
affectés à ce poste ce jour-là et non déclarés absents*. Un agent absent
toute la journée ne fait donc pas baisser le taux d'atteinte de son poste.

## Installation

Prérequis : **Python 3.10+** (le code utilise la syntaxe `int | None`).
Tkinter fait partie de la bibliothèque standard mais peut nécessiter un
paquet système sur Linux :

```bash
# Debian / Ubuntu
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter
```

Installation des dépendances Python :

```bash
cd atelier_archives_tkinter
python3 -m venv venv
source venv/bin/activate        # sous Windows : venv\Scripts\activate
pip install -r requirements.txt
```

`bcrypt` est optionnel : s'il est installé (`pip install bcrypt`), il est
utilisé automatiquement pour le hachage des mots de passe ; sinon,
l'application se replie sur `hashlib.pbkdf2_hmac` (SHA-256, 200 000
itérations, sel aléatoire par utilisateur) — dans les deux cas, aucun mot
de passe n'est jamais stocké en clair.

## Lancement

```bash
python main.py
```

Au premier lancement, la base `atelier_archives.db` est créée
automatiquement avec :
- les 5 postes par défaut (Préparation 1 à 4 : objectif 20/jour ;
  Numérisation : objectif 100/jour) ;
- les 5 motifs d'absence par défaut (Congé, Maladie, Formation, Mission,
  Autre) ;
- un compte administrateur par défaut.

## Première connexion

| Identifiant | Mot de passe |
|---|---|
| `admin` | `Admin@123` |

⚠️ **Ce mot de passe doit être changé dès la première connexion** :
l'application l'exige automatiquement (boîte de dialogue non contournable
tant qu'un nouveau mot de passe n'a pas été défini). Vous pouvez ensuite
créer les comptes réels depuis l'onglet **Utilisateurs** et désactiver ou
modifier le compte `admin` si nécessaire (au moins un compte administrateur
actif doit toujours subsister).

## Utilisation

### Rôle Administrateur
- **Saisie quotidienne**, **Absences**, **Tableau de bord** (avec exports).
- **Agents** : créer/modifier les agents, activer/désactiver.
- **Utilisateurs** : créer les comptes, définir le rôle, associer un
  agent, réinitialiser un mot de passe, activer/désactiver un compte.
- **Configuration** : renommer les postes, modifier les objectifs
  journaliers, activer/désactiver un poste, gérer les motifs d'absence.

### Rôle Agent / Opérateur
- **Saisie quotidienne** : uniquement sa propre ligne (poste du jour,
  dossiers reçus/traités).
- **Tableau de bord** : consultation des indicateurs et graphiques (les
  boutons d'export ne sont visibles que pour l'administrateur).

### Tableau de bord
- Période : Jour / Semaine / Mois / Plage personnalisée.
- Indicateurs par poste : objectif ajusté, réalisé, écart, taux
  d'atteinte (%).
- Productivité moyenne par agent (dossiers traités / jour travaillé).
- Deux graphiques matplotlib intégrés : réalisé vs objectif par poste
  (histogramme) et évolution quotidienne de la production (courbe).
- Exports (administrateur) : CSV, Excel (`.xlsx`, feuilles Saisies /
  Absences / Synthèse / Productivité), PDF (page de garde, tableau de
  synthèse, graphique, tableau des absences).

## Cas limites gérés

- **Aucune donnée sur la période** : les indicateurs affichent 0 et le
  taux affiche « N/A » plutôt que de lever une division par zéro.
- **Agent absent toute la journée** : sa ligne de saisie est désactivée
  ce jour-là et l'objectif ajusté du poste ne le compte pas.
- **Accès à une fonction admin sans les droits** : chaque écran et chaque
  fonction de `services.py` réservés à l'administrateur vérifient le rôle
  et lèvent `ErreurDroits`, affichée à l'écran plutôt que d'exécuter
  l'action.
- **Saisies négatives ou dates invalides** : validation systématique côté
  interface (champs numériques filtrés à la frappe) et côté logique
  métier (`ErreurMetier` si valeur négative ou date incohérente).
