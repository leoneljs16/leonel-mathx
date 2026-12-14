"""Vue canvas de l'atelier geometrique (Phase 6).

Repere monde : unites mathematiques, y vers le haut, centre + zoom
(pixels par unite) configurables. Le rendu tient entierement dans le
canvas du widget (textes via ``CoreLabel`` + ``Rectangle``) : le
``export_to_png`` de Kivy capture ainsi grille, objets, points et
etiquettes.

Touches : glisser un point / panser le fond (outil Main), pincer pour
zoomer. Les gestes sont delegues au controleur (l'ecran) qui decide
drag / pan / tap / apercu de construction.
"""

import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import (
    BooleanProperty,
    DictProperty,
    ListProperty,
    NumericProperty,
    ObjectProperty,
)
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

from app.geometry.contraintes import elements_ligne, mesure_angle
from app.geometry.model import (
    Angle,
    Cercle,
    DemiDroite,
    Droite,
    LigneConstruite,
    Polygone,
    Segment,
)

_COULEUR_FOND = get_color_from_hex("#FFFFFF")
_COULEUR_BORD = get_color_from_hex("#DCE3EC")
_COULEUR_ENCRE = get_color_from_hex("#1B2430")
_COULEUR_GRILLE = get_color_from_hex("#E3EAF2")
_COULEUR_AXE = get_color_from_hex("#9AA8B6")
_COULEUR_ACCENT = get_color_from_hex("#1B6DE0")
_COULEUR_ORANGE = get_color_from_hex("#FF8C1A")
_COULEUR_MESURE = get_color_from_hex("#B45309")

_SEUIL_POINT = dp(14)  # zone de capture d'un point
_SEUIL_OBJET = dp(10)  # zone de capture d'un objet
_RAYON_POINT = dp(4.5)
_RAYON_ANGLE = dp(18)  # rayon de l'arc du rapporteur

_PAS_GRILLE = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)

KV_GEOMETRIE = """
<GeometrieVue>:
    size_hint_y: None
"""


class GeometrieVue(Widget):
    """Surface de dessin geometrique + reconnaissance des gestes."""

    figure = ObjectProperty(None, allownone=True)
    grille = BooleanProperty(True)
    selection = ListProperty([])
    apercu = DictProperty({})
    zoom = NumericProperty(28.0)
    centre = ListProperty([0.0, 0.0])
    controleur = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._touches = {}
        self._pinch = None
        self._bornes = None  # rectangle visible en coordonnees monde
        self.bind(
            figure=self.redessiner,
            grille=self.redessiner,
            selection=self.redessiner,
            apercu=self.redessiner,
            zoom=self.redessiner,
            centre=self.redessiner,
            size=self.redessiner,
            pos=self.redessiner,
        )

    # ------------------------------------------------------------------
    # coordonnees
    # ------------------------------------------------------------------
    def vers_monde(self, sx, sy):
        """Coordonnees ecran absolues -> coordonnees monde."""
        w, h = self.size
        mx = self.centre[0] + (sx - self.x - w / 2.0) / self.zoom
        my = self.centre[1] - (sy - self.y - h / 2.0) / self.zoom
        return mx, my

    def vers_ecran(self, mx, my):
        """Coordonnees monde -> coordonnees ecran absolues (dessin)."""
        w, h = self.size
        sx = self.x + w / 2.0 + (mx - self.centre[0]) * self.zoom
        sy = self.y + h / 2.0 - (my - self.centre[1]) * self.zoom
        return sx, sy

    def decaler(self, dx, dy):
        """Deplace la vue de dx, dy pixels ecran (sens du doigt)."""
        cx, cy = self.centre
        self.centre = [cx - dx / self.zoom, cy + dy / self.zoom]

    # ------------------------------------------------------------------
    # reperage
    # ------------------------------------------------------------------
    def chercher_point(self, mx, my):
        """Id du point le plus proche sous (mx, my), ou None."""
        fig = self.figure
        if fig is None:
            return None
        seuil = _SEUIL_POINT / max(self.zoom, 1e-6)
        meilleur = None
        d_min = seuil
        for point in fig.points.values():
            d = math.hypot(point.x - mx, point.y - my)
            if d <= d_min:
                meilleur = point.id
                d_min = d
        return meilleur

    def chercher_objet(self, mx, my):
        """Id de l'objet le plus proche sous (mx, my), ou None."""
        fig = self.figure
        if fig is None:
            return None
        seuil = _SEUIL_OBJET / max(self.zoom, 1e-6)
        for objet in reversed(fig.objets):
            d = self._distance_objet(objet, mx, my)
            if d is not None and d <= seuil:
                return objet.id
        return None

    def _distance_objet(self, objet, mx, my):
        fig = self.figure
        if isinstance(objet, Segment):
            return _distance_point_segment(
                _xy(fig, objet.a), _xy(fig, objet.b), mx, my
            )
        if isinstance(objet, Droite):
            return _distance_point_droite(_xy(fig, objet.a), _xy(fig, objet.b), mx, my)
        if isinstance(objet, DemiDroite):
            o = _xy(fig, objet.origine)
            p = _xy(fig, objet.passant)
            d = _distance_point_droite(o, p, mx, my)
            # derriere l'origine : distance a l'origine seule
            if _projection(o, p, mx, my) < 0:
                d = math.hypot(mx - o[0], my - o[1])
            return d
        if isinstance(objet, Cercle):
            c = _xy(fig, objet.centre)
            p = _xy(fig, objet.passe)
            rayon = math.hypot(p[0] - c[0], p[1] - c[1])
            return abs(math.hypot(mx - c[0], my - c[1]) - rayon)
        if isinstance(objet, Angle):
            return self._distance_angle(objet, mx, my)
        if isinstance(objet, Polygone):
            pts = [_xy(fig, pid) for pid in objet.points if fig.points.get(pid)]
            d_min = None
            for i in range(len(pts)):
                d = _distance_point_segment(pts[i], pts[(i + 1) % len(pts)], mx, my)
                if d_min is None or d < d_min:
                    d_min = d
            return d_min
        if isinstance(objet, LigneConstruite):
            elems = elements_ligne(fig, objet)
            if not elems:
                return None
            depart, d = elems
            if abs(d[0]) < 1e-12 and abs(d[1]) < 1e-12:
                return None
            return _distance_point_droite(
                depart, (depart[0] + d[0], depart[1] + d[1]), mx, my
            )
        return None

    def _distance_angle(self, objet, mx, my):
        """Distance a l'arc du rapporteur (entre les deux bras)."""
        fig = self.figure
        a = _xy(fig, objet.a)
        s = _xy(fig, objet.sommet)
        c = _xy(fig, objet.c)
        if a is None or s is None or c is None:
            return None
        rayon = _RAYON_ANGLE / max(self.zoom, 1e-6)
        ang1 = math.degrees(math.atan2(a[1] - s[1], a[0] - s[0]))
        ang2 = math.degrees(math.atan2(c[1] - s[1], c[0] - s[0]))
        angle_curseur = math.degrees(math.atan2(my - s[1], mx - s[0]))
        span = _arc_court(ang1, ang2)
        debut, _ = span
        ecart = (angle_curseur - debut) % 360.0
        if ecart > span[1]:
            return None  # hors de l'ouverture de l'angle
        d_rayon = abs(math.hypot(mx - s[0], my - s[1]) - rayon)
        return d_rayon

    # ------------------------------------------------------------------
    # rendu
    # ------------------------------------------------------------------
    def redessiner(self, *_):
        self.canvas.clear()
        w, h = self.size
        if w <= 1 or h <= 1:
            return
        self._bornes = self._calculer_bornes()

        with self.canvas:
            Color(*_COULEUR_FOND)
            Rectangle(pos=self.pos, size=self.size)
            Color(*_COULEUR_BORD)
            Line(rectangle=(self.x, self.y, w, h), width=1)

            if self.grille:
                self._dessiner_grille()

            fig = self.figure
            if fig is not None:
                for objet in fig.objets:
                    self._dessiner_objet(objet)
                self._dessiner_points(fig)
                self._dessiner_apercu(fig)

    def _calculer_bornes(self):
        x0, y1 = self.vers_monde(self.x, self.y + self.height)
        x1, y0 = self.vers_monde(self.x + self.width, self.y)
        return (x0, x1, y0, y1)

    def _dessiner_grille(self):
        x0, x1, y0, y1 = self._bornes
        pas = 1
        for candidat in _PAS_GRILLE:
            pas = candidat
            if (x1 - x0) / pas <= 60:
                break
        Color(*_COULEUR_GRILLE)
        vx = math.floor(x0 / pas) * pas
        while vx <= x1:
            sx, _ = self.vers_ecran(vx, 0)
            Line(points=[(sx, self.y), (sx, self.y + self.height)], width=1)
            vx += pas
        vy = math.floor(y0 / pas) * pas
        while vy <= y1:
            _, sy = self.vers_ecran(0, vy)
            Line(points=[(self.x, sy), (self.x + self.width, sy)], width=1)
            vy += pas
        # axes
        Color(*_COULEUR_AXE)
        if x0 <= 0 <= x1:
            sx, _ = self.vers_ecran(0, 0)
            Line(points=[(sx, self.y), (sx, self.y + self.height)], width=1.5)
        if y0 <= 0 <= y1:
            _, sy = self.vers_ecran(0, 0)
            Line(points=[(self.x, sy), (self.x + self.width, sy)], width=1.5)

    def _dessiner_objet(self, objet):
        fig = self.figure
        if isinstance(objet, Segment):
            a, b = _xy(fig, objet.a), _xy(fig, objet.b)
            if a and b:
                Color(*_COULEUR_ENCRE)
                Line(points=[self.vers_ecran(*a), self.vers_ecran(*b)], width=2)
            return
        if isinstance(objet, Droite):
            elems = _droite_points(fig, objet.a, objet.b)
            self._tracer_droite(elems, _COULEUR_ENCRE, pointille=False)
            return
        if isinstance(objet, DemiDroite):
            o, p = _xy(fig, objet.origine), _xy(fig, objet.passant)
            if o and p:
                self._tracer_droite((o, (p[0] - o[0], p[1] - o[1])),
                                    _COULEUR_ENCRE, pointille=False,
                                    depart_forcer=o)
            return
        if isinstance(objet, Cercle):
            c, p = _xy(fig, objet.centre), _xy(fig, objet.passe)
            if c and p:
                rayon = math.hypot(p[0] - c[0], p[1] - c[1]) * self.zoom
                sx, sy = self.vers_ecran(*c)
                Color(*_COULEUR_ENCRE)
                Line(circle=(sx, sy, rayon), width=2)
            return
        if isinstance(objet, Angle):
            self._dessiner_angle(objet)
            return
        if isinstance(objet, Polygone):
            pts = [_xy(fig, pid) for pid in objet.points if fig.points.get(pid)]
            if len(pts) >= 2:
                ecran = [self.vers_ecran(*p) for p in pts]
                Color(*_COULEUR_ENCRE)
                if len(pts) >= 3:
                    ecran = ecran + [ecran[0]]
                Line(points=ecran, width=2)
            return
        if isinstance(objet, LigneConstruite):
            elems = elements_ligne(fig, objet)
            self._tracer_droite(elems, _COULEUR_ACCENT, pointille=True)

    def _dessiner_angle(self, objet):
        fig = self.figure
        a = _xy(fig, objet.a)
        s = _xy(fig, objet.sommet)
        c = _xy(fig, objet.c)
        if not a or not s or not c:
            return
        ang1 = math.degrees(math.atan2(a[1] - s[1], a[0] - s[0]))
        ang2 = math.degrees(math.atan2(c[1] - s[1], c[0] - s[0]))
        debut, span = _arc_court(ang1, ang2)
        sx, sy = self.vers_ecran(*s)
        rayon = _RAYON_ANGLE
        Color(*_COULEUR_ORANGE)
        Line(circle=(sx, sy, rayon, debut, debut + span), width=2)
        # mesure au milieu de l'arc
        milieu = math.radians(debut + span / 2.0)
        lx = sx + math.cos(milieu) * (rayon + dp(14))
        ly = sy + math.sin(milieu) * (rayon + dp(14))
        degres = mesure_angle(fig, objet.a, objet.sommet, objet.c)
        self._texte(_format_degres(degres), lx, ly, taille=12,
                    gras=True, couleur=_COULEUR_MESURE)

    def _tracer_droite(self, elems, couleur, pointille, depart_forcer=None):
        """Trace une droite infinie clippee a la vue (ou un demi)."""
        if not elems:
            return
        depart, d = elems
        if abs(d[0]) < 1e-12 and abs(d[1]) < 1e-12:
            return
        bornes = _clip_droite(depart, d, self._bornes)
        if bornes is None:
            return
        t0, t1 = bornes
        if depart_forcer is not None:
            if t1 < 0:
                return  # la demi-droite sort de la vue cote origine
            t0 = 0.0
        p0 = (depart[0] + t0 * d[0], depart[1] + t0 * d[1])
        p1 = (depart[0] + t1 * d[0], depart[1] + t1 * d[1])
        Color(*couleur)
        kwargs = {"width": 2}
        if pointille:
            kwargs["dash_length"] = dp(6)
            kwargs["dash_offset"] = dp(4)
        Line(points=[self.vers_ecran(*p0), self.vers_ecran(*p1)], **kwargs)

    def _dessiner_points(self, fig):
        selection = set(self.selection)
        for point in fig.points.values():
            sx, sy = self.vers_ecran(point.x, point.y)
            rayon = _RAYON_POINT
            if point.id in selection:
                Color(*_COULEUR_ACCENT)
                Line(circle=(sx, sy, rayon + dp(3)), width=2)
            elif not point.libre:
                # point dependant (milieu...) : cercle creux
                Color(*_COULEUR_ORANGE)
                Line(circle=(sx, sy, rayon + dp(1.5)), width=1.5)
            Color(*_COULEUR_ENCRE)
            Ellipse(pos=(sx - rayon, sy - rayon),
                    size=(2 * rayon, 2 * rayon))
            self._texte(point.nom, sx + dp(7), sy - dp(7), taille=13,
                        gras=True, ancrage="gauche", couleur=_COULEUR_ENCRE)

    def _dessiner_apercu(self, fig):
        donnees = self.apercu
        refs = donnees.get("refs") or []
        vers = donnees.get("vers")
        if not refs or not vers:
            return
        dernier = fig.points.get(refs[-1])
        if dernier is None:
            return
        p0 = self.vers_ecran(dernier.x, dernier.y)
        p1 = self.vers_ecran(*vers)
        Color(*_COULEUR_ACCENT)
        Line(points=[p0, p1], width=1.5,
             dash_length=dp(5), dash_offset=dp(4))
        # marqueur du curseur
        Line(circle=(p1[0], p1[1], dp(5)), width=1.5)

    def _texte(self, texte, sx, sy, taille=13, gras=False,
               couleur=None, ancrage="centre"):
        """Etiquette rendue DANS le canvas (export PNG complet)."""
        etiquette = CoreLabel(
            text=str(texte),
            font_size=sp(taille),
            bold=bool(gras),
            color=couleur if couleur is not None else _COULEUR_ENCRE,
        )
        etiquette.refresh()
        texture = etiquette.texture
        if texture is None:
            return
        tw, th = texture.size
        if ancrage == "gauche":
            px, py = sx, sy - th / 2.0
        elif ancrage == "droite":
            px, py = sx - tw, sy - th / 2.0
        elif ancrage == "bas":
            px, py = sx - tw / 2.0, sy - th
        elif ancrage == "haut":
            px, py = sx - tw / 2.0, sy
        else:
            px, py = sx - tw / 2.0, sy - th / 2.0
        Rectangle(texture=texture, pos=(px, py), size=(tw, th))

    # ------------------------------------------------------------------
    # gestes
    # ------------------------------------------------------------------
    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._touches[touch.id] = touch.pos
        if len(self._touches) >= 2:
            self._demarrer_pinch()
            if self.controleur is not None:
                self.controleur.annuler_interaction()
            touch.grab(self)
            return True
        if self.controleur is None:
            self._touches.pop(touch.id, None)
            return False
        mx, my = self.vers_monde(*touch.pos)
        if self.controleur.touche_bas(self, touch, mx, my):
            touch.grab(self)
            return True
        self._touches.pop(touch.id, None)
        return False

    def on_touch_move(self, touch):
        if touch.grab_current is not self and touch.id not in self._touches:
            return super().on_touch_move(touch)
        if touch.id in self._touches:
            self._touches[touch.id] = touch.pos
        if self._pinch is not None and len(self._touches) >= 2:
            self._maj_pinch()
            return True
        if self.controleur is None:
            return False
        mx, my = self.vers_monde(*touch.pos)
        return bool(self.controleur.touche_milieu(self, touch, mx, my))

    def on_touch_up(self, touch):
        etre_notre = touch.grab_current is self
        if etre_notre:
            touch.ungrab(self)
        self._touches.pop(touch.id, None)
        if self._pinch is not None and len(self._touches) < 2:
            self._pinch = None
        if not etre_notre:
            return super().on_touch_up(touch)
        if self.controleur is None:
            return True
        mx, my = self.vers_monde(*touch.pos)
        return bool(self.controleur.touche_haut(self, touch, mx, my))

    def _demarrer_pinch(self):
        positions = list(self._touches.values())
        if len(positions) < 2:
            return
        d = math.hypot(
            positions[0][0] - positions[1][0],
            positions[0][1] - positions[1][1],
        )
        if d >= 1:
            self._pinch = (d, self.zoom)

    def _maj_pinch(self):
        if self._pinch is None:
            return
        d0, zoom0 = self._pinch
        positions = list(self._touches.values())
        if len(positions) < 2:
            return
        d = math.hypot(
            positions[0][0] - positions[1][0],
            positions[0][1] - positions[1][1],
        )
        if d < 1:
            return
        self.zoom = max(6.0, min(160.0, zoom0 * d / d0))


# ----------------------------------------------------------------------
# helpers geometriques purs
# ----------------------------------------------------------------------
def _xy(fig, pid):
    point = fig.points.get(pid)
    if point is None:
        return None
    return (point.x, point.y)


def _droite_points(fig, a_id, b_id):
    a, b = _xy(fig, a_id), _xy(fig, b_id)
    if not a or not b:
        return None
    return a, (b[0] - a[0], b[1] - a[1])


def _projection(a, b, mx, my):
    """Parametre t de la projection de (mx, my) sur la droite (AB)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    denom = dx * dx + dy * dy
    if denom < 1e-12:
        return 0.0
    return ((mx - a[0]) * dx + (my - a[1]) * dy) / denom


def _distance_point_segment(a, b, mx, my):
    if a is None or b is None:
        return None
    t = max(0.0, min(1.0, _projection(a, b, mx, my)))
    px = a[0] + t * (b[0] - a[0])
    py = a[1] + t * (b[1] - a[1])
    return math.hypot(mx - px, my - py)


def _distance_point_droite(a, b, mx, my):
    if a is None or b is None:
        return None
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-12:
        return math.hypot(mx - a[0], my - a[1])
    return abs((mx - a[0]) * dy - (my - a[1]) * dx) / n


def _clip_droite(depart, d, bornes):
    """Parametres (t0, t1) du segment visible de la droite dans la vue."""
    x0, x1, y0, y1 = bornes
    t0, t1 = -1e12, 1e12
    for p, q in (
        (-d[0], depart[0] - x0),
        (d[0], x1 - depart[0]),
        (-d[1], depart[1] - y0),
        (d[1], y1 - depart[1]),
    ):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            if t > t1:
                return None
            t0 = max(t0, t)
        else:
            if t < t0:
                return None
            t1 = min(t1, t)
    if t0 > t1:
        return None
    return t0, t1


def _arc_court(ang1, ang2):
    """(debut, ouverture en degres <= 180) de l'arc court entre ang1/ang2."""
    delta = (ang2 - ang1) % 360.0
    if delta <= 180.0:
        return ang1, delta
    delta2 = (ang1 - ang2) % 360.0
    return ang2, delta2


def _format_degres(degres):
    if abs(degres - round(degres)) < 0.05:
        return f"{round(degres)}°"
    return f"{degres:.1f}".replace(".", ",") + "°"


Builder.load_string(KV_GEOMETRIE)
