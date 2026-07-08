"""
Point d'entrée de l'application « Atelier de préparation et de
numérisation ». Initialise la base SQLite (création du schéma et des
données de référence au premier lancement) puis démarre l'interface
Tkinter.

Lancement :
    python main.py
"""
import sys
from pathlib import Path

# Garantit que le dossier du projet est bien dans sys.path, quel que soit
# le répertoire courant depuis lequel le script est lancé.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from database import initialiser_base
from ui.app_window import ApplicationAtelier


def main() -> None:
    initialiser_base()
    application = ApplicationAtelier()
    application.mainloop()


if __name__ == "__main__":
    main()
