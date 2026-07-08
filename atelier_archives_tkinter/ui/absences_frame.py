"""
Onglet « Absences » (réservé à l'administrateur).

Pour une date donnée, affiche tous les agents actifs avec un statut
Présent/Absent. Lorsqu'un agent est marqué absent, un motif (liste
paramétrable) et un commentaire libre peuvent être renseignés.
"""
import tkinter as tk
from tkinter import ttk

import services
from ui.widgets import SaisieDate, erreur, info

PRESENT = "Présent"
ABSENT = "Absent"


class AbsencesFrame(ttk.Frame):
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

        self._table = ttk.Frame(self)
        self._table.pack(fill="both", expand=True)

        entetes = ["Agent", "Statut", "Motif", "Commentaire"]
        for col, texte in enumerate(entetes):
            ttk.Label(self._table, text=texte, font=("Segoe UI", 9, "bold")).grid(
                row=0, column=col, padx=6, pady=4, sticky="w"
            )

        ttk.Button(self, text="Enregistrer", command=self._enregistrer).pack(anchor="e", pady=10)

        self._charger()

    def on_show(self) -> None:
        self._charger()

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

        agents = services.lister_agents(actifs_seulement=True)
        motifs = services.lister_motifs(actifs_seulement=True)
        noms_motifs = [m["libelle"] for m in motifs]
        absences_jour = {a["agent_id"]: a for a in services.lister_absences_du_jour(jour)}

        for i, agent in enumerate(agents, start=1):
            absence = absences_jour.get(agent["id"])

            ttk.Label(self._table, text=f"{agent['prenom']} {agent['nom']}").grid(
                row=i, column=0, padx=6, pady=3, sticky="w"
            )

            var_statut = tk.StringVar(value=ABSENT if absence else PRESENT)
            combo_statut = ttk.Combobox(
                self._table, textvariable=var_statut, values=[PRESENT, ABSENT],
                state="readonly", width=12,
            )
            combo_statut.grid(row=i, column=1, padx=6, pady=3)

            var_motif = tk.StringVar(value=absence["motif_libelle"] if absence and absence["motif_libelle"] else (noms_motifs[0] if noms_motifs else ""))
            combo_motif = ttk.Combobox(
                self._table, textvariable=var_motif, values=noms_motifs, state="readonly", width=16
            )
            combo_motif.grid(row=i, column=2, padx=6, pady=3)

            var_commentaire = tk.StringVar(value=(absence["commentaire"] if absence else "") or "")
            entree_commentaire = ttk.Entry(self._table, textvariable=var_commentaire, width=30)
            entree_commentaire.grid(row=i, column=3, padx=6, pady=3)

            def basculer(combo_m=combo_motif, entree_c=entree_commentaire, var_s=var_statut):
                actif = var_s.get() == ABSENT
                combo_m.configure(state="readonly" if actif else "disabled")
                entree_c.configure(state="normal" if actif else "disabled")

            combo_statut.bind("<<ComboboxSelected>>", lambda e, f=basculer: f())
            basculer()

            self._lignes.append(
                {
                    "agent": agent,
                    "var_statut": var_statut,
                    "var_motif": var_motif,
                    "var_commentaire": var_commentaire,
                }
            )

    def _enregistrer(self) -> None:
        try:
            jour = self.selecteur_date.get_date()
        except ValueError:
            erreur("Date invalide", "Veuillez sélectionner une date valide.")
            return

        motifs = {m["libelle"]: m["id"] for m in services.lister_motifs(actifs_seulement=True)}
        erreurs = []
        for ligne in self._lignes:
            agent = ligne["agent"]
            try:
                if ligne["var_statut"].get() == ABSENT:
                    motif_id = motifs.get(ligne["var_motif"].get())
                    services.enregistrer_absence(
                        agent["id"], jour, motif_id, ligne["var_commentaire"].get()
                    )
                else:
                    services.supprimer_absence(agent["id"], jour)
            except services.ErreurMetier as e:
                erreurs.append(f"{agent['prenom']} {agent['nom']} : {e}")

        if erreurs:
            erreur("Erreurs", "\n".join(erreurs))
        else:
            info("Absences", "Les statuts de présence ont été enregistrés.")
        self._charger()
