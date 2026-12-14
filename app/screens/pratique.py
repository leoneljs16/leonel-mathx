"""Espace eleve : exercices corriges avec auto-evaluation vers la progression."""

import re

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.core.theme import THEME
from app.screens.base import EcranBase, FiltreSpinner
from app.screens.banque import ExerciceDetailScreen, _resume_exercice
from app.services import content_service, progression_service

KV_PRATIQUE = """
<BoutonEval>:
    size_hint_y: None
    height: dp(50)
    background_normal: ""
    background_down: ""
    background_color: app.theme.succes if self.reussi else app.theme.surface
    color: (1, 1, 1, 1) if self.reussi else app.theme.texte
    font_size: "15sp"
    bold: True
"""

TOUS = "Tous"
LIBELLE_TOUS_CHAPITRES = "Tous les chapitres"
ETATS_FILTRES = (
    ("Tous les états", TOUS),
    ("Nouveaux", "nouveau"),
    ("En cours (tentés)", "tente"),
    ("Réussis", "reussi"),
)

LIBELLES_ETATS = {
    "reussi": "✓ Réussi",
    "tente": "Tenté — pas encore réussi",
    None: "Jamais tenté",
}


class BoutonEval(Button):
    """Bouton d'auto-evaluation : reussi (vert) ou a revoir."""

    reussi = BooleanProperty(False)


class PratiqueScreen(EcranBase):
    """Liste des 23 exercices avec etat et filtres (chapitre, etat)."""

    def __init__(self, **kwargs):
        super().__init__(titre="M'exercer", **kwargs)
        self.filtre_chapitre = TOUS
        self.filtre_etat = TOUS
        self._libelles_chapitres = {}

    def entrer(self, **_):
        self.vider()
        chapitres = content_service.chapitres()
        self._libelles_chapitres = {LIBELLE_TOUS_CHAPITRES: TOUS}
        for chapitre in chapitres:
            libelle = f"{chapitre['ordre']}. {chapitre['titre']}"
            self._libelles_chapitres[libelle] = chapitre["id"]

        filtres = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        spin_chapitre = FiltreSpinner(
            text=LIBELLE_TOUS_CHAPITRES
            if self.filtre_chapitre == TOUS
            else next(
                lib for lib, cle in self._libelles_chapitres.items()
                if cle == self.filtre_chapitre
            ),
            values=list(self._libelles_chapitres.keys()),
        )
        spin_etat = FiltreSpinner(
            text=next(
                lib for lib, cle in ETATS_FILTRES if cle == self.filtre_etat
            ),
            values=[lib for lib, _cle in ETATS_FILTRES],
        )
        spin_chapitre.bind(
            on_text=lambda _s, texte: self._filtrer_chapitre(texte)
        )
        spin_etat.bind(
            on_text=lambda _s, texte: self._filtrer_etat(texte)
        )
        filtres.add_widget(spin_chapitre)
        filtres.add_widget(spin_etat)
        self.ajouter(filtres)

        self._zone = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(10),
        )
        self._zone.bind(minimum_height=self._zone.setter("height"))
        self.ajouter(self._zone)
        self._remplir()

    def _filtrer_chapitre(self, libelle):
        self.filtre_chapitre = self._libelles_chapitres.get(libelle, TOUS)
        self._remplir()

    def _filtrer_etat(self, libelle):
        for lib, cle in ETATS_FILTRES:
            if lib == libelle:
                self.filtre_etat = cle
        self._remplir()

    def _exercices_filtres(self):
        etats = progression_service.etats_exercices()
        exercices = [
            e for e in content_service.exercices()
            if self.filtre_chapitre == TOUS
            or self.filtre_chapitre in e.get("chapitres", [])
        ]
        if self.filtre_etat != TOUS:
            if self.filtre_etat == "nouveau":
                exercices = [
                    e for e in exercices
                    if e["id"] not in etats
                ]
            else:
                exercices = [
                    e for e in exercices
                    if etats.get(e["id"]) == self.filtre_etat
                ]
        return exercices, etats

    def _remplir(self):
        if not hasattr(self, "_zone"):
            return
        self._zone.clear_widgets()
        exercices, etats = self._exercices_filtres()

        self._zone.add_widget(
            TextePedago(
                f"**{len(exercices)}** exercice(s)"
                " — chaque réussite rapporte des points.",
                taille=13,
            )
        )
        if not exercices:
            self._zone.add_widget(
                TextePedago(
                    "Aucun exercice ne correspond à ces filtres.",
                    taille=13,
                    italique=True,
                )
            )
            return

        from kivy.app import App

        app = App.get_running_app()
        tous = content_service.exercices()
        for exercice in exercices:
            numero = tous.index(exercice) + 1
            etat = etats.get(exercice["id"])
            if etat == "reussi":
                icone = "✓"
            elif etat == "tente":
                icone = "…"
            else:
                icone = str(numero)
            carte = Carte(
                icone=icone,
                titre=f"{exercice['niveau_libelle']} · "
                      f"{exercice['bareme']}",
                sous_texte=_resume_exercice(exercice),
                hauteur=dp(104),
            )
            if etat == "reussi":
                carte.accent = THEME.succes
            elif etat == "tente":
                carte.accent = THEME.accent2
            carte.bind(
                on_release=lambda _btn, _app=app, _id=exercice["id"]:
                    _app.naviguer("pratique_exercice", exercice_id=_id)
            )
            self._zone.add_widget(carte)


class PratiqueExerciceScreen(ExerciceDetailScreen):
    """Exercice en mode eleve : etat + auto-evaluation -> progression."""

    def _construire(self):
        super()._construire()
        exercice = content_service.exercice(self.exercice_id)
        etat = progression_service.etats_exercices().get(exercice["id"])

        couleur = {
            "reussi": THEME.succes,
            "tente": THEME.accent2,
            None: None,
        }[etat]
        self.ajouter(
            TextePedago(
                LIBELLES_ETATS[etat],
                taille=14,
                couleur_speciale=couleur,
            )
        )

        boutons = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        reussi = BoutonEval(text="J'ai réussi", reussi=True)
        reussi.bind(on_release=lambda *_: self._evaluer(True))
        a_revoir = BoutonEval(text="Pas encore", reussi=False)
        a_revoir.bind(on_release=lambda *_: self._evaluer(False))
        boutons.add_widget(reussi)
        boutons.add_widget(a_revoir)
        self.ajouter(boutons)

        self._status_eval = TextePedago("", taille=13)
        self.ajouter(self._status_eval)
        if getattr(self, "_dernier_message", ""):
            self._status_eval.text = self._dernier_message

    def _evaluer(self, reussi):
        exercice = content_service.exercice(self.exercice_id)
        points = re.match(r"(\d+)", exercice.get("bareme", "1"))
        points = int(points.group(1)) if points else 1
        resultat = progression_service.evaluer_exercice(
            exercice["id"], reussi, points
        )

        if resultat["points"]:
            message = (
                f"+{resultat['points']} points ! "
                f"Total : {resultat['total']}"
            )
        elif reussi:
            message = (
                f"Déjà réussi — tentative enregistrée "
                f"(total : {resultat['total']})"
            )
        else:
            message = (
                f"Tentative enregistrée (total : {resultat['total']}) — "
                "relis le corrigé, puis retente."
            )
        badge = resultat.get("badge")
        if badge:
            message += f"  — Badge « {badge['nom']} » débloqué !"
        self._dernier_message = message
        self._construire()


Builder.load_string(KV_PRATIQUE)
