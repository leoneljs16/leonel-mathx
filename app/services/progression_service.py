"""Statistiques de progression de l'eleve (exercices, points, badges)."""

import time

from app.database import db

# Paliers de badges : (points requis, nom, description)
BADGES = [
    (10, "Premier pas", "Terminer son premier exercice"),
    (50, "Apprenti", "Gagner 50 points"),
    (120, "Régulier", "Gagner 120 points"),
    (250, "Sérieux", "Gagner 250 points"),
    (500, "Mathématicien", "Gagner 500 points"),
]


def enregistrer_exercice(exercice_id, reussi, points=0):
    db.ajouter_exercice(exercice_id, reussi, points)
    db.ajouter_activite(
        "exercice",
        "Exercice terminé" if reussi else "Exercice tenté",
        exercice_id,
    )


def total_exercices():
    lignes = db.requeter("SELECT COUNT(*) AS n FROM progression")
    return lignes[0]["n"]


def total_reussis():
    lignes = db.requeter(
        "SELECT COUNT(*) AS n FROM progression WHERE reussi = 1"
    )
    return lignes[0]["n"]


def taux_reussite():
    total = total_exercices()
    if total == 0:
        return 0.0
    return round(100.0 * total_reussis() / total, 1)


def points_total():
    lignes = db.requeter("SELECT COALESCE(SUM(points), 0) AS p FROM progression")
    return lignes[0]["p"]


def chapitres_maitrises():
    """Un chapitre est « maitrise » si tous ses exercices ont reussi."""
    from app.services import content_service

    maitrises = 0
    for ch in content_service.chapitres():
        ids = ch.get("exercice_ids", [])
        if not ids:
            continue
        reussis = set()
        for ligne in db.requeter(
            "SELECT DISTINCT exercice_id FROM progression WHERE reussi = 1"
        ):
            reussis.add(ligne["exercice_id"])
        if all(eid in reussis for eid in ids):
            maitrises += 1
    return maitrises


def badges_obtenus():
    points = points_total()
    obtenus = []
    for requis, nom, description in BADGES:
        if points >= requis:
            obtenus.append(
                {"nom": nom, "description": description, "points": requis}
            )
    return obtenus


def badges_a_venir():
    points = points_total()
    return [
        {"nom": nom, "description": description, "points": requis}
        for requis, nom, description in BADGES
        if points < requis
    ]


def activites(limit=10):
    return db.activites(limit)


def historique(limit=30):
    return db.requeter(
        "SELECT * FROM progression ORDER BY ts DESC LIMIT ?", (limit,)
    )


def statistiques():
    return {
        "exercices": total_exercices(),
        "reussis": total_reussis(),
        "taux": taux_reussite(),
        "points": points_total(),
        "chapitres_maitrises": chapitres_maitrises(),
        "badges": badges_obtenus(),
        "badges_a_venir": badges_a_venir(),
    }


def date_fr(ts):
    """Timestamp -> date lisible fr (jour/mois annee)."""
    t = time.localtime(ts)
    mois = [
        "janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc.",
    ]
    return f"{t.tm_mday} {mois[t.tm_mon - 1]} {t.tm_year}"
