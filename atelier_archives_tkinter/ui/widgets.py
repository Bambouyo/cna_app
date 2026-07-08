"""
Composants Tkinter réutilisables : saisie de date validée, saisie
d'entier positif validée, et fonctions d'aide pour les boîtes de dialogue.
"""
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

import config


def erreur(titre: str, message: str) -> None:
    messagebox.showerror(titre, message)


def info(titre: str, message: str) -> None:
    messagebox.showinfo(titre, message)


def confirmer(titre: str, message: str) -> bool:
    return messagebox.askyesno(titre, message)


class SaisieDate(ttk.Frame):
    """Champ de saisie de date au format jj/mm/aaaa avec boutons de
    navigation et validation systématique."""

    def __init__(self, parent, valeur_initiale: date | None = None, on_change=None):
        super().__init__(parent)
        self._on_change = on_change
        self.var = tk.StringVar(value=(valeur_initiale or date.today()).strftime(config.DATE_FMT_AFFICHAGE))
        ttk.Button(self, text="◀", width=2, command=lambda: self._decaler(-1)).pack(side="left")
        self.entree = ttk.Entry(self, textvariable=self.var, width=11, justify="center")
        self.entree.pack(side="left", padx=2)
        self.entree.bind("<FocusOut>", lambda e: self._notifier())
        self.entree.bind("<Return>", lambda e: self._notifier())
        ttk.Button(self, text="▶", width=2, command=lambda: self._decaler(1)).pack(side="left")
        ttk.Button(self, text="Aujourd'hui", command=self._aujourdhui).pack(side="left", padx=(6, 0))

    def _decaler(self, delta_jours: int) -> None:
        try:
            d = self.get_date()
        except ValueError:
            d = date.today()
        d = d + timedelta(days=delta_jours)
        self.var.set(d.strftime(config.DATE_FMT_AFFICHAGE))
        self._notifier()

    def _aujourdhui(self) -> None:
        self.var.set(date.today().strftime(config.DATE_FMT_AFFICHAGE))
        self._notifier()

    def _notifier(self) -> None:
        try:
            self.get_date()
        except ValueError:
            erreur("Date invalide", "Veuillez saisir une date valide au format jj/mm/aaaa.")
            return
        if self._on_change:
            self._on_change()

    def get_date(self) -> date:
        return datetime.strptime(self.var.get().strip(), config.DATE_FMT_AFFICHAGE).date()

    def set_date(self, d: date) -> None:
        self.var.set(d.strftime(config.DATE_FMT_AFFICHAGE))


def valider_entier_positif(texte: str) -> bool:
    """Fonction de validation Tkinter (%P) : chaîne vide ou entier >= 0."""
    if texte == "":
        return True
    return texte.isdigit()


def enregistrer_validation_entier(widget: tk.Widget) -> str:
    """Enregistre la validation 'entier positif' sur le widget et retourne
    le nom de la commande Tcl (nécessaire pour `validatecommand`)."""
    return widget.register(valider_entier_positif)


def lire_entier(var: tk.StringVar, nom_champ: str) -> int:
    texte = var.get().strip()
    if texte == "":
        return 0
    if not texte.isdigit():
        raise ValueError(f"« {nom_champ} » doit être un nombre entier positif.")
    return int(texte)
