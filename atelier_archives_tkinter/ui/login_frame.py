"""Écran de connexion et boîte de changement de mot de passe obligatoire."""
import tkinter as tk
from tkinter import ttk

import config
import services
from ui.widgets import erreur, info


class LoginFrame(ttk.Frame):
    """Formulaire de connexion affiché tant qu'aucun utilisateur n'est
    authentifié. Appelle `on_success(utilisateur)` en cas de succès."""

    def __init__(self, parent, on_success):
        super().__init__(parent, padding=30)
        self._on_success = on_success

        conteneur = ttk.Frame(self)
        conteneur.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(conteneur, text=config.APP_TITLE, font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 20)
        )

        ttk.Label(conteneur, text="Identifiant :").grid(row=1, column=0, sticky="e", pady=5, padx=5)
        self.var_login = tk.StringVar()
        entree_login = ttk.Entry(conteneur, textvariable=self.var_login, width=28)
        entree_login.grid(row=1, column=1, pady=5, padx=5)

        ttk.Label(conteneur, text="Mot de passe :").grid(row=2, column=0, sticky="e", pady=5, padx=5)
        self.var_mdp = tk.StringVar()
        entree_mdp = ttk.Entry(conteneur, textvariable=self.var_mdp, show="•", width=28)
        entree_mdp.grid(row=2, column=1, pady=5, padx=5)

        bouton = ttk.Button(conteneur, text="Se connecter", command=self._connecter)
        bouton.grid(row=3, column=0, columnspan=2, pady=(15, 0))

        entree_login.bind("<Return>", lambda e: entree_mdp.focus())
        entree_mdp.bind("<Return>", lambda e: self._connecter())
        entree_login.focus()

    def _connecter(self) -> None:
        login = self.var_login.get().strip()
        mdp = self.var_mdp.get()
        if not login or not mdp:
            erreur("Connexion", "Veuillez renseigner l'identifiant et le mot de passe.")
            return
        try:
            utilisateur = services.authentifier(login, mdp)
        except services.ErreurMetier as e:
            erreur("Connexion refusée", str(e))
            self.var_mdp.set("")
            return
        self.var_mdp.set("")
        self._on_success(utilisateur)


class ChangementMdpDialog(tk.Toplevel):
    """Boîte de dialogue modale forçant le changement de mot de passe
    (première connexion ou réinitialisation par l'administrateur)."""

    def __init__(self, parent, utilisateur: dict, obligatoire: bool, on_done):
        super().__init__(parent)
        self.title("Changement de mot de passe")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self._utilisateur = utilisateur
        self._on_done = on_done

        cadre = ttk.Frame(self, padding=20)
        cadre.pack(fill="both", expand=True)

        message = (
            "Pour des raisons de sécurité, vous devez définir un nouveau mot de passe."
            if obligatoire
            else "Modifier votre mot de passe."
        )
        ttk.Label(cadre, text=message, wraplength=320).grid(row=0, column=0, columnspan=2, pady=(0, 12))

        ttk.Label(cadre, text="Mot de passe actuel :").grid(row=1, column=0, sticky="e", pady=4)
        self.var_ancien = tk.StringVar()
        ttk.Entry(cadre, textvariable=self.var_ancien, show="•", width=26).grid(row=1, column=1, pady=4)

        ttk.Label(cadre, text="Nouveau mot de passe :").grid(row=2, column=0, sticky="e", pady=4)
        self.var_nouveau = tk.StringVar()
        ttk.Entry(cadre, textvariable=self.var_nouveau, show="•", width=26).grid(row=2, column=1, pady=4)

        ttk.Label(cadre, text="Confirmation :").grid(row=3, column=0, sticky="e", pady=4)
        self.var_confirmation = tk.StringVar()
        ttk.Entry(cadre, textvariable=self.var_confirmation, show="•", width=26).grid(row=3, column=1, pady=4)

        boutons = ttk.Frame(cadre)
        boutons.grid(row=4, column=0, columnspan=2, pady=(14, 0))
        ttk.Button(boutons, text="Valider", command=self._valider).pack(side="left", padx=4)
        if not obligatoire:
            ttk.Button(boutons, text="Annuler", command=self.destroy).pack(side="left", padx=4)

        self.protocol("WM_DELETE_WINDOW", (lambda: None) if obligatoire else self.destroy)

    def _valider(self) -> None:
        if self.var_nouveau.get() != self.var_confirmation.get():
            erreur("Changement de mot de passe", "La confirmation ne correspond pas au nouveau mot de passe.")
            return
        try:
            services.changer_son_mot_de_passe(
                self._utilisateur["id"], self.var_ancien.get(), self.var_nouveau.get()
            )
        except services.ErreurMetier as e:
            erreur("Changement de mot de passe", str(e))
            return
        info("Changement de mot de passe", "Votre mot de passe a été mis à jour.")
        self._utilisateur["doit_changer_mdp"] = 0
        self.destroy()
        self._on_done()
