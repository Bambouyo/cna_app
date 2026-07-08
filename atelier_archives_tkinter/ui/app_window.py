"""
Fenêtre principale de l'application.

Affiche l'écran de connexion, puis construit la barre de menus et les
onglets accessibles selon le rôle de l'utilisateur connecté :
- Agent/Opérateur : Saisie quotidienne, Tableau de bord (consultation).
- Administrateur : en plus, Absences, Agents, Utilisateurs, Configuration.
"""
import tkinter as tk
from tkinter import ttk

import config
from ui.login_frame import ChangementMdpDialog, LoginFrame
from ui.widgets import confirmer, info
from ui.saisie_frame import SaisieFrame
from ui.absences_frame import AbsencesFrame
from ui.dashboard_frame import DashboardFrame
from ui.admin_agents_frame import AdminAgentsFrame
from ui.admin_utilisateurs_frame import AdminUtilisateursFrame
from ui.admin_config_frame import AdminConfigFrame


class ApplicationAtelier(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(config.APP_TITLE)
        self.geometry("1150x720")
        self.minsize(950, 600)

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        self.utilisateur: dict | None = None
        self._notebook: ttk.Notebook | None = None
        self._conteneur = ttk.Frame(self)
        self._conteneur.pack(fill="both", expand=True)

        self._afficher_login()

    # -- Connexion / déconnexion ---------------------------------------

    def _afficher_login(self) -> None:
        for widget in self._conteneur.winfo_children():
            widget.destroy()
        self.config(menu=tk.Menu(self))
        self._notebook = None
        LoginFrame(self._conteneur, on_success=self._apres_connexion).pack(fill="both", expand=True)

    def _apres_connexion(self, utilisateur: dict) -> None:
        self.utilisateur = utilisateur
        if utilisateur.get("doit_changer_mdp"):
            ChangementMdpDialog(
                self, utilisateur, obligatoire=True, on_done=self._construire_interface
            )
        else:
            self._construire_interface()

    def _deconnecter(self) -> None:
        if confirmer("Déconnexion", "Voulez-vous vraiment vous déconnecter ?"):
            self.utilisateur = None
            self._afficher_login()

    # -- Construction de l'interface principale -------------------------

    def _construire_interface(self) -> None:
        for widget in self._conteneur.winfo_children():
            widget.destroy()

        self._construire_menu()

        self._notebook = ttk.Notebook(self._conteneur)
        self._notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self._notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        est_admin = self.utilisateur["role"] == config.ROLE_ADMIN

        onglet_saisie = SaisieFrame(self._notebook, self.utilisateur, self)
        self._notebook.add(onglet_saisie, text="Saisie quotidienne")

        if est_admin:
            onglet_absences = AbsencesFrame(self._notebook, self.utilisateur, self)
            self._notebook.add(onglet_absences, text="Absences")

        onglet_dashboard = DashboardFrame(self._notebook, self.utilisateur, self)
        self._notebook.add(onglet_dashboard, text="Tableau de bord")

        if est_admin:
            onglet_agents = AdminAgentsFrame(self._notebook, self.utilisateur, self)
            self._notebook.add(onglet_agents, text="Agents")

            onglet_utilisateurs = AdminUtilisateursFrame(self._notebook, self.utilisateur, self)
            self._notebook.add(onglet_utilisateurs, text="Utilisateurs")

            onglet_config = AdminConfigFrame(self._notebook, self.utilisateur, self)
            self._notebook.add(onglet_config, text="Configuration")

        barre_statut = ttk.Label(
            self._conteneur,
            text=f"Connecté(e) : {self.utilisateur['login']} "
                 f"({'Administrateur' if est_admin else 'Agent / Opérateur'})",
            anchor="w",
            relief="sunken",
        )
        barre_statut.pack(fill="x", side="bottom")

    def _construire_menu(self) -> None:
        menu = tk.Menu(self)
        menu_fichier = tk.Menu(menu, tearoff=0)
        menu_fichier.add_command(label="Changer mon mot de passe", command=self._ouvrir_changement_mdp)
        menu_fichier.add_separator()
        menu_fichier.add_command(label="Se déconnecter", command=self._deconnecter)
        menu_fichier.add_command(label="Quitter", command=self._quitter)
        menu.add_cascade(label="Fichier", menu=menu_fichier)
        self.config(menu=menu)

    def _ouvrir_changement_mdp(self) -> None:
        ChangementMdpDialog(self, self.utilisateur, obligatoire=False, on_done=lambda: None)

    def _quitter(self) -> None:
        if confirmer("Quitter", "Voulez-vous vraiment quitter l'application ?"):
            self.destroy()

    def _on_tab_changed(self, _event) -> None:
        if not self._notebook:
            return
        onglet_courant = self._notebook.nametowidget(self._notebook.select())
        if hasattr(onglet_courant, "on_show"):
            onglet_courant.on_show()
