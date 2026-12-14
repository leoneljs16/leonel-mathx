"""Ecran Objectifs & pre-requis du cours (intro.json)."""

from app.components.texte import TextePedago
from app.screens.base import EcranBase
from app.services import content_service


class ObjectifsScreen(EcranBase):
    """Objectifs pedagogiques et pre-requis (composantes I a VI)."""

    def __init__(self, **kwargs):
        super().__init__(titre="Objectifs du cours", **kwargs)

    def entrer(self, **_):
        intro = content_service.intro()
        self.vider()

        self.ajouter(TextePedago(intro["titre"], taille=20, gras=True))
        self.ajouter(TextePedago(intro["sous_titre"], taille=14))
        self.ajouter(
            TextePedago(
                intro["edition"],
                taille=12,
                italique=True,
            )
        )

        self.ajouter(TextePedago("[b]Objectifs[/b]", taille=15))
        for objectif in intro["objectifs"]:
            self.ajouter(TextePedago("• " + objectif, taille=13))

        if intro.get("prerequis"):
            self.ajouter(TextePedago("[b]Prérequis[/b]", taille=15))
            for i, prerequis in enumerate(intro["prerequis"], start=1):
                self.ajouter(TextePedago(f"{i}. {prerequis}", taille=13))

        self.ajouter(
            TextePedago(
                f"Source : {intro['source']}",
                taille=12,
                italique=True,
            )
        )
