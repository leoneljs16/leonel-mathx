"""Preparation de seances : modele, enregistrement SQLite, liste."""

import json
import time
import uuid

from app.database import db


def creer(titre, chapitre_id=None, lecon_ids=(), exercice_ids=(),
          notes="", corriges=False):
    """Construit une seance (non enregistree)."""
    return {
        "id": f"seance-{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}",
        "titre": titre or f"Séance {time.strftime('%d/%m/%Y')}",
        "chapitre_id": chapitre_id,
        "lecon_ids": list(lecon_ids),
        "exercice_ids": list(exercice_ids),
        "notes": notes or "",
        "corriges": bool(corriges),
    }


def est_vide(seance):
    return not seance.get("lecon_ids") and not seance.get("exercice_ids")


def enregistrer(seance):
    """Insert ou met a jour une seance."""
    if est_vide(seance):
        raise ValueError("La séance ne contient ni leçon ni exercice")
    db.executer(
        "INSERT INTO seances (id, titre, chapitre_id, donnees, ts) "
        "VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET titre = excluded.titre, "
        "chapitre_id = excluded.chapitre_id, donnees = excluded.donnees, "
        "ts = excluded.ts",
        (
            seance["id"],
            seance["titre"],
            seance.get("chapitre_id"),
            json.dumps(seance, ensure_ascii=False),
            time.time(),
        ),
    )
    return seance


def lister(limit=30):
    """Seances enregistrees, de la plus recente a la plus ancienne."""
    lignes = db.requeter(
        "SELECT * FROM seances ORDER BY ts DESC LIMIT ?", (limit,)
    )
    return [charger(ligne["id"], ligne) for ligne in lignes]


def charger(seance_id, ligne=None):
    if ligne is None:
        lignes = db.requeter("SELECT * FROM seances WHERE id = ?",
                             (seance_id,))
        if not lignes:
            raise KeyError(f"séance inconnue : {seance_id}")
        ligne = lignes[0]
    seance = json.loads(ligne["donnees"])
    seance["ts"] = ligne["ts"]
    return seance


def supprimer(seance_id):
    db.executer("DELETE FROM seances WHERE id = ?", (seance_id,))


def compte():
    return db.requeter("SELECT COUNT(*) AS n FROM seances")[0]["n"]


def resume(seance):
    """Compteurs pour l'affichage : (n_lecons, n_exercices)."""
    return len(seance.get("lecon_ids") or []), len(
        seance.get("exercice_ids") or []
    )
