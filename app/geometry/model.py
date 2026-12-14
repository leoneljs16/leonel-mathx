"""Moteur geometrique vectoriel — modele de figure (Phase 6).

Une ``Figure`` = points (libres ou dependants) + objets (segments,
droites, demi-droites, cercles, angles, polygones, lignes construites)
+ contraintes resolues par projections iteratives
(``app.geometry.contraintes``).

Serialization ``to_dict`` / ``from_dict`` : sert a l'historique
annuler/retablir (snapshots JSON) et pourra servir aux sauvegardes.
"""

import math
from dataclasses import asdict, dataclass


# --- points ------------------------------------------------------------
@dataclass
class Point:
    id: str
    nom: str
    x: float
    y: float
    libre: bool = True


# --- objets ------------------------------------------------------------
@dataclass
class Segment:
    id: str
    a: str
    b: str
    type: str = "segment"


@dataclass
class Droite:
    id: str
    a: str
    b: str
    type: str = "droite"


@dataclass
class DemiDroite:
    id: str
    origine: str
    passant: str
    type: str = "demi_droite"


@dataclass
class Cercle:
    id: str
    centre: str
    passe: str
    type: str = "cercle"


@dataclass
class Angle:
    id: str
    a: str
    sommet: str
    c: str
    type: str = "angle"


@dataclass
class Polygone:
    id: str
    points: list
    type: str = "polygone"


@dataclass
class LigneConstruite:
    """Mediatrice / bissectrice / parallele / perpendiculaire."""

    id: str
    sorte: str
    refs: list
    type: str = "construite"


_OBJETS = {
    "segment": Segment,
    "droite": Droite,
    "demi_droite": DemiDroite,
    "cercle": Cercle,
    "angle": Angle,
    "polygone": Polygone,
    "construite": LigneConstruite,
}


# --- contraintes (serialisees avec la figure) --------------------------
@dataclass
class ContrainteMilieu:
    point: str
    a: str
    b: str
    type: str = "milieu"


@dataclass
class ContrainteSurDroite:
    point: str
    a: str
    b: str
    type: str = "sur_droite"


@dataclass
class ContrainteSurCercle:
    point: str
    centre: str
    passe: str
    type: str = "sur_cercle"


@dataclass
class ContrainteEquidistant:
    point: str
    a: str
    b: str
    type: str = "equidistant"


_CONTRAINTES = {
    "milieu": ContrainteMilieu,
    "sur_droite": ContrainteSurDroite,
    "sur_cercle": ContrainteSurCercle,
    "equidistant": ContrainteEquidistant,
}


def refs_objet(objet):
    """Tous les ids de points references par un objet."""
    if isinstance(objet, Polygone):
        return list(objet.points)
    if isinstance(objet, LigneConstruite):
        return list(objet.refs)
    if isinstance(objet, Cercle):
        return [objet.centre, objet.passe]
    if isinstance(objet, Angle):
        return [objet.a, objet.sommet, objet.c]
    if isinstance(objet, DemiDroite):
        return [objet.origine, objet.passant]
    return [objet.a, objet.b]


def refs_contrainte(contrainte):
    if isinstance(contrainte, ContrainteSurCercle):
        return [contrainte.point, contrainte.centre, contrainte.passe]
    return [contrainte.point, contrainte.a, contrainte.b]


class Figure:
    """Ensemble de points, objets et contraintes."""

    def __init__(self):
        self.points = {}
        self.objets = []
        self.contraintes = []
        self._compteur = 0

    # -- identifiants / noms -------------------------------------------
    def _nid(self, prefixe):
        self._compteur += 1
        return f"{prefixe}{self._compteur}"

    def _nom_libre(self):
        pris = {p.nom for p in self.points.values()}
        for lettre in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if lettre not in pris:
                return lettre
        n = 1
        while f"P{n}" in pris:
            n += 1
        return f"P{n}"

    # -- points ---------------------------------------------------------
    def ajouter_point(self, x, y, nom=None, libre=True, pid=None):
        if pid is None:
            pid = self._nid("p")
        if nom is None:
            nom = self._nom_libre()
        point = Point(pid, nom, float(x), float(y), libre)
        self.points[pid] = point
        return point

    def point(self, pid):
        return self.points.get(pid)

    def deplacer(self, pid, x, y):
        """Deplace un point puis resout les contraintes de la figure."""
        point = self.points.get(pid)
        if point is None:
            return False
        point.x, point.y = float(x), float(y)
        from app.geometry.contraintes import resoudre

        resoudre(self)
        return True

    def supprimer_point(self, pid):
        """Supprime le point et tout objet/contrainte qui le reference."""
        if pid not in self.points:
            return False
        del self.points[pid]
        self.objets = [o for o in self.objets if pid not in refs_objet(o)]
        self.contraintes = [
            c for c in self.contraintes if pid not in refs_contrainte(c)
        ]
        return True

    # -- objets ---------------------------------------------------------
    def ajouter_objet(self, objet):
        self.objets.append(objet)
        return objet

    def objet(self, oid):
        for objet in self.objets:
            if objet.id == oid:
                return objet
        return None

    def supprimer_objet(self, oid):
        avant = len(self.objets)
        self.objets = [o for o in self.objets if o.id != oid]
        return len(self.objets) != avant

    def objets_du_point(self, pid):
        return [o for o in self.objets if pid in refs_objet(o)]

    # -- mesures --------------------------------------------------------
    def distance(self, pa, pb):
        a, b = self.points.get(pa), self.points.get(pb)
        if a is None or b is None:
            return 0.0
        return math.hypot(b.x - a.x, b.y - a.y)

    # -- historique -----------------------------------------------------
    def to_dict(self):
        return {
            "points": [asdict(p) for p in self.points.values()],
            "objets": [asdict(o) for o in self.objets],
            "contraintes": [asdict(c) for c in self.contraintes],
            "compteur": self._compteur,
        }

    @classmethod
    def from_dict(cls, donnees):
        fig = cls()
        for pd in donnees.get("points", []):
            point = Point(
                id=pd["id"],
                nom=pd.get("nom", "?"),
                x=float(pd["x"]),
                y=float(pd["y"]),
                libre=bool(pd.get("libre", True)),
            )
            fig.points[point.id] = point
        for od in donnees.get("objets", []):
            classe = _OBJETS.get(od.get("type"))
            if classe:
                fig.objets.append(classe(**od))
        for cd in donnees.get("contraintes", []):
            classe = _CONTRAINTES.get(cd.get("type"))
            if classe:
                fig.contraintes.append(classe(**cd))
        fig._compteur = int(donnees.get("compteur", 0))
        return fig

    def copie(self):
        return Figure.from_dict(self.to_dict())
