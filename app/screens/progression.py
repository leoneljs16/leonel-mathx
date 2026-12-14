"""Ecran de progression : statistiques, badges, activites."""

from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.utils import escape_markup

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.screens.base import EcranBase
from app.services import progression_service


class ProgressionScreen(EcranBase):
    """Bilan du travail de l'eleve (donnees locales SQLite)."""

    def __init__(self, **kwargs):
        super().__init__(titre="Progression", **kwargs)

    def entrer(self, **_):
        self.vider()
        stats = progression_service.statistiques()

        # Statistiques chiffrées
        grille = GridLayout(cols=3, size_hint_y=None, spacing=dp(10))
        grille.bind(minimum_height=grille.setter("height"))
        cases = (
            (str(stats["exercices"]), "tentés"),
            (str(stats["reussis"]), "réussis"),
            (f"{stats['taux']}%", "réussite"),
            (str(stats["points"]), "points"),
            (str(stats["chapitres_maitrises"]), "chapitres\nmaîtrisés"),
            (f"{len(stats['badges'])}/{len(stats['badges']) + len(stats['badges_a_venir'])}",
             "badges"),
        )
        for valeur, libelle in cases:
            grille.add_widget(
                Carte(
                    icone="",
                    titre=valeur,
                    sous_texte=libelle,
                    hauteur=dp(92),
                )
            )
        self.ajouter(grille)

        if stats["exercices"] == 0:
            self.ajouter(
                TextePedago(
                    "Aucun exercice tenté pour l'instant. "
                    "Choisis un chapitre dans « Mes cours » pour commencer.",
                    taille=13,
                    italique=True,
                )
            )

        # Badges
        self.ajouter(TextePedago("**Badges**", taille=15))
        if stats["badges"]:
            for badge in stats["badges"]:
                ligne = TextePedago("", taille=13)
                ligne.text = (
                    "[color=#00A86B]✓[/color] "
                    f"**{escape_markup(badge['nom'])}** — "
                    f"{escape_markup(badge['description'])}"
                )
                self.ajouter(ligne)
        else:
            self.ajouter(
                TextePedago(
                    "Aucun badge encore — le premier t'attend dès "
                    "10 points.",
                    taille=13,
                    italique=True,
                )
            )
        for badge in stats["badges_a_venir"][:3]:
            self.ajouter(
                TextePedago(
                    f"○ {badge['nom']} — dès {badge['points']} points",
                    taille=13,
                )
            )

        # Activites recentes
        self.ajouter(TextePedago("**Activités récentes**", taille=15))
        activites = progression_service.activites(limit=8)
        if activites:
            for ligne in activites:
                texte = f"• {ligne['titre']}"
                if ligne["details"]:
                    texte += f" — {ligne['details']}"
                texte += f"  ({progression_service.date_fr(ligne['ts'])})"
                self.ajouter(TextePedago(texte, taille=13))
        else:
            self.ajouter(
                TextePedago(
                    "Les activités apparaîtront ici au fil de ton travail.",
                    taille=13,
                    italique=True,
                )
            )
