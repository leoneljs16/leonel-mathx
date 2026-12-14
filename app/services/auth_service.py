"""Authentification enseignant : mot de passe local, 100 % hors ligne."""

import hashlib
import hmac

from app.database import db

CLE = "mdp_enseignant"
LONGUEUR_MIN = 4


def _empreinte(mdp):
    return hashlib.sha256(mdp.encode("utf-8")).hexdigest()


def mot_de_passe_defini():
    """True si un mot de passe enseignant a deja ete defini."""
    return db.pref(CLE) is not None


def definir_mot_de_passe(mdp):
    """Enregistre le mot de passe (empreinte SHA-256 dans les preferences)."""
    if len(mdp) < LONGUEUR_MIN:
        raise ValueError(
            f"Le mot de passe doit contenir au moins {LONGUEUR_MIN} caracteres"
        )
    db.set_pref(CLE, _empreinte(mdp))


def verifier(mdp):
    """Compare de facon constante le mot de passe saisi."""
    attendu = db.pref(CLE)
    if attendu is None:
        return False
    return hmac.compare_digest(attendu, _empreinte(mdp))


def reinitialiser():
    """Oublie le mot de passe (usage interne / tests)."""
    db.executer("DELETE FROM preferences WHERE cle = ?", (CLE,))
