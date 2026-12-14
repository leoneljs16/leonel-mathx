"""Contraintes de la figure et leur resolution (Phase 6).

Resolution par projections iteratives : a chaque iteration, chaque
contrainte projette son point sur le lieu geometrique impose. Les
lieux (milieu, droite, cercle, mediatrice) sont des sous-espaces :
une projection par contrainte converge en quelques iterations.

Point dependant = point qui porte des contraintes ; on le reprojette
apres chaque deplacement d'un point libre (voir ``Figure.deplacer``).
"""

import math

_ITERATIONS = 40
_EPS = 1e-9


def _vec(a, b):
    return (b.x - a.x, b.y - a.y)


def _dot(u, v):
    return u[0] * v[0] + u[1] * v[1]


def _norme(u):
    return math.hypot(u[0], u[1])


def _unitaire(u):
    n = _norme(u)
    if n < _EPS:
        return (1.0, 0.0)
    return (u[0] / n, u[1] / n)


def resoudre(fig, iterations=_ITERATIONS):
    """Projette chaque point contraint sur son lieu, plusieurs fois."""
    if not fig.contraintes:
        return
    for _ in range(iterations):
        for contrainte in fig.contraintes:
            appliquer(fig, contrainte)


def appliquer(fig, contrainte):
    point = fig.points.get(contrainte.point)
    if point is None:
        return
    methode = _PROJECTIONS.get(contrainte.type)
    if methode is not None:
        methode(fig, contrainte, point)


# --- projections -------------------------------------------------------
def _projeter_milieu(fig, contrainte, point):
    a = fig.points.get(contrainte.a)
    b = fig.points.get(contrainte.b)
    if a is None or b is None:
        return
    point.x = (a.x + b.x) / 2.0
    point.y = (a.y + b.y) / 2.0


def _projeter_sur_droite(fig, contrainte, point):
    a = fig.points.get(contrainte.a)
    b = fig.points.get(contrainte.b)
    if a is None or b is None:
        return
    ab = _vec(a, b)
    denom = _dot(ab, ab)
    if denom < _EPS:
        return
    t = _dot((point.x - a.x, point.y - a.y), ab) / denom
    point.x = a.x + t * ab[0]
    point.y = a.y + t * ab[1]


def _projeter_sur_cercle(fig, contrainte, point):
    centre = fig.points.get(contrainte.centre)
    passe = fig.points.get(contrainte.passe)
    if centre is None or passe is None:
        return
    rayon = math.hypot(passe.x - centre.x, passe.y - centre.y)
    if rayon < _EPS:
        rayon = _EPS
    dx, dy = point.x - centre.x, point.y - centre.y
    n = math.hypot(dx, dy)
    if n < _EPS:
        dx, dy, n = rayon, 0.0, rayon
    point.x = centre.x + dx / n * rayon
    point.y = centre.y + dy / n * rayon


def _projeter_equidistant(fig, contrainte, point):
    """Projection sur la mediatrice de [AB] (lieu des points equidistants)."""
    a = fig.points.get(contrainte.a)
    b = fig.points.get(contrainte.b)
    if a is None or b is None:
        return
    milieu = ((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)
    n = _unitaire(_vec(a, b))
    perp = (-n[1], n[0])
    rel = (point.x - milieu[0], point.y - milieu[1])
    d = _dot(rel, perp)
    point.x = milieu[0] + d * perp[0]
    point.y = milieu[1] + d * perp[1]


_PROJECTIONS = {
    "milieu": _projeter_milieu,
    "sur_droite": _projeter_sur_droite,
    "sur_cercle": _projeter_sur_cercle,
    "equidistant": _projeter_equidistant,
}


# --- lieux utilises aussi par les constructions / tests ---------------
def lieux_milieu(a, b):
    """(point milieu, vecteur directeur de la mediatrice)."""
    milieu = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    d = (-(b[1] - a[1]), b[0] - a[0])
    return milieu, d


def lieux_bissectrice(a, sommet, b):
    """(sommet, vecteur directeur de la bissectrice de l'angle a-sommet-b)."""
    u = _unitaire((a[0] - sommet[0], a[1] - sommet[1]))
    v = _unitaire((b[0] - sommet[0], b[1] - sommet[1]))
    w = (u[0] + v[0], u[1] + v[1])
    if _norme(w) < _EPS:
        w = (-u[1], u[0])  # angles opposes : perpendiculaire quelconque
    return sommet, w


def elements_ligne(fig, ligne):
    """(point de depart, vecteur directeur) d'une ligne construite."""
    refs = ligne.refs
    if ligne.sorte == "mediatrice":
        a = fig.points.get(refs[0])
        b = fig.points.get(refs[1])
        if a is None or b is None:
            return None
        return lieux_milieu((a.x, a.y), (b.x, b.y))
    if ligne.sorte == "bissectrice":
        a = fig.points.get(refs[0])
        s = fig.points.get(refs[1])
        b = fig.points.get(refs[2])
        if a is None or s is None or b is None:
            return None
        return lieux_bissectrice((a.x, a.y), (s.x, s.y), (b.x, b.y))
    if ligne.sorte in ("parallele", "perpendiculaire"):
        a = fig.points.get(refs[0])
        b = fig.points.get(refs[1])
        p = fig.points.get(refs[2])
        if a is None or b is None or p is None:
            return None
        d = (b.x - a.x, b.y - a.y)
        if ligne.sorte == "perpendiculaire":
            d = (-d[1], d[0])
        return (p.x, p.y), d
    return None


def distance_point_droite(fig, a_id, b_id, x, y):
    """Distance unsigned du point (x, y) a la droite (AB)."""
    a = fig.points.get(a_id)
    b = fig.points.get(b_id)
    if a is None or b is None:
        return 0.0
    ab = (b.x - a.x, b.y - a.y)
    n = _norme(ab)
    if n < _EPS:
        return math.hypot(x - a.x, y - a.y)
    return abs((x - a.x) * ab[1] - (y - a.y) * ab[0]) / n


def mesure_angle(fig, a_id, sommet_id, c_id):
    """Mesure en degres de l'angle (a, sommet, c)."""
    a = fig.points.get(a_id)
    s = fig.points.get(sommet_id)
    c = fig.points.get(c_id)
    if a is None or s is None or c is None:
        return 0.0
    u = (a.x - s.x, a.y - s.y)
    v = (c.x - s.x, c.y - s.y)
    nu, nv = _norme(u), _norme(v)
    if nu < _EPS or nv < _EPS:
        return 0.0
    cos = max(-1.0, min(1.0, _dot(u, v) / (nu * nv)))
    return math.degrees(math.acos(cos))
