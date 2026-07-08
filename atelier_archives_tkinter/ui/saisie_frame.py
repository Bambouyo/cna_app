"""
Onglet « Saisie quotidienne ».

Pour une date donnée, chaque agent actif apparaît sur une ligne avec le
poste auquel il est affecté ce jour-là (modifiable) et le nombre de
dossiers reçus / traités. L'administrateur voit et modifie tous les
agents ; un agent connecté ne voit et ne modifie que sa propre ligne. Les
lignes correspondant à un agent absent ce jour-là sont désactivées.
"""
import tkinter as tk
from tkinter import ttk

import config
import services
from ui.widgets import SaisieDate, enregistrer_validation_entier, erreur, info, lire_entier

NON_AFFECTE = "— Non affecté —"


class SaisieFrame(ttk.Frame):
    def __init__(self, parent, utilisateur: dict, app):
        super().__init__(parent, padding=10)
        self.utilisateur = utilisateur
        self.app = app
        self._lignes: list[dict] = []

        entete = ttk.Frame(self)
        entete.pack(fill="x", pady=(0, 10))
        ttk.Label(entete, text="Date :", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.selecteur_date = SaisieDate(entete, on_change=self._charger)
        self.selecteur_date.pack(side="left", padx=8)
        ttk.Button(entete, text="Actualiser", command=self._charger).pack(side="left", padx=8)

        conteneur_table = ttk.Frame(self)
        conteneur_table.pack(fill="both", expand=True)
        self._table = conteneur_table

        entetes = ["Agent", "Poste", "Absence", "Dossiers reçus", "Dossiers traités"]
        for col, texte in enumerate(entetes):
            ttk.Label(conteneur_table, text=texte, font=("Segoe UI", 9, "bold")).grid(
                row=0, column=col, padx=6, pady=4, sticky="w"
            )

        ttk.Button(self, text="Enregistrer", command=self._enregistrer).pack(anchor="e", pady=10)

        self._charger()

    def on_show(self) -> None:
        self._charger()

    # -- Chargement -------------------------------------------------------

    def _agents_visibles(self) -> list[dict]:
        agents = services.lister_agents(actifs_seulement=True)
        if self.utilisateur["role"] == config.ROLE_ADMIN:
            return agents
        mon_agent_id = self.utilisateur.get("agent_id")
        return [a for a in agents if a["id"] == mon_agent_id]

    def _charger(self) -> None:
        for widgets in self._lignes:
            for w in widgets.values():
                if isinstance(w, tk.Widget):
                    w.destroy()
        self._lignes = []

        try:
            jour = self.selecteur_date.get_date()
        except ValueError:
            return

        postes = services.lister_postes(actifs_seulement=True)
        noms_postes = [p["libelle"] for p in postes]
        agents = self._agents_visibles()

        if not agents:
            ttk.Label(
                self._table,
                text="Votre compte n'est associé à aucun agent. Contactez l'administrateur.",
                foreground="#B91C1C",
            ).grid(row=1, column=0, columnspan=5, sticky="w", pady=10)
            return

        for i, agent in enumerate(agents, start=1):
            absent = services.est_absent(agent["id"], jour)

            label_nom = ttk.Label(self._table, text=f"{agent['prenom']} {agent['nom']}")
            label_nom.grid(row=i, column=0, padx=6, pady=3, sticky="w")

            affectation = services.affectation_agent(agent["id"], jour)
            poste_id_actuel = affectation["poste_id"] if affectation else None

            var_poste = tk.StringVar()
            combo_poste = ttk.Combobox(
                self._table, textvariable=var_poste, values=[NON_AFFECTE] + noms_postes,
                state="readonly" if not absent else "disabled", width=22,
            )
            if poste_id_actuel:
                libelle_actuel = next((p["libelle"] for p in postes if p["id"] == poste_id_actuel), None)
                var_poste.set(libelle_actuel or NON_AFFECTE)
            else:
                var_poste.set(NON_AFFECTE)
            combo_poste.grid(row=i, column=1, padx=6, pady=3)

            if absent:
                motifs = {m["id"]: m["libelle"] for m in services.lister_motifs()}
                absences_jour = {a["agent_id"]: a for a in services.lister_absences_du_jour(jour)}
                motif_txt = absences_jour.get(agent["id"], {}).get("motif_libelle") or "Absent"
                label_absence = ttk.Label(self._table, text=motif_txt, foreground="#B91C1C")
            else:
                label_absence = ttk.Label(self._table, text="Présent", foreground="#047857")
            label_absence.grid(row=i, column=2, padx=6, pady=3)

            saisie_existante = None
            if poste_id_actuel:
                saisie_existante = services.obtenir_saisie(agent["id"], poste_id_actuel, jour)

            var_recus = tk.StringVar(value=str(saisie_existante["dossiers_recus"]) if saisie_existante else "")
            var_traites = tk.StringVar(value=str(saisie_existante["dossiers_traites"]) if saisie_existante else "")

            validation = enregistrer_validation_entier(self._table)
            entree_recus = ttk.Entry(
                self._table, textvariable=var_recus, width=10, justify="center",
                validate="key", validatecommand=(validation, "%P"),
                state="disabled" if absent else "normal",
            )
            entree_recus.grid(row=i, column=3, padx=6, pady=3)
            entree_traites = ttk.Entry(
                self._table, textvariable=var_traites, width=10, justify="center",
                validate="key", validatecommand=(validation, "%P"),
                state="disabled" if absent else "normal",
            )
            entree_traites.grid(row=i, column=4, padx=6, pady=3)

            self._lignes.append(
                {
                    "agent": agent,
                    "absent": absent,
                    "label_nom": label_nom,
                    "combo_poste": combo_poste,
                    "var_poste": var_poste,
                    "label_absence": label_absence,
                    "var_recus": var_recus,
                    "var_traites": var_traites,
                    "entree_recus": entree_recus,
                    "entree_traites": entree_traites,
                }
            )

    # -- Enregistrement ----------------------------------------------------

    def _enregistrer(self) -> None:
        try:
            jour = self.selecteur_date.get_date()
        except ValueError:
            erreur("Date invalide", "Veuillez sélectionner une date valide.")
            return

        postes = {p["libelle"]: p["id"] for p in services.lister_postes(actifs_seulement=True)}

        erreurs = []
        for ligne in self._lignes:
            if ligne["absent"]:
                continue
            agent = ligne["agent"]
            nom_poste = ligne["var_poste"].get()
            try:
                if nom_poste == NON_AFFECTE or not nom_poste:
                    affectation = services.affectation_agent(agent["id"], jour)
                    if affectation:
                        services.supprimer_affectation(agent["id"], jour)
                    continue
                poste_id = postes[nom_poste]
                recus = lire_entier(ligne["var_recus"], "Dossiers reçus")
                traites = lire_entier(ligne["var_traites"], "Dossiers traités")
                services.enregistrer_saisie(agent["id"], poste_id, jour, recus, traites)
            except (ValueError, services.ErreurMetier) as e:
                erreurs.append(f"{agent['prenom']} {agent['nom']} : {e}")

        if erreurs:
            erreur("Erreurs de saisie", "\n".join(erreurs))
        else:
            info("Saisie", "Les données ont été enregistrées.")
        self._charger()
