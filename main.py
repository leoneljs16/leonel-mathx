"""MATH-EduX6e — application de mathématiques 6e (Léonel MathX).

Point d'entree : construit le routeur, enregistre les ecrans et
 restaure les preferences (theme) avant d'afficher l'accueil.
"""

import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.app import App
from kivy.core.window import Window

from app.core.config import APP_TITRE, VERSION
from app.core.router import Routeur
from app.core.theme import THEME
from app.database import db


class MathEduX6eApp(App):
    """Application racine : routeur de navigation + theme global."""

    theme = THEME
    title = APP_TITRE

    def build(self):
        mode = db.pref("theme")
        if mode in ("clair", "sombre"):
            THEME.set_mode(mode)
        Window.clearcolor = THEME.fond
        THEME.bind(
            fond=lambda *_: setattr(Window, "clearcolor", THEME.fond)
        )

        from app.screens.accueil import AccueilScreen
        from app.screens.atelier_geo import AtelierGeoScreen
        from app.screens.banque import (
            BanqueExercicesScreen,
            ExerciceDetailScreen,
        )
        from app.screens.calculatrice import CalculatriceScreen
        from app.screens.chapitres import (
            ChapitreScreen,
            ChapitresScreen,
            LeconScreen,
        )
        from app.screens.espaces import (
            EnseignantLoginScreen,
            EspaceEleveScreen,
            EspaceEnseignantScreen,
        )
        from app.screens.figures import FiguresScreen
        from app.screens.jeux import JeuScreen, JeuxListScreen
        from app.screens.objectifs import ObjectifsScreen
        from app.screens.pratique import (
            PratiqueExerciceScreen,
            PratiqueScreen,
        )
        from app.screens.progression import ProgressionScreen
        from app.screens.quiz import QuizJeuScreen, QuizListScreen
        from app.screens.seance import SeanceScreen

        routeur = Routeur()
        for nom, classe in (
            ("accueil", AccueilScreen),
            ("chapitres", ChapitresScreen),
            ("chapitre", ChapitreScreen),
            ("lecon", LeconScreen),
            ("espace_eleve", EspaceEleveScreen),
            ("espace_enseignant", EnseignantLoginScreen),
            ("enseignant_menu", EspaceEnseignantScreen),
            ("progression", ProgressionScreen),
            ("objectifs", ObjectifsScreen),
            ("banque", BanqueExercicesScreen),
            ("exercice", ExerciceDetailScreen),
            ("seance", SeanceScreen),
            ("calculatrice", CalculatriceScreen),
            ("atelier_geo", AtelierGeoScreen),
            ("figures", FiguresScreen),
            ("pratique", PratiqueScreen),
            ("pratique_exercice", PratiqueExerciceScreen),
            ("quiz", QuizListScreen),
            ("quiz_jeu", QuizJeuScreen),
            ("jeux", JeuxListScreen),
            ("jeu", JeuScreen),
        ):
            routeur.enregistrer_fabrique(nom, classe)

        self.routeur = routeur
        self.version = VERSION
        routeur.naviguer("accueil")
        return routeur

    def naviguer(self, nom, **kwargs):
        """Navigue vers un ecran enregistre (voir Routeur)."""
        return self.routeur.naviguer(nom, **kwargs)

    def retour(self):
        """Retour a l'ecran precedent (bouton ← des barres)."""
        return self.routeur.revenir()

    def basculer_theme(self):
        """Bascule clair/sombre et memorise le choix."""
        THEME.basculer()
        db.set_pref("theme", THEME.mode)


if __name__ == "__main__":
    MathEduX6eApp().run()
