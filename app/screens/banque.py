"""Banque d'exercices : filtres chapitre/niveau + consultation detaillee."""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.core.config import NIVEAUX
from app.math_renderer.native import texte_de_bloc_texte
from app.screens.base import EcranBase, FiltreSpinner
from app.services import content_service

TOUS = "Tous"
LIBELLE_TOUS_CHAPITRES = "Tous les chapitres"
LIBELLE_TOUS_NIVEAUX = "Tous les niveaux"


def _resume_exercice(exercice):
    """Premiere phrase de l'ennonced, en texte lisible (sans $ ni **)."""
    for bloc in exercice.get("enonce", []):
        if bloc.get("type") == "paragraphe":
            texte = texte_de_bloc_texte(bloc.get("texte", ""))
            texte = texte.replace("**", "").strip()
            if len(texte) > 100:
                texte = texte[:97].rstrip() + "…"
            return texte
    return exercice.get("id", "")


class BanqueExercicesScreen(EcranBase):
    """Liste filtrable des 23 exercices du cours."""

    def __init__(self, **kwargs):
        super().__init__(titre="Banque d'exercices", **kwargs)
        self.filtre_chapitre = TOUS
        self.filtre_niveau = TOUS
        self._libelles_chapitres = {}
        self._libelles_niveaux = {}

    def entrer(self, **_):
        self.vider()
        chapitres = content_service.chapitres()

        self._libelles_chapitres = {
            LIBELLE_TOUS_CHAPITRES: TOUS,
        }
        for chapitre in chapitres:
            libelle = f"{chapitre['ordre']}. {chapitre['titre']}"
            self._libelles_chapitres[libelle] = chapitre["id"]

        self._libelles_niveaux = {LIBELLE_TOUS_NIVEAUX: TOUS}
        for numero, libelle in NIVEAUX.items():
            self._libelles_niveaux[f"{numero} — {libelle}"] = numero

        filtres = BoxLayout(size_hint_y=None, height=dp(44),
                            spacing=dp(8))
        spin_chapitre = FiltreSpinner(
            text=self._libelle_pour(self._libelles_chapitres,
                                    self.filtre_chapitre,
                                    LIBELLE_TOUS_CHAPITRES),
            values=list(self._libelles_chapitres.keys()),
        )
        spin_niveau = FiltreSpinner(
            text=self._libelle_pour(self._libelles_niveaux,
                                    self.filtre_niveau,
                                    LIBELLE_TOUS_NIVEAUX),
            values=list(self._libelles_niveaux.keys()),
        )
        spin_chapitre.bind(
            on_text=lambda _s, texte: self._filtrer_chapitre(texte)
        )
        spin_niveau.bind(
            on_text=lambda _s, texte: self._filtrer_niveau(texte)
        )
        filtres.add_widget(spin_chapitre)
        filtres.add_widget(spin_niveau)
        self.ajouter(filtres)

        self._zone_liste = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(10),
        )
        self._zone_liste.bind(
            minimum_height=self._zone_liste.setter("height")
        )
        self.ajouter(self._zone_liste)
        self._remplir_liste()

    @staticmethod
    def _libelle_pour(table, valeur, defaut):
        for libelle, cle in table.items():
            if cle == valeur:
                return libelle
        return defaut

    def _filtrer_chapitre(self, libelle):
        self.filtre_chapitre = self._libelles_chapitres.get(libelle, TOUS)
        self._remplir_liste()

    def _filtrer_niveau(self, libelle):
        self.filtre_niveau = self._libelles_niveaux.get(libelle, TOUS)
        self._remplir_liste()

    def _exercices_filtres(self):
        exercices = content_service.exercices()
        if self.filtre_chapitre != TOUS:
            exercices = [
                e for e in exercices
                if self.filtre_chapitre in e.get("chapitres", [])
            ]
        if self.filtre_niveau != TOUS:
            exercices = [
                e for e in exercices if e.get("niveau") == self.filtre_niveau
            ]
        return exercices

    def _remplir_liste(self):
        if not hasattr(self, "_zone_liste"):
            return
        self._zone_liste.clear_widgets()
        app = App.get_running_app()
        exercices = self._exercices_filtres()

        self._zone_liste.add_widget(
            TextePedago(
                f"**{len(exercices)}** exercice(s)"
                + (
                    ""
                    if self.filtre_chapitre == TOUS
                    else " dans ce chapitre"
                ),
                taille=13,
            )
        )

        if not exercices:
            self._zone_liste.add_widget(
                TextePedago(
                    "Aucun exercice ne correspond à ces filtres.",
                    taille=13,
                    italique=True,
                )
            )
            return

        tous = content_service.exercices()
        for exercice in exercices:
            numero = tous.index(exercice) + 1
            chapitres = ", ".join(
                c.replace("ch", "").split("-")[-1]
                for c in exercice.get("chapitres", [])
            )
            carte = Carte(
                icone=str(numero),
                titre=f"{exercice.get('niveau_libelle', '')} · "
                      f"{exercice.get('bareme', '')}",
                sous_texte=f"{_resume_exercice(exercice)}  [{chapitres}]",
                hauteur=dp(108),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _id=exercice["id"]:
                    _app.naviguer("exercice", exercice_id=_id)
            )
            self._zone_liste.add_widget(carte)


class ExerciceDetailScreen(EcranBase):
    """Un exercice : enonce, corrigé affichable, bareme et origine."""

    def __init__(self, **kwargs):
        super().__init__(titre="Exercice", **kwargs)
        self.exercice_id = None
        self.corriges_visibles = False

    def entrer(self, exercice_id=None, **_):
        if exercice_id is None:
            exercice_id = self.exercice_id
        if exercice_id is None:
            return
        self.exercice_id = exercice_id
        self._construire()

    def _construire(self):
        from app.components.bloc_view import conteneur

        exercice = content_service.exercice(self.exercice_id)
        self.vider()
        self.definir_titre(
            f"{exercice.get('niveau_libelle', 'Exercice')}"
        )

        meta = " · ".join(
            str(x) for x in (
                exercice.get("bareme"),
                ", ".join(exercice.get("chapitres", [])),
                exercice.get("origine"),
            )
            if x
        )
        self.ajouter(TextePedago(meta, taille=12, italique=True))
        self.ajouter(TextePedago("**Énoncé**", taille=15))
        self.ajouter(conteneur(exercice.get("enonce", [])))

        bouton = self._bouton_corriges()
        self.ajouter(bouton)

        if self.corriges_visibles:
            self.ajouter(TextePedago("**Corrigé**", taille=15))
            self.ajouter(conteneur(exercice.get("corriges", [])))

    def _bouton_corriges(self):
        from app.screens.base import BoutonLarge

        texte = (
            "Masquer le corrigé" if self.corriges_visibles
            else "Afficher le corrigé"
        )
        bouton = BoutonLarge(text=texte, primaire=not self.corriges_visibles)
        bouton.bind(on_release=self._basculer_corriges)
        return bouton

    def _basculer_corriges(self, *_):
        self.corriges_visibles = not self.corriges_visibles
        self._construire()
