"""Statistiques de progression de l'eleve (exercices, points, badges)."""

import time

from app.database import db

# Paliers de badges : (points requis, nom, description)
# Tous atteignables : 34 pts de baremes + 30 pts de quiz = 64 points.
BADGES = [
    (5, "Premier pas", "Terminer son premier exercice"),
    (15, "Apprenti", "Gagner 15 points"),
    (30, "Régulier", "Gagner 30 points"),
    (45, "Sérieux", "Gagner 45 points"),
    (60, "Mathématicien", "Gagner 60 points"),
]


def enregistrer_exercice(exercice_id, reussi, points=0):
    db.ajouter_exercice(exercice_id, reussi, points)
    db.ajouter_activite(
        "exercice",
        "Exercice terminé" if reussi else "Exercice tenté",
        exercice_id,
    )


def deja_reussi(exercice_id):
    """True si l'exercice a deja ete reussi au moins une fois."""
    lignes = db.requeter(
        "SELECT 1 FROM progression WHERE exercice_id = ? AND reussi = 1 "
        "LIMIT 1",
        (exercice_id,),
    )
    return bool(lignes)


def etats_exercices():
    """Statut par exercice : {id: 'reussi' | 'tente'} (absent = nouveau)."""
    etats = {}
    for ligne in db.requeter(
        "SELECT exercice_id, reussi FROM progression ORDER BY ts"
    ):
        exercice_id = ligne["exercice_id"]
        if ligne["reussi"]:
            etats[exercice_id] = "reussi"
        else:
            etats.setdefault(exercice_id, "tente")
    return etats


def badge_gagne(avant, apres):
    """Badge franchi entre deux totaux de points (ou None)."""
    for requis, nom, description in BADGES:
        if avant < requis <= apres:
            return {"nom": nom, "description": description, "points": requis}
    return None


def evaluer_exercice(exercice_id, reussi, points):
    """Auto-evaluation de l'eleve.

    Les points ne sont accordes qu'a la **premiere reussite** de
    l'exercice (aucun farm de points). Retourne points, badge et total.
    """
    points = int(points) if (reussi and not deja_reussi(exercice_id)) else 0
    avant = points_total()
    enregistrer_exercice(exercice_id, reussi, points)
    apres = points_total()
    return {
        "points": points,
        "badge": badge_gagne(avant, apres),
        "total": apres,
    }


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


def points_quiz():
    """Points des records de quiz (meilleur score de chaque quiz)."""
    lignes = db.requeter(
        "SELECT quiz_id, MAX(score) AS meilleur FROM quiz_resultats "
        "GROUP BY quiz_id"
    )
    return sum(ligne["meilleur"] for ligne in lignes)


def points_total():
    lignes = db.requeter(
        "SELECT COALESCE(SUM(points), 0) AS p FROM progression"
    )
    return lignes[0]["p"] + points_quiz()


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
