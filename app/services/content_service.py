"""Acces aux donnees pedagogiques JSON (app/content) avec cache."""

import json
import os

_CONTENT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content"
)

_cache = {}


def _lire(relatif):
    if relatif in _cache:
        return _cache[relatif]
    chemin = os.path.join(_CONTENT_DIR, relatif)
    with open(chemin, encoding="utf-8") as fh:
        donnees = json.load(fh)
    _cache[relatif] = donnees
    return donnees


def vider_cache():
    _cache.clear()


def intro():
    """Objectifs et pre-requis du cours."""
    return _lire("intro.json")


def chapitres():
    """Liste des chapitres tries par ordre pedagogique."""
    dossier = os.path.join(_CONTENT_DIR, "chapitres")
    fichiers = sorted(
        f for f in os.listdir(dossier) if f.endswith(".json")
    )
    chapitres = [_lire(os.path.join("chapitres", f)) for f in fichiers]
    return sorted(chapitres, key=lambda c: c["ordre"])


def chapitre(chapitre_id):
    for ch in chapitres():
        if ch["id"] == chapitre_id:
            return ch
    raise KeyError(f"chapitre inconnu : {chapitre_id}")


def lecon(chapitre_id, lecon_id):
    ch = chapitre(chapitre_id)
    for lecon_ in ch["lecons"]:
        if lecon_["id"] == lecon_id:
            return lecon_
    raise KeyError(f"lecon inconnue : {lecon_id}")


def exercices():
    return _lire("exercices.json")["exercices"]


def exercice(exercice_id):
    for ex in exercices():
        if ex["id"] == exercice_id:
            return ex
    raise KeyError(f"exercice inconnu : {exercice_id}")


def exercices_de_chapitre(chapitre_id):
    return [e for e in exercices() if chapitre_id in e["chapitres"]]


def quiz():
    """Liste des quiz (une liste de questions par chapitre)."""
    return _lire("quiz.json")["quiz"]


def quiz_par_id(quiz_id):
    for z in quiz():
        if z["id"] == quiz_id:
            return z
    raise KeyError(f"quiz inconnu : {quiz_id}")


def jeux():
    """Jeux interactifs (un fichier JSON par jeu dans content/jeux)."""
    dossier = os.path.join(_CONTENT_DIR, "jeux")
    fichiers = sorted(f for f in os.listdir(dossier) if f.endswith(".json"))
    return [_lire(os.path.join("jeux", f)) for f in fichiers]


def jeu(jeu_id):
    for j in jeux():
        if j["id"] == jeu_id:
            return j
    raise KeyError(f"jeu inconnu : {jeu_id}")


def figure(figure_id):
    return _lire(os.path.join("figures", figure_id + ".json"))


def figure_existe(figure_id):
    return os.path.isfile(os.path.join(_CONTENT_DIR, "figures", figure_id + ".json"))


def statistiques():
    """Chiffres cles du cours (affiches sur l'accueil)."""
    chs = chapitres()
    exs = exercices()
    return {
        "chapitres": len(chs),
        "lecons": sum(len(c["lecons"]) for c in chs),
        "exercices": len(exs),
        "figures": len(os.listdir(os.path.join(_CONTENT_DIR, "figures"))),
    }
