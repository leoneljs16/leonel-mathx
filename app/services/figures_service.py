"""Figures de l'atelier : sauvegarde, liste, chargement (SQLite local).

Table ``constructions`` (nom, donnees JSON, ts) — la figure est le
``to_dict()`` du modele ``Figure``. Le **nom** sert de cle : un
enregistrement du meme nom met a jour la sauvegarde (upsert).
"""

import json
import time

from app.database import db


def nom_suivant():
    """Prochain nom libre : « Figure 1 », « Figure 2 »…"""
    noms = [
        ligne["nom"]
        for ligne in db.requeter("SELECT nom FROM constructions")
    ]
    indices = []
    for nom in noms:
        if nom.startswith("Figure "):
            suffixe = nom[len("Figure "):]
            if suffixe.isdigit():
                indices.append(int(suffixe))
    return f"Figure {max(indices, default=0) + 1}"


def est_vide(donnees):
    """Une figure sans point n'est pas sauvegardable."""
    return not donnees.get("points")


def enregistrer(nom, donnees):
    """Insert ou met a jour la figure ``nom`` (dict ``Figure.to_dict``)."""
    if est_vide(donnees):
        raise ValueError("figure vide")
    charge = json.dumps(donnees, ensure_ascii=False)
    curseur = db.executer(
        "UPDATE constructions SET donnees = ?, ts = ? WHERE nom = ?",
        (charge, time.time(), nom),
    )
    if curseur.rowcount == 0:
        db.executer(
            "INSERT INTO constructions (nom, donnees, ts) "
            "VALUES (?, ?, ?)",
            (nom, charge, time.time()),
        )
        db.ajouter_activite("figure", f"Figure enregistrée : {nom}")
    else:
        db.ajouter_activite("figure", f"Figure mise à jour : {nom}")
    return nom


def lister(limit=50):
    """Figures sauvegardees, de la plus recente a la plus ancienne."""
    lignes = db.requeter(
        "SELECT * FROM constructions ORDER BY ts DESC LIMIT ?",
        (limit,),
    )
    return [_resume(ligne) for ligne in lignes]


def _resume(ligne):
    donnees = json.loads(ligne["donnees"])
    return {
        "nom": ligne["nom"],
        "ts": ligne["ts"],
        "points": len(donnees.get("points", [])),
        "objets": len(donnees.get("objets", [])),
    }


def charger(nom):
    """Donnees JSON de la figure ``nom`` (dict prete pour from_dict)."""
    lignes = db.requeter(
        "SELECT donnees FROM constructions WHERE nom = ?", (nom,)
    )
    if not lignes:
        raise KeyError(f"figure inconnue : {nom}")
    return json.loads(lignes[0]["donnees"])


def supprimer(nom):
    db.executer("DELETE FROM constructions WHERE nom = ?", (nom,))
    db.ajouter_activite("figure", f"Figure supprimée : {nom}")


def compte():
    return db.requeter("SELECT COUNT(*) AS n FROM constructions")[0]["n"]
