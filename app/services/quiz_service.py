"""Quiz notes : questions a choix, scores sur 20, records et points."""

import time

from app.database import db
from app.services import content_service, progression_service


def lister():
    """Quiz avec record personnel et nombre de tentatives."""
    return [
        {
            **quiz,
            "meilleur": meilleur_score(quiz["id"]),
            "tentatives": tentatives(quiz["id"]),
        }
        for quiz in content_service.quiz()
    ]


def questions(quiz_id):
    return content_service.quiz_par_id(quiz_id)["questions"]


def chrono(quiz_id):
    """Duree par question en secondes (None si le quiz n'est pas chrono)."""
    return content_service.quiz_par_id(quiz_id).get("chrono")


def meilleur_score(quiz_id):
    lignes = db.requeter(
        "SELECT MAX(score) AS m FROM quiz_resultats WHERE quiz_id = ?",
        (quiz_id,),
    )
    return lignes[0]["m"] or 0


def tentatives(quiz_id):
    lignes = db.requeter(
        "SELECT COUNT(*) AS n FROM quiz_resultats WHERE quiz_id = ?",
        (quiz_id,),
    )
    return lignes[0]["n"]


def sur20(score, total):
    """Note sur 20 arrondie (0 si aucune question)."""
    if not total:
        return 0
    return round(score * 20 / total)


def enregistrer_resultat(quiz_id, score, total):
    """Ajoute le score ; points seulement si record battu.

    Retourne {points, note, record, badge, total_points}.
    """
    avant_total = progression_service.points_total()
    record = score > meilleur_score(quiz_id)
    db.executer(
        "INSERT INTO quiz_resultats (quiz_id, score, total, ts) "
        "VALUES (?, ?, ?, ?)",
        (quiz_id, score, total, time.time()),
    )
    db.ajouter_activite(
        "quiz",
        f"Quiz noté : {sur20(score, total)}/20",
        quiz_id,
    )
    apres_total = progression_service.points_total()
    return {
        "points": apres_total - avant_total,
        "note": sur20(score, total),
        "record": record,
        "badge": progression_service.badge_gagne(avant_total, apres_total),
        "total_points": apres_total,
    }
