"""
Onglet « Tableau de bord ».

Sélection de la période (jour / semaine / mois / plage libre), calcul des
indicateurs (réalisé, objectif ajusté, écart, taux d'atteinte), tableau de
productivité par agent, graphiques matplotlib intégrés et, pour
l'administrateur uniquement, boutons d'export CSV / Excel / PDF.
"""
import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import config
import exports
import services
from ui.widgets import SaisieDate, erreur, info

LIBELLES_PERIODE = {
    "Jour": config.PERIODE_JOUR,
    "Semaine": config.PERIODE_SEMAINE,
    "Mois": config.PERIODE_MOIS,
    "Plage personnalisée": config.PERIODE_PLAGE,
}


class DashboardFrame(ttk.Frame):
    def __init__(self, parent, utilisateur: dict, app):
        super().__init__(parent, padding=10)
        self.utilisateur = utilisateur
        self.app = app
        self._indicateurs = None
        self._canvas = None

        self._construire_barre_periode()

        conteneur_synthese = ttk.Frame(self)
        conteneur_synthese.pack(fill="x", pady=(10, 4))
        self.label_global = ttk.Label(conteneur_synthese, text="", font=("Segoe UI", 10, "bold"))
        self.label_global.pack(anchor="w")

        panneau_bas = ttk.Frame(self)
        panneau_bas.pack(fill="both", expand=True)

        panneau_gauche = ttk.Frame(panneau_bas)
        panneau_gauche.pack(side="left", fill="both", expand=False, padx=(0, 8))

        ttk.Label(panneau_gauche, text="Indicateurs par poste", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        colonnes = ("poste", "objectif", "realise", "ecart", "taux")
        self.arbre_postes = ttk.Treeview(panneau_gauche, columns=colonnes, show="headings", height=6)
        for col, titre in zip(colonnes, ["Poste", "Objectif ajusté", "Réalisé", "Écart", "Taux"]):
            self.arbre_postes.heading(col, text=titre)
            self.arbre_postes.column(col, width=110, anchor="center")
        self.arbre_postes.column("poste", width=140, anchor="w")
        self.arbre_postes.pack(fill="x", pady=(2, 10))

        ttk.Label(panneau_gauche, text="Productivité moyenne par agent", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        colonnes_prod = ("agent", "jours", "total", "moyenne")
        self.arbre_prod = ttk.Treeview(panneau_gauche, columns=colonnes_prod, show="headings", height=6)
        for col, titre in zip(colonnes_prod, ["Agent", "Jours travaillés", "Total traité", "Moyenne / jour"]):
            self.arbre_prod.heading(col, text=titre)
            self.arbre_prod.column(col, width=110, anchor="center")
        self.arbre_prod.column("agent", width=150, anchor="w")
        self.arbre_prod.pack(fill="x", pady=(2, 10))

        if self.utilisateur["role"] == config.ROLE_ADMIN:
            cadre_export = ttk.LabelFrame(panneau_gauche, text="Exports")
            cadre_export.pack(fill="x", pady=(6, 0))
            ttk.Button(cadre_export, text="Export CSV", command=self._exporter_csv).pack(
                side="left", padx=4, pady=6
            )
            ttk.Button(cadre_export, text="Export Excel", command=self._exporter_excel).pack(
                side="left", padx=4, pady=6
            )
            ttk.Button(cadre_export, text="Export PDF", command=self._exporter_pdf).pack(
                side="left", padx=4, pady=6
            )

        self.panneau_graphique = ttk.Frame(panneau_bas)
        self.panneau_graphique.pack(side="left", fill="both", expand=True)

        self._actualiser()

    def on_show(self) -> None:
        self._actualiser()

    # -- Barre de sélection de période -----------------------------------

    def _construire_barre_periode(self) -> None:
        cadre = ttk.LabelFrame(self, text="Période")
        cadre.pack(fill="x")

        self.var_type_periode = tk.StringVar(value="Jour")
        combo = ttk.Combobox(
            cadre, textvariable=self.var_type_periode, values=list(LIBELLES_PERIODE.keys()),
            state="readonly", width=18,
        )
        combo.grid(row=0, column=0, padx=8, pady=8)
        combo.bind("<<ComboboxSelected>>", lambda e: self._bascule_plage())

        ttk.Label(cadre, text="Date de référence :").grid(row=0, column=1, padx=(10, 4))
        self.selecteur_ref = SaisieDate(cadre)
        self.selecteur_ref.grid(row=0, column=2)

        ttk.Label(cadre, text="Du :").grid(row=0, column=3, padx=(14, 4))
        self.selecteur_debut = SaisieDate(cadre)
        self.selecteur_debut.grid(row=0, column=4)
        ttk.Label(cadre, text="Au :").grid(row=0, column=5, padx=(10, 4))
        self.selecteur_fin = SaisieDate(cadre)
        self.selecteur_fin.grid(row=0, column=6)

        ttk.Button(cadre, text="Actualiser", command=self._actualiser).grid(row=0, column=7, padx=12)

        self._bascule_plage()

    def _bascule_plage(self) -> None:
        est_plage = LIBELLES_PERIODE[self.var_type_periode.get()] == config.PERIODE_PLAGE
        etat_plage = "normal" if est_plage else "disabled"
        etat_ref = "disabled" if est_plage else "normal"
        for enfant in self.selecteur_debut.winfo_children():
            enfant.configure(state=etat_plage)
        for enfant in self.selecteur_fin.winfo_children():
            enfant.configure(state=etat_plage)
        for enfant in self.selecteur_ref.winfo_children():
            enfant.configure(state=etat_ref)

    def _periode_courante(self) -> tuple[date, date]:
        type_periode = LIBELLES_PERIODE[self.var_type_periode.get()]
        if type_periode == config.PERIODE_PLAGE:
            return services.borne_periode(
                type_periode, date.today(), self.selecteur_debut.get_date(), self.selecteur_fin.get_date()
            )
        return services.borne_periode(type_periode, self.selecteur_ref.get_date())

    # -- Actualisation ------------------------------------------------------

    def _actualiser(self) -> None:
        try:
            debut, fin = self._periode_courante()
        except (ValueError, services.ErreurMetier) as e:
            erreur("Période invalide", str(e))
            return

        self._indicateurs = services.calculer_indicateurs_periode(debut, fin)
        productivite = services.calculer_productivite_agents(debut, fin)

        g = self._indicateurs["global"]
        taux_txt = f"{g['taux']:.1f} %" if g["taux"] is not None else "N/A (aucun objectif sur la période)"
        self.label_global.configure(
            text=(
                f"Période du {debut.strftime(config.DATE_FMT_AFFICHAGE)} au {fin.strftime(config.DATE_FMT_AFFICHAGE)}  |  "
                f"Réalisé global : {g['realise']}   Objectif ajusté : {g['objectif_ajuste']}   "
                f"Écart : {g['ecart']:+d}   Taux global : {taux_txt}"
            )
        )

        for ligne in self.arbre_postes.get_children():
            self.arbre_postes.delete(ligne)
        if not self._indicateurs["postes"]:
            self.arbre_postes.insert("", "end", values=("Aucun poste actif", "", "", "", ""))
        for p in self._indicateurs["postes"]:
            taux_txt_p = f"{p['taux']:.1f} %" if p["taux"] is not None else "N/A"
            self.arbre_postes.insert(
                "", "end",
                values=(p["libelle"], p["objectif_ajuste"], p["realise"], f"{p['ecart']:+d}", taux_txt_p),
            )

        for ligne in self.arbre_prod.get_children():
            self.arbre_prod.delete(ligne)
        if not productivite:
            self.arbre_prod.insert("", "end", values=("Aucune donnée sur la période", "", "", ""))
        for p in productivite:
            self.arbre_prod.insert(
                "", "end",
                values=(f"{p['prenom']} {p['nom']}", p["jours_travailles"], p["total_traites"],
                        f"{p['moyenne_jour']:.1f}"),
            )

        self._tracer_graphiques()

    def _tracer_graphiques(self) -> None:
        if self._canvas is not None:
            self._canvas.get_tk_widget().destroy()
        figure = exports.generer_figure(self._indicateurs)
        self._canvas = FigureCanvasTkAgg(figure, master=self.panneau_graphique)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill="both", expand=True)

    # -- Exports (administrateur) -------------------------------------------

    def _exporter_csv(self) -> None:
        chemin = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not chemin:
            return
        debut, fin = self._periode_courante()
        try:
            exports.exporter_csv(chemin, debut, fin)
            info("Export CSV", f"Export réalisé avec succès :\n{chemin}")
        except Exception as e:
            erreur("Export CSV", f"Échec de l'export : {e}")

    def _exporter_excel(self) -> None:
        chemin = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Classeur Excel", "*.xlsx")])
        if not chemin:
            return
        debut, fin = self._periode_courante()
        try:
            exports.exporter_excel(chemin, debut, fin)
            info("Export Excel", f"Export réalisé avec succès :\n{chemin}")
        except Exception as e:
            erreur("Export Excel", f"Échec de l'export : {e}")

    def _exporter_pdf(self) -> None:
        chemin = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not chemin:
            return
        debut, fin = self._periode_courante()
        try:
            exports.exporter_pdf(chemin, debut, fin)
            info("Export PDF", f"Export réalisé avec succès :\n{chemin}")
        except Exception as e:
            erreur("Export PDF", f"Échec de l'export : {e}")
