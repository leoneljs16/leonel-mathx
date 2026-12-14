"""Rendu des figures pedagogiques (JSON -> canvas Kivy).

Format des objets (voir app/content/figures/*.json) :
    texte, polygone, rectangle, segment, point, axe, grille, cercle
Repere source : y-haut (le calcul inverse l'axe Y pour l'ecran).
"""

import math

from kivy.graphics import Color, Ellipse, Line, Mesh, Rectangle, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import DictProperty
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

_COULEUR_DEFAUT = "#1B2430"
_COULEUR_GRILLE = "#C9D4E0"
_COULEUR_TEXTE_FIG = "#1B2430"

KV_FIGURE = """
<FigureView>:
    size_hint_y: None
"""


class FigureView(Widget):
    """Affiche une figure pedagogique, mise a l'echelle de sa largeur."""

    figure = DictProperty({})

    def __init__(self, figure=None, **kwargs):
        super().__init__(**kwargs)
        self._etiquettes = []
        self.bind(size=self._sur_taille)
        if figure:
            self.figure = figure

    def on_figure(self, *_):
        f = self.figure
        if f and self.width > 0:
            self._ajuster_hauteur()
        self._dessiner()

    def _ajuster_hauteur(self):
        f = self.figure
        if not f:
            return
        largeur = float(f.get("largeur", 400)) or 400
        hauteur = float(f.get("hauteur", 300)) or 300
        cible = self.width * hauteur / largeur
        if abs(self.height - cible) > 0.5:
            self.height = cible

    def _sur_taille(self, *_):
        self._ajuster_hauteur()
        self._dessiner()

    # ------------------------------------------------------------------
    def _dessiner(self):
        self.canvas.clear()
        for etiquette in self._etiquettes:
            if etiquette.parent is self:
                self.remove_widget(etiquette)
        self._etiquettes = []

        w, h = self.size
        f = self.figure
        if not f or w <= 1 or h <= 1:
            return

        L = float(f.get("largeur", 400)) or 400
        H = float(f.get("hauteur", 300)) or 300
        ech = min(w / L, h / H)
        ox = (w - L * ech) / 2
        oy = (h - H * ech) / 2

        def pt(p):
            """Point donnees -> coordonnees ecran (repere y-haut inverse)."""
            return (ox + float(p[0]) * ech, oy + (H - float(p[1])) * ech)

        with self.canvas:
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=self.pos, size=self.size,
                             radius=[dp(10), dp(10), dp(10), dp(10)])
            Color(*get_color_from_hex("#DCE3EC"))
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height,
                                    dp(10)),
                 width=1)

            for objet in f.get("objets", []):
                self._dessiner_objet(objet, pt, ech)

        titre = f.get("titre")
        if titre:
            self._etiquette(titre, (self.x + dp(10), self.y + h - dp(16)),
                            "gauche", taille=11, couleur="#5A6B7B")

        for etiquette in self._etiquettes:
            self.add_widget(etiquette)

    # ------------------------------------------------------------------
    def _dessiner_objet(self, obj, pt, ech):
        type_ = obj.get("type")
        methode = getattr(self, "_obj_" + type_, None)
        if methode:
            methode(obj, pt, ech)

    def _couleur(self, obj, defaut=_COULEUR_DEFAUT):
        return get_color_from_hex(obj.get("couleur", defaut))

    def _remplissage(self, obj):
        """Couleur de fond d'une forme remplie, ou None."""
        remplissage = obj.get("remplissage")
        if not remplissage:
            return None
        if remplissage is True:
            rgba = list(self._couleur(obj))
            rgba[3] = min(rgba[3], 1.0)
            return tuple(rgba)
        return get_color_from_hex(remplissage)

    def _remplir_polygone(self, points):
        """Remplit un polygone convexe (triangle fan)."""
        if len(points) < 3:
            return
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        vertices = [cx, cy, 0.0]
        for x, y in points:
            vertices.extend([x, y, 0.0])
        indices = list(range(len(points) + 1))
        Mesh(vertices=vertices, indices=indices, mode="triangle_fan")

    def _tete_fleche(self, depart, arrivee, couleur, largeur=2):
        """Dessine une fleche a l'extremite ``arrivee``."""
        dx = arrivee[0] - depart[0]
        dy = arrivee[1] - depart[1]
        norme = math.hypot(dx, dy)
        if norme < 1e-6:
            return
        ux, uy = dx / norme, dy / norme
        taille = dp(8)
        for angle in (155, -155):
            a = math.radians(angle)
            rx = ux * math.cos(a) - uy * math.sin(a)
            ry = ux * math.sin(a) + uy * math.cos(a)
            Line(points=[arrivee, (arrivee[0] + rx * taille,
                                   arrivee[1] + ry * taille)],
                 width=largeur)

    # -- objets --------------------------------------------------------
    def _obj_grille(self, obj, pt, ech):
        couleur = get_color_from_hex(obj.get("couleur", _COULEUR_GRILLE))
        (x0, y0), (x1, y1) = pt(obj["de"]), pt(obj["a"])
        pas_x = float(obj.get("pas_x") or 0)
        pas_y = float(obj.get("pas_y") or 0)
        with self.canvas:
            Color(*couleur)
            if pas_x > 0:
                donnees_x0 = float(obj["de"][0])
                donnees_x1 = float(obj["a"][0])
                v = donnees_x0
                while v <= donnees_x1 + 1e-9:
                    xs = pt((v, 0))[0]
                    Line(points=[(xs, y0), (xs, y1)], width=1)
                    v += pas_x
            if pas_y > 0:
                donnees_y0 = float(obj["de"][1])
                donnees_y1 = float(obj["a"][1])
                v = donnees_y0
                while v <= donnees_y1 + 1e-9:
                    ys = pt((0, v))[1]
                    Line(points=[(x0, ys), (x1, ys)], width=1)
                    v += pas_y

    def _obj_axe(self, obj, pt, ech):
        couleur = self._couleur(obj, "#333333")
        a, b = pt(obj["de"]), pt(obj["a"])
        with self.canvas:
            Color(*couleur)
            Line(points=[a, b], width=2)
            if obj.get("fleche", True):
                self._tete_fleche(a, b, couleur)
        self._legende(obj, milieu=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))

    def _obj_segment(self, obj, pt, ech):
        couleur = self._couleur(obj)
        a, b = pt(obj["de"]), pt(obj["a"])
        kwargs = {"width": 2, "color": couleur}
        if obj.get("style") == "pointille":
            kwargs["dash_length"] = dp(6)
            kwargs["dash_offset"] = dp(4)
        with self.canvas:
            Color(*couleur)
            Line(points=[a, b], **kwargs)
            fleche = obj.get("fleche")
            if fleche in (True, "fin", "double"):
                self._tete_fleche(a, b, couleur)
            if fleche == "double":
                self._tete_fleche(b, a, couleur)
        self._legende(obj, milieu=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))

    def _obj_rectangle(self, obj, pt, ech):
        (x1, y1), (x2, y2) = pt(obj["de"]), pt(obj["a"])
        pos = (min(x1, x2), min(y1, y2))
        size = (abs(x2 - x1), abs(y2 - y1))
        couleur = self._couleur(obj)
        fond = self._remplissage(obj)
        with self.canvas:
            if fond:
                Color(*fond)
                Rectangle(pos=pos, size=size)
            Color(*couleur)
            Line(points=[pos, (pos[0] + size[0], pos[1]),
                         (pos[0] + size[0], pos[1] + size[1]),
                         (pos[0], pos[1] + size[1]), pos],
                 width=2)

    def _obj_polygone(self, obj, pt, ech):
        points = [pt(s) for s in obj["sommets"]]
        couleur = self._couleur(obj)
        fond = self._remplissage(obj)
        with self.canvas:
            if fond:
                Color(*fond)
                self._remplir_polygone(points)
            Color(*couleur)
            Line(points=points + [points[0]], width=2)
        noms = obj.get("noms") or []
        positions = obj.get("pos_noms") or []
        for i, nom in enumerate(noms):
            if i >= len(points):
                break
            pos = positions[i] if i < len(positions) else "haut-droite"
            self._etiquette_point(nom, points[i], pos)

    def _obj_cercle(self, obj, pt, ech):
        centre = pt(obj["centre"])
        rayon = float(obj.get("rayon", 10)) * ech
        couleur = self._couleur(obj)
        fond = self._remplissage(obj)
        with self.canvas:
            if fond:
                Color(*fond)
                Ellipse(pos=(centre[0] - rayon, centre[1] - rayon),
                        size=(2 * rayon, 2 * rayon))
            Color(*couleur)
            Line(circle=(centre[0], centre[1], rayon), width=2)

    def _obj_point(self, obj, pt, ech):
        x, y = pt(obj["at"])
        rayon = float(obj.get("rayon", 4))
        couleur = self._couleur(obj, "#000000")
        with self.canvas:
            Color(*couleur)
            Ellipse(pos=(x - rayon, y - rayon),
                    size=(2 * rayon, 2 * rayon))
        if obj.get("nom"):
            self._etiquette_point(obj["nom"], (x, y),
                                  obj.get("pos_nom", "bas-droite"))

    def _obj_texte(self, obj, pt, ech):
        x, y = pt(obj["at"])
        couleur = obj.get("couleur", _COULEUR_TEXTE_FIG)
        self._etiquette(
            obj.get("texte", ""), (x, y),
            obj.get("align", "centre"),
            taille=11 if obj.get("petit") else 13,
            gras=obj.get("gras", False),
            couleur=couleur,
        )

    # -- etiquettes ----------------------------------------------------
    def _etiquette(self, texte, position, align="centre", taille=13,
                   gras=False, couleur=_COULEUR_TEXTE_FIG):
        """Ajoute un label repositionne des que sa texture est prete."""
        etiquette = Label(
            text=str(texte),
            markup=True,
            font_size=f"{taille}sp",
            bold=bool(gras),
            color=get_color_from_hex(couleur) if isinstance(couleur, str)
            else couleur,
            size_hint=(None, None),
        )

        def placer(*_):
            tx, ty = etiquette.texture_size
            x, y = position
            if align == "gauche":
                px = x
            elif align == "droite":
                px = x - tx
            else:
                px = x - tx / 2
            etiquette.pos = (px, y - ty / 2)

        etiquette.bind(texture_size=placer)
        placer()
        self._etiquettes.append(etiquette)
        return etiquette

    def _etiquette_point(self, nom, centre, pos):
        """Etiquette de sommet/point : position relative (haut/bas/gauche...)."""
        etiquette = Label(
            text=f"[b]{nom}[/b]",
            markup=True,
            font_size=sp(13),
            color=get_color_from_hex(_COULEUR_TEXTE_FIG),
            size_hint=(None, None),
        )
        decalage = dp(6)

        def placer(*_):
            tx, ty = etiquette.texture_size
            x, y = centre
            if pos == "bas-gauche":
                px, py = x - tx - decalage, y - ty - decalage
            elif pos == "bas-droite":
                px, py = x + decalage, y - ty - decalage
            elif pos == "haut-gauche":
                px, py = x - tx - decalage, y + decalage
            elif pos == "haut-droite":
                px, py = x + decalage, y + decalage
            elif pos == "bas":
                px, py = x - tx / 2, y - ty - decalage
            elif pos == "haut":
                px, py = x - tx / 2, y + decalage
            elif pos == "gauche":
                px, py = x - tx - decalage, y - ty / 2
            else:  # droite
                px, py = x + decalage, y - ty / 2
            etiquette.pos = (px, py)

        etiquette.bind(texture_size=placer)
        placer()
        self._etiquettes.append(etiquette)

    def _legende(self, obj, milieu):
        texte = obj.get("legende")
        if not texte:
            return
        pos = obj.get("pos_legende", "haut")
        etiquette = Label(
            text=str(texte),
            font_size=sp(11),
            italic=True,
            color=get_color_from_hex("#5A6B7B"),
            size_hint=(None, None),
        )

        def placer(*_):
            tx, ty = etiquette.texture_size
            x, y = milieu
            if pos == "bas":
                etiquette.pos = (x - tx / 2, y - ty - dp(6))
            elif pos == "droite":
                etiquette.pos = (x + dp(8), y - ty / 2)
            else:
                etiquette.pos = (x - tx / 2, y + dp(6))

        etiquette.bind(texture_size=placer)
        placer()
        self._etiquettes.append(etiquette)


Builder.load_string(KV_FIGURE)
