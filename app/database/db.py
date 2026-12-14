"""Base de donnees SQLite locale (progression, activites, preferences).

Sur Android, la base vit dans ``user_data_dir`` (ecriture garantie) ; en
local (tests), dans ``MATHX_DATA_DIR`` ou ``app/database/data/``.
"""

import os
import sqlite3
import time

from app.core.config import DB_NOM

SCHEMA = """
CREATE TABLE IF NOT EXISTS preferences (
    cle TEXT PRIMARY KEY,
    valeur TEXT
);
CREATE TABLE IF NOT EXISTS activites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    titre TEXT NOT NULL,
    details TEXT,
    ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS progression (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercice_id TEXT NOT NULL,
    reussi INTEGER NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_resultats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS jeux_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jeu_id TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS constructions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    donnees TEXT NOT NULL,
    ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS seances (
    id TEXT PRIMARY KEY,
    titre TEXT NOT NULL,
    chapitre_id TEXT,
    donnees TEXT NOT NULL,
    ts REAL NOT NULL
);
"""

_conn = None
_chemin = None


def chemin_db():
    """Chemin du fichier SQLite (determiné une fois)."""
    global _chemin
    if _chemin:
        return _chemin
    si_donnees = os.environ.get("MATHX_DATA_DIR")
    if si_donnees:
        _chemin = os.path.join(si_donnees, DB_NOM)
        return _chemin
    try:
        from kivy.app import App

        app = App.get_running_app()
        if app is not None:
            _chemin = os.path.join(app.user_data_dir, DB_NOM)
            return _chemin
    except Exception:
        pass
    dossier = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
    )
    _chemin = os.path.join(dossier, DB_NOM)
    return _chemin


def conn():
    """Connexion unique (lazy), avec creation du schema."""
    global _conn
    if _conn is None:
        fichier = chemin_db()
        os.makedirs(os.path.dirname(fichier), exist_ok=True)
        _conn = sqlite3.connect(fichier)
        _conn.row_factory = sqlite3.Row
        _conn.executescript(SCHEMA)
        _conn.commit()
    return _conn


def reinitialiser():
    """Ferme la connexion courante (utile dans les tests)."""
    global _conn, _chemin
    if _conn is not None:
        _conn.close()
        _conn = None
    _chemin = None
    return conn()


def executer(sql, params=()):
    c = conn()
    curseur = c.execute(sql, params)
    c.commit()
    return curseur


def requeter(sql, params=()):
    return conn().execute(sql, params).fetchall()


def pref(cle, defaut=None):
    lignes = requeter("SELECT valeur FROM preferences WHERE cle = ?", (cle,))
    return lignes[0]["valeur"] if lignes else defaut


def set_pref(cle, valeur):
    executer(
        "INSERT INTO preferences (cle, valeur) VALUES (?, ?) "
        "ON CONFLICT(cle) DO UPDATE SET valeur = excluded.valeur",
        (cle, str(valeur)),
    )


def ajouter_activite(type_, titre, details=""):
    executer(
        "INSERT INTO activites (type, titre, details, ts) VALUES (?, ?, ?, ?)",
        (type_, titre, details, time.time()),
    )


def activites(limit=10):
    return requeter(
        "SELECT * FROM activites ORDER BY ts DESC LIMIT ?", (limit,)
    )


def ajouter_exercice(exercice_id, reussi, points=0):
    executer(
        "INSERT INTO progression (exercice_id, reussi, points, ts) "
        "VALUES (?, ?, ?, ?)",
        (exercice_id, 1 if reussi else 0, points, time.time()),
    )
