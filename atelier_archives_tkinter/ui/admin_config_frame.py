"""
Onglet « Configuration » (administrateur) : paramétrage des postes
(libellé, objectif journalier, activation) et des motifs d'absence.
"""
import tkinter as tk
from tkinter import ttk

import config
import services
from ui.widgets import enregistrer_validation_entier, erreur, info, lire_entier

LIBELLE_TYPE = {config.TYPE_PREPARATION: "Préparation", config.TYPE_NUMERISATION: "Numérisation"}


class AdminConfigFrame(ttk.Frame):
    def __init__(self, parent, utilisateur: dict, app):
        super().__init__(parent, padding=10)
        self.utilisateur = utilisateur
        self.app = app

        try:
            services.verifier_admin(utilisateur)
        except services.ErreurDroits as e:
            ttk.Label(self, text=str(e), foreground="#B91C1C").pack(pady=20)
            return

        sous_notebook = ttk.Notebook(self)
        sous_notebook.pack(fill="both", expand=True)

        self.onglet_postes = _OngletPostes(sous_notebook)
        sous_notebook.add(self.onglet_postes, text="Postes")

        self.onglet_motifs = _OngletMotifs(sous_notebook)
        sous_notebook.add(self.onglet_motifs, text="Motifs d'absence")

    def on_show(self) -> None:
        self.onglet_postes.charger()
        self.onglet_motifs.charger()


class _OngletPostes(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self._poste_selectionne: int | None = None

        panneau = ttk.Frame(self)
        panneau.pack(fill="both", expand=True)

        panneau_liste = ttk.Frame(panneau)
        panneau_liste.pack(side="left", fill="both", expand=True, padx=(0, 10))

        colonnes = ("code", "libelle", "type", "objectif", "actif")
        self.arbre = ttk.Treeview(panneau_liste, columns=colonnes, show="headings", height=12)
        for col, titre in zip(colonnes, ["Code", "Libellé", "Type", "Objectif/jour", "Actif"]):
            self.arbre.heading(col, text=titre)
            self.arbre.column(col, width=120, anchor="w")
        self.arbre.pack(fill="both", expand=True)
        self.arbre.bind("<<TreeviewSelect>>", self._selectionner)

        panneau_form = ttk.LabelFrame(panneau, text="Poste")
        panneau_form.pack(side="left", fill="y")

        ttk.Label(panneau_form, text="Code :").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.var_code = tk.StringVar()
        self.entree_code = ttk.Entry(panneau_form, textvariable=self.var_code, width=20)
        self.entree_code.grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(panneau_form, text="Libellé :").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.var_libelle = tk.StringVar()
        ttk.Entry(panneau_form, textvariable=self.var_libelle, width=20).grid(row=1, column=1, padx=6, pady=6)

        ttk.Label(panneau_form, text="Type :").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        self.var_type = tk.StringVar(value=LIBELLE_TYPE[config.TYPE_PREPARATION])
        self.combo_type = ttk.Combobox(
            panneau_form, textvariable=self.var_type, values=list(LIBELLE_TYPE.values()),
            state="readonly", width=18,
        )
        self.combo_type.grid(row=2, column=1, padx=6, pady=6)

        ttk.Label(panneau_form, text="Objectif / jour :").grid(row=3, column=0, sticky="e", padx=6, pady=6)
        self.var_objectif = tk.StringVar()
        validation = enregistrer_validation_entier(panneau_form)
        ttk.Entry(
            panneau_form, textvariable=self.var_objectif, width=20,
            validate="key", validatecommand=(validation, "%P"),
        ).grid(row=3, column=1, padx=6, pady=6)

        self.var_actif = tk.BooleanVar(value=True)
        ttk.Checkbutton(panneau_form, text="Poste actif", variable=self.var_actif).grid(
            row=4, column=0, columnspan=2, sticky="w", padx=6, pady=6
        )

        boutons = ttk.Frame(panneau_form)
        boutons.grid(row=5, column=0, columnspan=2, pady=10)
        ttk.Button(boutons, text="Nouveau poste", command=self._nouveau).pack(side="left", padx=4)
        ttk.Button(boutons, text="Enregistrer", command=self._enregistrer).pack(side="left", padx=4)

        self.charger()

    def charger(self) -> None:
        for ligne in self.arbre.get_children():
            self.arbre.delete(ligne)
        for p in services.lister_postes():
            self.arbre.insert(
                "", "end", iid=str(p["id"]),
                values=(p["code"], p["libelle"], LIBELLE_TYPE[p["type_poste"]], p["objectif_jour"],
                        "Oui" if p["actif"] else "Non"),
            )

    def _selectionner(self, _event) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        poste = services.obtenir_poste(int(selection[0]))
        if not poste:
            return
        self._poste_selectionne = poste["id"]
        self.var_code.set(poste["code"])
        self.entree_code.configure(state="disabled")
        self.var_libelle.set(poste["libelle"])
        self.var_type.set(LIBELLE_TYPE[poste["type_poste"]])
        self.combo_type.configure(state="disabled")
        self.var_objectif.set(str(poste["objectif_jour"]))
        self.var_actif.set(bool(poste["actif"]))

    def _nouveau(self) -> None:
        self._poste_selectionne = None
        self.entree_code.configure(state="normal")
        self.combo_type.configure(state="readonly")
        self.var_code.set("")
        self.var_libelle.set("")
        self.var_type.set(LIBELLE_TYPE[config.TYPE_PREPARATION])
        self.var_objectif.set("20")
        self.var_actif.set(True)

    def _enregistrer(self) -> None:
        try:
            objectif = lire_entier(self.var_objectif, "Objectif journalier")
            if self._poste_selectionne is None:
                type_poste = config.TYPE_PREPARATION if self.var_type.get() == LIBELLE_TYPE[config.TYPE_PREPARATION] else config.TYPE_NUMERISATION
                services.creer_poste(self.var_code.get(), self.var_libelle.get(), type_poste, objectif)
                info("Poste", "Poste créé avec succès.")
            else:
                services.modifier_poste(self._poste_selectionne, self.var_libelle.get(), objectif, self.var_actif.get())
                info("Poste", "Poste modifié avec succès.")
        except (ValueError, services.ErreurMetier) as e:
            erreur("Poste", str(e))
            return
        self._nouveau()
        self.charger()


class _OngletMotifs(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self._motif_selectionne: int | None = None

        panneau = ttk.Frame(self)
        panneau.pack(fill="both", expand=True)

        panneau_liste = ttk.Frame(panneau)
        panneau_liste.pack(side="left", fill="both", expand=True, padx=(0, 10))

        colonnes = ("libelle", "actif")
        self.arbre = ttk.Treeview(panneau_liste, columns=colonnes, show="headings", height=10)
        for col, titre in zip(colonnes, ["Libellé", "Actif"]):
            self.arbre.heading(col, text=titre)
            self.arbre.column(col, width=160, anchor="w")
        self.arbre.pack(fill="both", expand=True)
        self.arbre.bind("<<TreeviewSelect>>", self._selectionner)

        panneau_form = ttk.LabelFrame(panneau, text="Motif d'absence")
        panneau_form.pack(side="left", fill="y")

        ttk.Label(panneau_form, text="Libellé :").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.var_libelle = tk.StringVar()
        ttk.Entry(panneau_form, textvariable=self.var_libelle, width=20).grid(row=0, column=1, padx=6, pady=6)

        self.var_actif = tk.BooleanVar(value=True)
        ttk.Checkbutton(panneau_form, text="Motif actif", variable=self.var_actif).grid(
            row=1, column=0, columnspan=2, sticky="w", padx=6, pady=6
        )

        boutons = ttk.Frame(panneau_form)
        boutons.grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(boutons, text="Nouveau motif", command=self._nouveau).pack(side="left", padx=4)
        ttk.Button(boutons, text="Enregistrer", command=self._enregistrer).pack(side="left", padx=4)

        self.charger()

    def charger(self) -> None:
        for ligne in self.arbre.get_children():
            self.arbre.delete(ligne)
        for m in services.lister_motifs():
            self.arbre.insert("", "end", iid=str(m["id"]), values=(m["libelle"], "Oui" if m["actif"] else "Non"))

    def _selectionner(self, _event) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        motifs = {str(m["id"]): m for m in services.lister_motifs()}
        m = motifs.get(selection[0])
        if not m:
            return
        self._motif_selectionne = m["id"]
        self.var_libelle.set(m["libelle"])
        self.var_actif.set(bool(m["actif"]))

    def _nouveau(self) -> None:
        self._motif_selectionne = None
        self.var_libelle.set("")
        self.var_actif.set(True)

    def _enregistrer(self) -> None:
        try:
            if self._motif_selectionne is None:
                services.creer_motif(self.var_libelle.get())
                info("Motif", "Motif créé avec succès.")
            else:
                services.modifier_motif(self._motif_selectionne, self.var_libelle.get(), self.var_actif.get())
                info("Motif", "Motif modifié avec succès.")
        except services.ErreurMetier as e:
            erreur("Motif", str(e))
            return
        self._nouveau()
        self.charger()
