"""
Onglet « Utilisateurs » (administrateur) : création et gestion des
comptes (identifiant, mot de passe, rôle, agent associé), activation et
désactivation, réinitialisation de mot de passe.
"""
import tkinter as tk
from tkinter import ttk

import config
import services
from ui.widgets import confirmer, erreur, info

LIBELLE_ROLE = {config.ROLE_ADMIN: "Administrateur", config.ROLE_AGENT: "Agent / Opérateur"}
ROLE_PAR_LIBELLE = {v: k for k, v in LIBELLE_ROLE.items()}
SANS_AGENT = "— Aucun —"


class AdminUtilisateursFrame(ttk.Frame):
    def __init__(self, parent, utilisateur: dict, app):
        super().__init__(parent, padding=10)
        self.utilisateur = utilisateur
        self.app = app
        self._utilisateur_selectionne: int | None = None

        try:
            services.verifier_admin(utilisateur)
        except services.ErreurDroits as e:
            ttk.Label(self, text=str(e), foreground="#B91C1C").pack(pady=20)
            return

        panneau = ttk.Frame(self)
        panneau.pack(fill="both", expand=True)

        panneau_liste = ttk.Frame(panneau)
        panneau_liste.pack(side="left", fill="both", expand=True, padx=(0, 10))

        colonnes = ("login", "role", "agent", "actif")
        self.arbre = ttk.Treeview(panneau_liste, columns=colonnes, show="headings", height=15)
        for col, titre in zip(colonnes, ["Identifiant", "Rôle", "Agent associé", "Actif"]):
            self.arbre.heading(col, text=titre)
            self.arbre.column(col, width=140, anchor="w")
        self.arbre.pack(fill="both", expand=True)
        self.arbre.bind("<<TreeviewSelect>>", self._selectionner)

        panneau_form = ttk.LabelFrame(panneau, text="Compte utilisateur")
        panneau_form.pack(side="left", fill="y")

        ttk.Label(panneau_form, text="Identifiant :").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.var_login = tk.StringVar()
        self.entree_login = ttk.Entry(panneau_form, textvariable=self.var_login, width=24)
        self.entree_login.grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(panneau_form, text="Mot de passe :").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.var_mdp = tk.StringVar()
        self.entree_mdp = ttk.Entry(panneau_form, textvariable=self.var_mdp, show="•", width=24)
        self.entree_mdp.grid(row=1, column=1, padx=6, pady=6)
        self.label_mdp_info = ttk.Label(
            panneau_form, text="(laisser vide pour ne pas modifier)", font=("Segoe UI", 8)
        )
        self.label_mdp_info.grid(row=2, column=1, sticky="w", padx=6)

        ttk.Label(panneau_form, text="Rôle :").grid(row=3, column=0, sticky="e", padx=6, pady=6)
        self.var_role = tk.StringVar(value=LIBELLE_ROLE[config.ROLE_AGENT])
        combo_role = ttk.Combobox(
            panneau_form, textvariable=self.var_role, values=list(LIBELLE_ROLE.values()),
            state="readonly", width=22,
        )
        combo_role.grid(row=3, column=1, padx=6, pady=6)
        combo_role.bind("<<ComboboxSelected>>", lambda e: self._bascule_agent())

        ttk.Label(panneau_form, text="Agent associé :").grid(row=4, column=0, sticky="e", padx=6, pady=6)
        self.var_agent = tk.StringVar()
        self.combo_agent = ttk.Combobox(panneau_form, textvariable=self.var_agent, state="readonly", width=22)
        self.combo_agent.grid(row=4, column=1, padx=6, pady=6)

        self.var_actif = tk.BooleanVar(value=True)
        ttk.Checkbutton(panneau_form, text="Compte actif", variable=self.var_actif).grid(
            row=5, column=0, columnspan=2, sticky="w", padx=6, pady=6
        )

        boutons = ttk.Frame(panneau_form)
        boutons.grid(row=6, column=0, columnspan=2, pady=(10, 0))
        ttk.Button(boutons, text="Nouveau compte", command=self._nouveau).pack(side="left", padx=4)
        ttk.Button(boutons, text="Enregistrer", command=self._enregistrer).pack(side="left", padx=4)

        ttk.Button(
            panneau_form, text="Forcer le changement de mot de passe", command=self._forcer_changement
        ).grid(row=7, column=0, columnspan=2, pady=(6, 10))

        self._charger_agents()
        self._charger()
        self._bascule_agent()

    def on_show(self) -> None:
        self._charger_agents()
        self._charger()

    def _charger_agents(self) -> None:
        self._agents = services.lister_agents(actifs_seulement=True)
        self.combo_agent.configure(values=[SANS_AGENT] + [f"{a['prenom']} {a['nom']}" for a in self._agents])

    def _bascule_agent(self) -> None:
        role = ROLE_PAR_LIBELLE[self.var_role.get()]
        if role == config.ROLE_ADMIN:
            self.var_agent.set(SANS_AGENT)
            self.combo_agent.configure(state="disabled")
        else:
            self.combo_agent.configure(state="readonly")
            if self.var_agent.get() == SANS_AGENT or not self.var_agent.get():
                if self._agents:
                    self.var_agent.set(f"{self._agents[0]['prenom']} {self._agents[0]['nom']}")

    def _charger(self) -> None:
        for ligne in self.arbre.get_children():
            self.arbre.delete(ligne)
        for u in services.lister_utilisateurs():
            agent_txt = f"{u['agent_prenom']} {u['agent_nom']}" if u["agent_nom"] else "—"
            self.arbre.insert(
                "", "end", iid=str(u["id"]),
                values=(u["login"], LIBELLE_ROLE[u["role"]], agent_txt, "Oui" if u["actif"] else "Non"),
            )

    def _agent_id_selectionne(self) -> int | None:
        nom_agent = self.var_agent.get()
        if nom_agent == SANS_AGENT or not nom_agent:
            return None
        for a in self._agents:
            if f"{a['prenom']} {a['nom']}" == nom_agent:
                return a["id"]
        return None

    def _selectionner(self, _event) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        utilisateurs = {str(u["id"]): u for u in services.lister_utilisateurs()}
        u = utilisateurs.get(selection[0])
        if not u:
            return
        self._utilisateur_selectionne = u["id"]
        self.var_login.set(u["login"])
        self.entree_login.configure(state="disabled")
        self.var_mdp.set("")
        self.var_role.set(LIBELLE_ROLE[u["role"]])
        self.var_agent.set(f"{u['agent_prenom']} {u['agent_nom']}" if u["agent_nom"] else SANS_AGENT)
        self.var_actif.set(bool(u["actif"]))
        self._bascule_agent()

    def _nouveau(self) -> None:
        self._utilisateur_selectionne = None
        self.entree_login.configure(state="normal")
        self.var_login.set("")
        self.var_mdp.set("")
        self.var_role.set(LIBELLE_ROLE[config.ROLE_AGENT])
        self.var_actif.set(True)
        self._bascule_agent()

    def _enregistrer(self) -> None:
        role = ROLE_PAR_LIBELLE[self.var_role.get()]
        agent_id = self._agent_id_selectionne()
        try:
            if self._utilisateur_selectionne is None:
                if not self.var_mdp.get():
                    erreur("Utilisateur", "Un mot de passe initial est obligatoire pour un nouveau compte.")
                    return
                services.creer_utilisateur(self.var_login.get(), self.var_mdp.get(), role, agent_id)
                info("Utilisateur", "Compte créé avec succès. L'utilisateur devra changer son mot de passe à la première connexion.")
            else:
                services.modifier_utilisateur(
                    self._utilisateur_selectionne, role, agent_id, self.var_actif.get()
                )
                if self.var_mdp.get():
                    services.reinitialiser_mot_de_passe(
                        self._utilisateur_selectionne, self.var_mdp.get(), forcer_changement=True
                    )
                info("Utilisateur", "Compte modifié avec succès.")
        except services.ErreurMetier as e:
            erreur("Utilisateur", str(e))
            return
        self._nouveau()
        self._charger()

    def _forcer_changement(self) -> None:
        if self._utilisateur_selectionne is None:
            erreur("Utilisateur", "Sélectionnez d'abord un compte dans la liste.")
            return
        if not confirmer(
            "Réinitialisation",
            "Réinitialiser le mot de passe de ce compte ? Un nouveau mot de passe temporaire doit être saisi ci-contre.",
        ):
            return
        if not self.var_mdp.get():
            erreur("Utilisateur", "Saisissez le nouveau mot de passe temporaire dans le champ « Mot de passe ».")
            return
        try:
            services.reinitialiser_mot_de_passe(self._utilisateur_selectionne, self.var_mdp.get(), True)
            info("Utilisateur", "Le mot de passe a été réinitialisé. L'utilisateur devra le changer à sa prochaine connexion.")
        except services.ErreurMetier as e:
            erreur("Utilisateur", str(e))
