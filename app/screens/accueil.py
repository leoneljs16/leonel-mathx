"""Ecran d'accueil : marque, statistiques du cours, acces aux espaces."""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout

from app.components.carte import Carte
from app.components.logo import LogoMathX
from app.components.texte import TextePedago, para
from app.screens.base import EcranBase
from app.services import content_service, progression_service


class AccueilScreen(EcranBase):
    """Premier ecran : bienvenue + entrees principales + activites."""

    def __init__(self, **kwargs):
        super().__init__(titre="MATH-EduX6e", retour=False, **kwargs)
        self.barre.ajouter_action(self._bouton_theme())

    def _bouton_theme(self):
        bouton = Button(
            text="◐",
            size_hint_x=None,
            width=dp(44),
            font_size="20sp",
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
        )
        bouton.bind(
            on_release=lambda *_: App.get_running_app().basculer_theme()
        )
        return bouton

    def entrer(self, **_):
        self.vider()
        app = App.get_running_app()

        logo = LogoMathX(
            sous_titre="Comprendre, raisonner, construire et réussir"
        )
        logo.height = dp(58)
        self.ajouter(logo)

        stats = content_service.statistiques()
        self.ajouter(
            TextePedago(
                f"**{stats['chapitres']}** chapitres · "
                f"**{stats['lecons']}** leçons · "
                f"**{stats['exercices']}** exercices · "
                f"**{stats['figures']}** figures",
                taille=13,
                aligne="center",
            )
        )

        # 1 colonne sur telephone etroit (360 px) : titres et descriptions
        # restent lisibles ; 2 colonnes des que la largeur le permet.
        from kivy.core.window import Window

        colonnes = 2 if Window.width >= dp(400) else 1
        grille = GridLayout(
            cols=colonnes, size_hint_y=None, spacing=dp(10)
        )
        grille.bind(minimum_height=grille.setter("height"))
        acces = (
            ("∑", "Mes cours", "6 chapitres du programme", "chapitres"),
            ("★", "Progression", "Points, badges, statistiques", "progression"),
            ("●", "Espace élève", "Objectifs et prérequis", "espace_eleve"),
            ("✎", "Espace enseignant", "Accès protégé par mot de passe",
             "espace_enseignant"),
        )
        for icone, titre, sous, cible in acces:
            carte = Carte(icone=icone, titre=titre, sous_texte=sous,
                          hauteur=dp(104))
            carte.bind(
                on_release=lambda _btn, _app=app, _c=cible: _app.naviguer(_c)
            )
            grille.add_widget(carte)
        self.ajouter(grille)

        self.ajouter(TextePedago("**Activités récentes**", taille=14))
        activites = progression_service.activites(limit=5)
        if activites:
            for ligne in activites:
                texte = f"• {ligne['titre']}"
                if ligne["details"]:
                    texte += f" — {ligne['details']}"
                self.ajouter(TextePedago(texte, taille=13))
        else:
            self.ajouter(
                TextePedago(
                    "Aucune activité pour l'instant. "
                    "Commence par un cours ou un exercice.",
                    taille=13,
                    italique=True,
                )
            )

        self.ajouter(
            para("Léonel MathX — édition MATH-EduX6e",
                 taille=12, aligne="center")
        )
