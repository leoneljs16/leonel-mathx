"""Mes figures : liste des sauvegardes de l'atelier (SQLite local).

Chaque rangée = une carte (nom, compteur, date) + un bouton
« Supprimer » ; toucher la carte rouvre la figure dans l'atelier.
"""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.screens.base import BoutonLarge, EcranBase
from app.services import figures_service, progression_service


class FiguresScreen(EcranBase):
    """Figures enregistrees : charger ou supprimer."""

    def __init__(self, **kwargs):
        super().__init__(titre="Mes figures", **kwargs)

    def entrer(self, **_):
        self.vider()
        figures = figures_service.lister()
        if not figures:
            self.ajouter(
                TextePedago(
                    "Aucune figure enregistrée pour l'instant. "
                    "Dessine dans l'atelier, puis touche « Enregistrer » "
                    "dans la barre d'outils.",
                    taille=14,
                )
            )
            return
        self.ajouter(
            TextePedago(
                f"**{len(figures)}** figure(s) sauvegardée(s) sur cet "
                "appareil. Touche une figure pour la rouvrir dans "
                "l'atelier.",
                taille=14,
            )
        )
        app = App.get_running_app()
        for fig in figures:
            rang = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(92),
                spacing=dp(8),
            )
            carte = Carte(
                icone="△",
                titre=fig["nom"],
                sous_texte=(
                    f"{fig['points']} point(s), {fig['objets']} objet(s)"
                    f" · {progression_service.date_fr(fig['ts'])}"
                ),
                hauteur=dp(92),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _n=fig["nom"]:
                    _app.naviguer("atelier_geo", figure_nom=_n)
            )
            supprimer = BoutonLarge(text="Supprimer", primaire=False)
            supprimer.height = dp(92)
            supprimer.width = dp(110)
            supprimer.size_hint_x = None
            supprimer.bind(
                on_release=lambda _btn, _n=fig["nom"]: self._supprimer(_n)
            )
            rang.add_widget(carte)
            rang.add_widget(supprimer)
            self.ajouter(rang)

    def _supprimer(self, nom):
        figures_service.supprimer(nom)
        self.entrer()
