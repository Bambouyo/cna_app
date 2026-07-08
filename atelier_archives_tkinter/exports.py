"""
Couche export : CSV, Excel (.xlsx) et PDF.

Chaque fonction reçoit une période (date_debut, date_fin) et un chemin de
destination, recalcule les indicateurs via `services`, puis produit le
fichier demandé. Le PDF génère lui-même son graphique (matplotlib, backend
Agg) afin de rester indépendant de l'interface graphique.
"""
import csv
import os
import tempfile
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

import config
import services


def _fmt_taux(taux) -> str:
    return f"{taux:.1f} %" if taux is not None else "N/A"


def _fmt_date(d: date) -> str:
    return d.strftime(config.DATE_FMT_AFFICHAGE)


# ---------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------

def exporter_csv(chemin: str, debut: date, fin: date) -> None:
    saisies = services.lister_saisies_periode(debut, fin)
    absences = services.lister_absences_periode(debut, fin)
    indicateurs = services.calculer_indicateurs_periode(debut, fin)

    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow([f"Saisies du {_fmt_date(debut)} au {_fmt_date(fin)}"])
        writer.writerow(["Date", "Agent", "Poste", "Reçus", "Traités"])
        for s in saisies:
            writer.writerow(
                [s["date_jour"], f"{s['prenom']} {s['nom']}", s["poste_libelle"],
                 s["dossiers_recus"], s["dossiers_traites"]]
            )
        writer.writerow([])
        writer.writerow(["Absences"])
        writer.writerow(["Date", "Agent", "Motif", "Commentaire"])
        for a in absences:
            writer.writerow(
                [a["date_jour"], f"{a['prenom']} {a['nom']}", a["motif_libelle"] or "",
                 a["commentaire"] or ""]
            )
        writer.writerow([])
        writer.writerow(["Synthèse par poste"])
        writer.writerow(["Poste", "Objectif ajusté", "Réalisé", "Écart", "Taux (%)"])
        for p in indicateurs["postes"]:
            writer.writerow(
                [p["libelle"], p["objectif_ajuste"], p["realise"], p["ecart"], _fmt_taux(p["taux"])]
            )
        g = indicateurs["global"]
        writer.writerow(["GLOBAL", g["objectif_ajuste"], g["realise"], g["ecart"], _fmt_taux(g["taux"])])


# ---------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------

def _auto_largeur(ws) -> None:
    for colonne in ws.columns:
        longueur = max((len(str(c.value)) if c.value is not None else 0) for c in colonne)
        ws.column_dimensions[get_column_letter(colonne[0].column)].width = min(longueur + 3, 40)


def exporter_excel(chemin: str, debut: date, fin: date) -> None:
    saisies = services.lister_saisies_periode(debut, fin)
    absences = services.lister_absences_periode(debut, fin)
    indicateurs = services.calculer_indicateurs_periode(debut, fin)
    productivite = services.calculer_productivite_agents(debut, fin)

    df_saisies = pd.DataFrame(
        [
            {
                "Date": s["date_jour"],
                "Agent": f"{s['prenom']} {s['nom']}",
                "Poste": s["poste_libelle"],
                "Dossiers reçus": s["dossiers_recus"],
                "Dossiers traités": s["dossiers_traites"],
            }
            for s in saisies
        ]
    )
    df_absences = pd.DataFrame(
        [
            {
                "Date": a["date_jour"],
                "Agent": f"{a['prenom']} {a['nom']}",
                "Motif": a["motif_libelle"] or "",
                "Commentaire": a["commentaire"] or "",
            }
            for a in absences
        ]
    )
    df_synthese = pd.DataFrame(
        [
            {
                "Poste": p["libelle"],
                "Objectif ajusté": p["objectif_ajuste"],
                "Réalisé": p["realise"],
                "Écart": p["ecart"],
                "Taux (%)": round(p["taux"], 1) if p["taux"] is not None else None,
            }
            for p in indicateurs["postes"]
        ]
    )
    g = indicateurs["global"]
    df_synthese.loc[len(df_synthese)] = [
        "GLOBAL", g["objectif_ajuste"], g["realise"], g["ecart"],
        round(g["taux"], 1) if g["taux"] is not None else None,
    ]
    df_productivite = pd.DataFrame(
        [
            {
                "Agent": f"{p['prenom']} {p['nom']}",
                "Jours travaillés": p["jours_travailles"],
                "Total traité": p["total_traites"],
                "Moyenne / jour": round(p["moyenne_jour"], 1),
            }
            for p in productivite
        ]
    )

    with pd.ExcelWriter(chemin, engine="openpyxl") as writer:
        (df_saisies if not df_saisies.empty else pd.DataFrame(columns=[
            "Date", "Agent", "Poste", "Dossiers reçus", "Dossiers traités"])).to_excel(
            writer, sheet_name="Saisies", index=False)
        (df_absences if not df_absences.empty else pd.DataFrame(columns=[
            "Date", "Agent", "Motif", "Commentaire"])).to_excel(
            writer, sheet_name="Absences", index=False)
        df_synthese.to_excel(writer, sheet_name="Synthese", index=False)
        (df_productivite if not df_productivite.empty else pd.DataFrame(columns=[
            "Agent", "Jours travaillés", "Total traité", "Moyenne / jour"])).to_excel(
            writer, sheet_name="Productivite", index=False)

        entete_police = Font(bold=True, color="FFFFFF")
        entete_remplissage = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
        for nom_feuille in writer.sheets:
            ws = writer.sheets[nom_feuille]
            for cell in ws[1]:
                cell.font = entete_police
                cell.fill = entete_remplissage
            _auto_largeur(ws)


# ---------------------------------------------------------------------
# Graphique commun (utilisé aussi par le PDF)
# ---------------------------------------------------------------------

def generer_figure(indicateurs: dict):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))

    libelles = [p["libelle"] for p in indicateurs["postes"]]
    realises = [p["realise"] for p in indicateurs["postes"]]
    objectifs = [p["objectif_ajuste"] for p in indicateurs["postes"]]
    x = range(len(libelles))
    largeur = 0.35
    ax1.bar([i - largeur / 2 for i in x], objectifs, largeur, label="Objectif ajusté", color="#9CA3AF")
    ax1.bar([i + largeur / 2 for i in x], realises, largeur, label="Réalisé", color="#10B981")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(libelles, rotation=20, ha="right", fontsize=8)
    ax1.set_title("Réalisé vs objectif par poste")
    ax1.legend(fontsize=8)

    dates = [e["date"].strftime(config.DATE_FMT_AFFICHAGE) for e in indicateurs["evolution"]]
    realise_evol = [e["realise"] for e in indicateurs["evolution"]]
    objectif_evol = [e["objectif"] for e in indicateurs["evolution"]]
    ax2.plot(dates, realise_evol, marker="o", label="Réalisé", color="#10B981")
    ax2.plot(dates, objectif_evol, marker="o", label="Objectif ajusté", color="#9CA3AF", linestyle="--")
    ax2.set_title("Évolution quotidienne de la production")
    pas = max(1, len(dates) // 10)
    ax2.set_xticks(dates[::pas])
    ax2.set_xticklabels(dates[::pas], rotation=45, ha="right", fontsize=7)
    ax2.legend(fontsize=8)

    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------

def exporter_pdf(chemin: str, debut: date, fin: date) -> None:
    indicateurs = services.calculer_indicateurs_periode(debut, fin)

    fig = generer_figure(indicateurs)
    fichier_temp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    fichier_temp.close()
    fig.savefig(fichier_temp.name, dpi=150)
    plt.close(fig)

    try:
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("Rapport d'activité — Atelier de préparation et numérisation", styles["Title"]))
        elements.append(
            Paragraph(f"Période : du {_fmt_date(debut)} au {_fmt_date(fin)}", styles["Normal"])
        )
        elements.append(Spacer(1, 0.5 * cm))

        entetes = ["Poste", "Objectif ajusté", "Réalisé", "Écart", "Taux"]
        lignes = [entetes]
        for p in indicateurs["postes"]:
            lignes.append(
                [p["libelle"], str(p["objectif_ajuste"]), str(p["realise"]), str(p["ecart"]), _fmt_taux(p["taux"])]
            )
        g = indicateurs["global"]
        lignes.append(["GLOBAL", str(g["objectif_ajuste"]), str(g["realise"]), str(g["ecart"]), _fmt_taux(g["taux"])])

        table = Table(lignes, hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E5E7EB")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 0.6 * cm))

        elements.append(Image(fichier_temp.name, width=17 * cm, height=6.2 * cm))
        elements.append(Spacer(1, 0.6 * cm))

        elements.append(Paragraph("Absences sur la période", styles["Heading3"]))
        absences = indicateurs["absences"]
        if absences:
            lignes_abs = [["Date", "Agent", "Motif", "Commentaire"]]
            for a in absences:
                lignes_abs.append(
                    [a["date_jour"], f"{a['prenom']} {a['nom']}", a["motif_libelle"] or "", a["commentaire"] or ""]
                )
            table_abs = Table(lignes_abs, hAlign="LEFT")
            table_abs.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            elements.append(table_abs)
        else:
            elements.append(Paragraph("Aucune absence enregistrée sur la période.", styles["Normal"]))

        doc = SimpleDocTemplate(chemin, pagesize=A4, title="Rapport atelier archives")
        doc.build(elements)
    finally:
        os.unlink(fichier_temp.name)
