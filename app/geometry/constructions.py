"""Constructions geometriques du plan (Phase 6).

Chaque fonction ajoute un ou plusieurs objets (et points auxiliaires
avec leurs contraintes) a la ``Figure`` et renvoie ce qui a ete cree.

Les constructions « instrumentees » (milieu, mediatrice, bissectrice,
parallele, perpendiculaire) ajoutent une ``LigneConstruite`` ou un
point contraint : elles restent dynamiques quand les points de
reference sont deplaces.
"""

from app.geometry.contraintes import (
    elements_ligne,
    lieux_bissectrice,
    lieux_milieu,
)
from app.geometry.model import (
    Angle,
    Cercle,
    ContrainteMilieu,
    DemiDroite,
    Droite,
    LigneConstruite,
    Polygone,
    Segment,
)


def segment(fig, a, b):
    return fig.ajouter_objet(Segment(fig._nid("s"), a, b))


def droite(fig, a, b):
    return fig.ajouter_objet(Droite(fig._nid("d"), a, b))


def demi_droite(fig, origine, passant):
    return fig.ajouter_objet(DemiDroite(fig._nid("dd"), origine, passant))


def cercle(fig, centre, passe):
    return fig.ajouter_objet(Cercle(fig._nid("c"), centre, passe))


def angle(fig, a, sommet, c):
    return fig.ajouter_objet(Angle(fig._nid("ang"), a, sommet, c))


def polygone(fig, points_ids):
    return fig.ajouter_objet(Polygone(fig._nid("pg"), list(points_ids)))


# --- constructions instrumentees --------------------------------------
def milieu(fig, a, b):
    """Point-milieu lie aux extremites (reste au milieu si l'on bouge)."""
    pa, pb = fig.points.get(a), fig.points.get(b)
    if pa is None or pb is None:
        return None
    point = fig.ajouter_point(
        (pa.x + pb.x) / 2.0, (pa.y + pb.y) / 2.0, libre=False
    )
    fig.contraintes.append(ContrainteMilieu(point.id, a, b))
    return point


def mediatrice(fig, a, b):
    """Droite perpendiculaire au segment [AB] passant par son milieu."""
    return fig.ajouter_objet(LigneConstruite(fig._nid("l"), "mediatrice", [a, b]))


def bissectrice(fig, a, sommet, b):
    """Bissectrice de l'angle (a, sommet, b)."""
    return fig.ajouter_objet(
        LigneConstruite(fig._nid("l"), "bissectrice", [a, sommet, b])
    )


def parallele(fig, a, b, p):
    """Droite passant par p, parallele a la droite (AB)."""
    return fig.ajouter_objet(
        LigneConstruite(fig._nid("l"), "parallele", [a, b, p])
    )


def perpendiculaire(fig, a, b, p):
    """Droite passant par p, perpendiculaire a la droite (AB)."""
    return fig.ajouter_objet(
        LigneConstruite(fig._nid("l"), "perpendiculaire", [a, b, p])
    )


# --- mesures sur les constructions ------------------------------------
def elements(fig, ligne):
    """(depart, vecteur directeur) d'une LigneConstruite (ou None)."""
    return elements_ligne(fig, ligne)


def longueur(fig, segment_obj):
    return fig.distance(segment_obj.a, segment_obj.b)


def rayon(fig, cercle_obj):
    return fig.distance(cercle_obj.centre, cercle_obj.passe)


def mesure_angle(fig, angle_obj):
    from app.geometry.contraintes import mesure_angle as _mesure

    return _mesure(fig, angle_obj.a, angle_obj.sommet, angle_obj.c)


__all__ = [
    "segment",
    "droite",
    "demi_droite",
    "cercle",
    "angle",
    "polygone",
    "milieu",
    "mediatrice",
    "bissectrice",
    "parallele",
    "perpendiculaire",
    "elements",
    "longueur",
    "rayon",
    "mesure_angle",
    "lieux_milieu",
    "lieux_bissectrice",
]
