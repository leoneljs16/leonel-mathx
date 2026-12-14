"""Atelier de geometrie dynamique (Phase 6) — regle, compas, rapporteur.

Un plan a deplacer (Main), une barre d'outils reellement fonctionnels :
points, segment, droite, demi-droite, cercle, angle, milieu, mediatrice,
bissectrice, parallele, perpendiculaire, gomme, grille, zoom,
annuler/retablir, effacer, enregistrement SQLite des figures (Phase 8),
export PNG.

Les constructions restent dynamiques : bouger un point reprojecte les
points dependants (milieu...) et les lignes construites suivent.
"""

import os

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from app.components.geometrie_vue import GeometrieVue
from app.components.texte import TextePedago
from app.geometry import outils as outils_geo
from app.geometry.model import Figure
from app.screens.base import BoutonSelection, EcranBase
from app.services import figures_service

# noms feminins : participe accorde (« Médiatrice créée »)
_FEMININ = {"droite", "demi_droite", "mediatrice", "bissectrice"}

_ACTIONS = (
    ("Grille", "grille"),
    ("Zoom −", "zoom_moins"),
    ("Zoom +", "zoom_plus"),
    ("Annuler", "annuler"),
    ("Rétablir", "retablir"),
    ("Effacer", "effacer"),
    ("Enregistrer", "enregistrer"),
    ("Figures", "ouvrir_figures"),
    ("Export PNG", "export"),
)


class AtelierGeoScreen(EcranBase):
    """Ecran atelier : barre d'outils + plan + statut guide."""

    def __init__(self, **kwargs):
        super().__init__(titre="Atelier géométrie", **kwargs)
        self.figure = Figure()
        self.figure_nom = None  # sauvegarde courante (None = non enregistree)
        self.outil = "main"
        self.selection = []
        self.dossier_export = None  # surchargeable (tests)

        # historique (snapshots JSON)
        self._passe = [self.figure.to_dict()]
        self._idx = 0

        # etat des gestes
        self._capture = False
        self._drag_pid = None
        self._pan = False
        self._pan_dernier = (0, 0)
        self._x0 = self._y0 = 0
        self._mouve = False
        self._pas_de_tap = False

        self.vue = GeometrieVue(
            figure=self.figure, controleur=self,
            size_hint_y=None,
            height=max(dp(300), int(Window.height * 0.5)),
        )
        self.statut = TextePedago(outils_geo.GUIDES["main"], taille=13)
        self._boutons_outils = []

        self.ajouter(self._construire_barre())
        self.ajouter(self.statut)
        self.ajouter(self.vue)
        self._mettre_boutons_a_jour()

    # ------------------------------------------------------------------
    # interface
    # ------------------------------------------------------------------
    def entrer(self, figure_nom=None, **_):
        """Charge une figure sauvegardee (navigation depuis « Figures »)."""
        if not figure_nom:
            return
        try:
            donnees = figures_service.charger(figure_nom)
        except KeyError:
            self.statut.text = "Cette figure n'existe plus."
            return
        self.figure = Figure.from_dict(donnees)
        self.figure_nom = figure_nom
        self.selection = []
        self.vue.figure = self.figure
        self.vue.selection = []
        self.vue.apercu = {}
        self._passe = [self.figure.to_dict()]
        self._idx = 0
        self.statut.text = f"Figure « {figure_nom} » chargée."

    def _construire_barre(self):
        interne = BoxLayout(
            orientation="horizontal", size_hint_x=None,
            spacing=dp(6), padding=(0, dp(2)),
        )
        interne.bind(minimum_width=interne.setter("width"))

        for cle in outils_geo.OUTILS:
            texte = outils_geo.NOMS[cle]
            largeur = max(dp(66), dp(len(texte) * 6.9 + 26))
            bouton = BoutonSelection(
                text=texte, size_hint_x=None, width=largeur,
            )
            bouton.font_size = "12sp"
            bouton.bind(on_release=lambda _b, c=cle: self.selectionner_outil(c))
            interne.add_widget(bouton)
            self._boutons_outils.append((bouton, cle))

        separateur = BoxLayout(size_hint_x=None, width=dp(10))
        interne.add_widget(separateur)

        for texte, methode in _ACTIONS:
            largeur = max(dp(70), dp(len(texte) * 6.9 + 26))
            bouton = BoutonSelection(
                text=texte, size_hint_x=None, width=largeur,
            )
            bouton.font_size = "12sp"
            bouton.bind(
                on_release=lambda _b, m=methode: getattr(self, m)()
            )
            interne.add_widget(bouton)

        barre = ScrollView(
            do_scroll_x=True, do_scroll_y=False,
            size_hint_y=None, height=dp(50), bar_width=dp(4),
        )
        barre.add_widget(interne)
        return barre

    def _mettre_boutons_a_jour(self):
        for bouton, cle in self._boutons_outils:
            bouton.selectionne = (cle == self.outil)

    def selectionner_outil(self, nom):
        self.outil = nom
        self.selection = []
        self.vue.selection = []
        self.vue.apercu = {}
        self._mettre_boutons_a_jour()
        self.statut.text = outils_geo.GUIDES.get(nom, "")

    # ------------------------------------------------------------------
    # actions de la barre
    # ------------------------------------------------------------------
    def grille(self):
        self.vue.grille = not self.vue.grille
        etat = "affichée" if self.vue.grille else "masquée"
        self.statut.text = f"Grille {etat}."

    def zoom_plus(self):
        self.vue.zoom = min(160.0, self.vue.zoom * 1.25)

    def zoom_moins(self):
        self.vue.zoom = max(6.0, self.vue.zoom * 0.8)

    def annuler(self):
        if self._idx <= 0:
            self.statut.text = "Rien à annuler."
            return
        self._idx -= 1
        self._charger_historique()
        self.statut.text = "Action annulée."

    def retablir(self):
        if self._idx >= len(self._passe) - 1:
            self.statut.text = "Rien à rétablir."
            return
        self._idx += 1
        self._charger_historique()
        self.statut.text = "Action rétablie."

    def effacer(self):
        self.figure = Figure()
        self.figure_nom = None
        self.selection = []
        self.vue.figure = self.figure
        self.vue.selection = []
        self.vue.apercu = {}
        self._pousser()
        self.statut.text = "Figure effacée."

    def enregistrer(self):
        """Sauvegarde la figure en SQLite (nom auto « Figure N »)."""
        if not self.figure.points:
            self.statut.text = "D'abord, place au moins un point."
            return
        if self.figure_nom is None:
            self.figure_nom = figures_service.nom_suivant()
        try:
            figures_service.enregistrer(
                self.figure_nom, self.figure.to_dict()
            )
        except ValueError:
            self.statut.text = "D'abord, place au moins un point."
            return
        self.statut.text = f"Figure « {self.figure_nom} » enregistrée."

    def ouvrir_figures(self):
        app = App.get_running_app()
        if app is not None:
            app.naviguer("figures")

    def export(self):
        dossier = self.dossier_export
        if not dossier:
            app = App.get_running_app()
            dossier = app.user_data_dir if app else "."
        os.makedirs(dossier, exist_ok=True)
        chemin = os.path.join(dossier, "atelier-geometrie.png")
        try:
            self.vue.export_to_png(chemin)
        except Exception:
            self.statut.text = "Export impossible sur cet appareil."
            return
        self.statut.text = "Image exportée : atelier-geometrie.png"

    # ------------------------------------------------------------------
    # historique
    # ------------------------------------------------------------------
    def _pousser(self):
        self._passe = self._passe[: self._idx + 1]
        self._passe.append(self.figure.to_dict())
        if len(self._passe) > 60:
            del self._passe[0]
        self._idx = len(self._passe) - 1

    def _charger_historique(self):
        self.figure = Figure.from_dict(self._passe[self._idx])
        self.selection = []
        self.vue.figure = self.figure
        self.vue.selection = []
        self.vue.apercu = {}

    # ------------------------------------------------------------------
    # gestes (controleur appele par GeometrieVue)
    # ------------------------------------------------------------------
    def annuler_interaction(self):
        """Appele quand un pinceau (2 doigts) commence : tout est coupe."""
        if self._drag_pid is not None and self._mouve:
            self._pousser()  # le deplacement partiel reste annulable
        self._drag_pid = None
        self._pan = False
        self._capture = False
        self._pas_de_tap = True
        self._mouve = False
        self.selection = []
        self.vue.selection = []
        self.vue.apercu = {}
        self.statut.text = outils_geo.GUIDES.get(self.outil, "")

    def touche_bas(self, vue, touch, mx, my):
        self._pas_de_tap = False
        self._capture = True
        self._x0, self._y0 = touch.x, touch.y
        self._mouve = False
        if self.outil == "main":
            pid = vue.chercher_point(mx, my)
            if pid is not None:
                self._drag_pid = pid
            else:
                self._pan = True
                self._pan_dernier = (touch.x, touch.y)
        return True

    def touche_milieu(self, vue, touch, mx, my):
        if not self._capture:
            return False
        if abs(touch.x - self._x0) > dp(10) or abs(touch.y - self._y0) > dp(10):
            self._mouve = True
        if self._drag_pid is not None:
            point = self.figure.point(self._drag_pid)
            avant = (point.x, point.y) if point else None
            self.figure.deplacer(self._drag_pid, mx, my)
            vue.redessiner()
            if point is not None:
                if avant is not None and (
                    abs(point.x - avant[0]) > 1e-9
                    or abs(point.y - avant[1]) > 1e-9
                ):
                    self._mouve = True
                self.statut.text = (
                    f"{point.nom} = ({outils_geo.fmt(point.x)} ; "
                    f"{outils_geo.fmt(point.y)})"
                )
            return True
        if self._pan:
            dx = touch.x - self._pan_dernier[0]
            dy = touch.y - self._pan_dernier[1]
            self._pan_dernier = (touch.x, touch.y)
            vue.decaler(dx, dy)
            return True
        if self.outil in outils_geo.APERCU and self.selection:
            vue.apercu = {"refs": list(self.selection), "vers": (mx, my)}
            self._maj_statut_apercu(mx, my)
        return True

    def touche_haut(self, vue, touch, mx, my):
        if not self._capture:
            return False
        self._capture = False
        if self._pas_de_tap:
            return True
        etait_drag = self._drag_pid is not None
        etait_pan = self._pan
        self._drag_pid = None
        self._pan = False
        if etait_drag:
            if self._mouve:
                self._pousser()
                self.statut.text = "Point déplacé."
            return True
        if etait_pan:
            return True
        if self._mouve:
            vue.apercu = {}
            return True
        self.taper_monde(mx, my)
        return True

    # ------------------------------------------------------------------
    # logique d'outils
    # ------------------------------------------------------------------
    def taper_monde(self, mx, my):
        """Un tap (clic) valide dans le plan, selon l'outil actif."""
        fig = self.figure
        outil = self.outil
        if outil == "gomme":
            self._gommer(mx, my)
            return
        if outil == "point":
            if self.vue.chercher_point(mx, my) is None:
                point = fig.ajouter_point(mx, my)
                self._pousser()
                self.statut.text = f"Point {point.nom} créé."
            else:
                self.statut.text = "Un point existe déjà ici."
            return
        if outil == "main":
            return
        requis = outils_geo.NB_REQUIS[outil]
        pid = self.vue.chercher_point(mx, my)
        if pid is None:
            pid = fig.ajouter_point(mx, my).id
        if pid in self.selection:
            self.statut.text = "Choisis un point différent."
            return
        self.selection.append(pid)
        self.vue.selection = list(self.selection)
        if len(self.selection) < requis:
            self.statut.text = (
                f"{outils_geo.NOMS[outil]} ({len(self.selection)}/{requis})"
                " — choisis le point suivant."
            )
            self.vue.apercu = {}
            return
        refs = list(self.selection)
        self.selection = []
        self.vue.selection = []
        self.vue.apercu = {}
        self._construire(outil, refs)

    def _construire(self, outil, refs):
        try:
            outils_geo.construire(self.figure, outil, refs)
        except (ValueError, KeyError, IndexError) as exc:
            self.statut.text = f"Construction impossible ({exc})."
            return False
        self._pousser()
        article = "créée" if outil in _FEMININ else "créé"
        self.statut.text = f"{outils_geo.NOMS[outil]} {article}."
        return True

    def _gommer(self, mx, my):
        pid = self.vue.chercher_point(mx, my)
        if pid is not None:
            nom = self.figure.point(pid).nom
            self.figure.supprimer_point(pid)
            self.selection = [p for p in self.selection if p != pid]
            self.vue.selection = list(self.selection)
            self._pousser()
            self.statut.text = f"Point {nom} supprimé."
            return
        oid = self.vue.chercher_objet(mx, my)
        if oid is not None:
            self.figure.supprimer_objet(oid)
            self._pousser()
            self.statut.text = "Objet supprimé."
            return
        self.statut.text = "Rien à supprimer ici."

    def _maj_statut_apercu(self, mx, my):
        requis = outils_geo.NB_REQUIS.get(self.outil, 0)
        base = f"{outils_geo.NOMS[self.outil]} ({len(self.selection)}/{requis})"
        mesure = outils_geo.mesure_apercu(
            self.figure, self.outil, self.selection, mx, my
        )
        if mesure:
            self.statut.text = f"{base} — {mesure}"
        else:
            self.statut.text = f"{base} — choisis le point suivant."
