"""Outils de l'atelier geometrique : metadonnees et dispatch (Phase 6).

Logique pure (sans Kivy) : libelles, guides, nombre de points requis
par outil, construction a partir des points choisis, et mesure vive
pendant l'apercu avant validation. Testable unitairement.
"""

import math

from app.geometry import constructions

# Ordre d'affichage dans la barre d'outils.
OUTILS = [
    "main",
    "point",
    "segment",
    "droite",
    "demi_droite",
    "cercle",
    "angle",
    "milieu",
    "mediatrice",
    "bissectrice",
    "parallele",
    "perpendiculaire",
    "gomme",
]

NOMS = {
    "main": "Main",
    "point": "Point",
    "segment": "Segment",
    "droite": "Droite",
    "demi_droite": "Demi-droite",
    "cercle": "Cercle (compas)",
    "angle": "Angle (rapporteur)",
    "milieu": "Milieu",
    "mediatrice": "Médiatrice",
    "bissectrice": "Bissectrice",
    "parallele": "Parallèle",
    "perpendiculaire": "Perpendiculaire",
    "gomme": "Gomme",
}

GUIDES = {
    "main": "Glisse un point libre, ou le fond pour déplacer la vue.",
    "point": "Touche le plan pour créer un point.",
    "segment": "Segment (règle) : choisis 2 points — mesure affichée.",
    "droite": "Droite : choisis 2 points qui la déterminent.",
    "demi_droite": "Demi-droite : origine, puis un point directeur.",
    "cercle": "Cercle (compas) : centre, puis un point du cercle.",
    "angle": "Angle (rapporteur) : point, sommet, point — mesure affichée.",
    "milieu": "Milieu : choisis les 2 extrémités — le point reste au milieu.",
    "mediatrice": "Médiatrice : choisis A puis B — perpendiculaire au milieu.",
    "bissectrice": "Bissectrice : branche, sommet, autre branche.",
    "parallele": "Parallèle : 2 points de la droite, puis le point de passage.",
    "perpendiculaire": "Perpendiculaire : 2 points de la droite, puis le point.",
    "gomme": "Gomme : touche un point ou un objet pour le supprimer.",
}

# Nombre de points a choisir avant validation de la construction.
NB_REQUIS = {
    "segment": 2,
    "droite": 2,
    "demi_droite": 2,
    "cercle": 2,
    "milieu": 2,
    "mediatrice": 2,
    "parallele": 3,
    "perpendiculaire": 3,
    "angle": 3,
    "bissectrice": 3,
}

# Outils qui creent des points automatiquement si l'on touche le vide.
CREE_POINT_VIDE = {
    "segment",
    "droite",
    "demi_droite",
    "cercle",
    "angle",
    "milieu",
    "mediatrice",
    "bissectrice",
    "parallele",
    "perpendiculaire",
}

# Outils qui laissent un apercu (tracé pointille) entre le dernier point
# choisi et le curseur.
APERCU = set(NB_REQUIS)


def construire(fig, outil, refs):
    """Cree l'objet demande a partir des ids de points choisis."""
    if outil == "segment":
        return constructions.segment(fig, refs[0], refs[1])
    if outil == "droite":
        return constructions.droite(fig, refs[0], refs[1])
    if outil == "demi_droite":
        return constructions.demi_droite(fig, refs[0], refs[1])
    if outil == "cercle":
        return constructions.cercle(fig, refs[0], refs[1])
    if outil == "angle":
        return constructions.angle(fig, refs[0], refs[1], refs[2])
    if outil == "milieu":
        return constructions.milieu(fig, refs[0], refs[1])
    if outil == "mediatrice":
        return constructions.mediatrice(fig, refs[0], refs[1])
    if outil == "bissectrice":
        return constructions.bissectrice(fig, refs[0], refs[1], refs[2])
    if outil == "parallele":
        return constructions.parallele(fig, refs[0], refs[1], refs[2])
    if outil == "perpendiculaire":
        return constructions.perpendiculaire(fig, refs[0], refs[1], refs[2])
    raise ValueError(f"outil inconnu : {outil}")


def fmt(valeur, decimales=1):
    """Formatage francais : 3.2 -> « 3,2 » (virgule decimale)."""
    texte = f"{valeur:.{decimales}f}"
    return texte.replace(".", ",")


def nom_point(fig, pid):
    point = fig.points.get(pid)
    return point.nom if point else "?"


def mesure_apercu(fig, outil, refs, x, y):
    """Mesure en direct pendant l'apercu (dernier point choisi -> curseur).

    Renvoie None si aucune mesure n'a de sens pour l'outil/cet avancement.
    """
    if not refs:
        return None
    dernier = fig.points.get(refs[-1])
    if dernier is None:
        return None
    distance = ((x - dernier.x) ** 2 + (y - dernier.y) ** 2) ** 0.5

    if outil in ("segment", "droite", "demi_droite", "milieu", "mediatrice"):
        if len(refs) == 1:
            return f"distance = {fmt(distance)} cm"
        premier = fig.points.get(refs[0])
        if premier is None:
            return None
        d = ((x - premier.x) ** 2 + (y - premier.y) ** 2) ** 0.5
        noms = f"{nom_point(fig, refs[0])}{nom_point(fig, refs[-1])}"
        if outil == "milieu":
            return f"{noms} = {fmt(d)} cm (le milieu suivra)"
        return f"{noms} = {fmt(d)} cm"
    if outil == "cercle":
        return f"rayon = {fmt(distance)} cm"
    if outil in ("parallele", "perpendiculaire") and len(refs) == 1:
        return f"distance = {fmt(distance)} cm"
    if outil in ("parallele", "perpendiculaire") and len(refs) == 2:
        return f"distance au point {nom_point(fig, refs[1])} = {fmt(distance)} cm"
    if outil in ("angle", "bissectrice") and len(refs) >= 2:
        # angle vivant : (point choisi, sommet = dernier point, curseur)
        point = fig.points.get(refs[-2])
        sommet = dernier
        if point is None:
            return None
        u = (point.x - sommet.x, point.y - sommet.y)
        v = (x - sommet.x, y - sommet.y)
        nu = math.hypot(*u)
        nv = math.hypot(*v)
        if nu < 1e-9 or nv < 1e-9:
            return None
        cos = (u[0] * v[0] + u[1] * v[1]) / (nu * nv)
        cos = max(-1.0, min(1.0, cos))
        degres = math.degrees(math.acos(cos))
        return f"angle = {fmt(degres, 0)}°"
    return None
