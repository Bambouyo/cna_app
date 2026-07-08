"""Onglet « Agents » (administrateur) : gestion de la liste des agents."""
import tkinter as tk
from tkinter import ttk

import services
from ui.widgets import confirmer, erreur, info


class AdminAgentsFrame(ttk.Frame):
    def __init__(self, parent, utilisateur: dict, app):
        super().__init__(parent, padding=10)
        self.utilisateur = utilisateur
        self.app = app
        self._agent_selectionne: int | None = None

        try:
            services.verifier_admin(utilisateur)
        except services.ErreurDroits as e:
            ttk.Label(self, text=str(e), foreground="#B91C1C").pack(pady=20)
            return

        panneau = ttk.Frame(self)
        panneau.pack(fill="both", expand=True)

        panneau_liste = ttk.Frame(panneau)
        panneau_liste.pack(side="left", fill="both", expand=True, padx=(0, 10))

        colonnes = ("nom", "prenom", "actif")
        self.arbre = ttk.Treeview(panneau_liste, columns=colonnes, show="headings", height=15)
        for col, titre in zip(colonnes, ["Nom", "Prénom", "Actif"]):
            self.arbre.heading(col, text=titre)
            self.arbre.column(col, width=140, anchor="w")
        self.arbre.pack(fill="both", expand=True)
        self.arbre.bind("<<TreeviewSelect>>", self._selectionner)

        panneau_form = ttk.LabelFrame(panneau, text="Agent")
        panneau_form.pack(side="left", fill="y")

        ttk.Label(panneau_form, text="Nom :").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.var_nom = tk.StringVar()
        ttk.Entry(panneau_form, textvariable=self.var_nom, width=24).grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(panneau_form, text="Prénom :").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.var_prenom = tk.StringVar()
        ttk.Entry(panneau_form, textvariable=self.var_prenom, width=24).grid(row=1, column=1, padx=6, pady=6)

        self.var_actif = tk.BooleanVar(value=True)
        ttk.Checkbutton(panneau_form, text="Actif", variable=self.var_actif).grid(
            row=2, column=0, columnspan=2, sticky="w", padx=6, pady=6
        )

        boutons = ttk.Frame(panneau_form)
        boutons.grid(row=3, column=0, columnspan=2, pady=10)
        ttk.Button(boutons, text="Nouvel agent", command=self._nouveau).pack(side="left", padx=4)
        ttk.Button(boutons, text="Enregistrer", command=self._enregistrer).pack(side="left", padx=4)

        self._charger()

    def on_show(self) -> None:
        self._charger()

    def _charger(self) -> None:
        for ligne in self.arbre.get_children():
            self.arbre.delete(ligne)
        for agent in services.lister_agents():
            self.arbre.insert(
                "", "end", iid=str(agent["id"]),
                values=(agent["nom"], agent["prenom"], "Oui" if agent["actif"] else "Non"),
            )

    def _selectionner(self, _event) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        agent = services.obtenir_agent(int(selection[0]))
        if not agent:
            return
        self._agent_selectionne = agent["id"]
        self.var_nom.set(agent["nom"])
        self.var_prenom.set(agent["prenom"])
        self.var_actif.set(bool(agent["actif"]))

    def _nouveau(self) -> None:
        self._agent_selectionne = None
        self.var_nom.set("")
        self.var_prenom.set("")
        self.var_actif.set(True)

    def _enregistrer(self) -> None:
        try:
            if self._agent_selectionne is None:
                services.creer_agent(self.var_nom.get(), self.var_prenom.get())
                info("Agent", "Agent créé avec succès.")
            else:
                services.modifier_agent(
                    self._agent_selectionne, self.var_nom.get(), self.var_prenom.get(), self.var_actif.get()
                )
                info("Agent", "Agent modifié avec succès.")
        except services.ErreurMetier as e:
            erreur("Agent", str(e))
            return
        self._nouveau()
        self._charger()
