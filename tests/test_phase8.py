"""Tests Phase 8 : donnees SQLite completes et mode hors ligne.

Criteres de fin : sauvegardes SQLite (figures de l'atelier), badges
existants, et **test hors ligne concluant** — aucun acces reseau pendant
un parcours complet de l'application.
"""

import ast
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p8-")
)

from app.database import db
from app.math_renderer import katex_html
from app.screens.base import BoutonLarge
from app.services import (
    content_service,
    figures_service,
    progression_service,
)
from main import MathEduX6eApp

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# imports reseau strictement interdits dans le code applicatif
_IMPORTS_INTERDITS = {
    "urllib.request",
    "http.client",
    "requests",
    "httpx",
    "aiohttp",
    "socket",
    "ssl",
    "ftplib",
    "smtplib",
    "telnetlib",
}


class ReseauBloque(RuntimeError):
    """Leve quand le code tente d'ouvrir une connexion reseau."""


def _bloquer(*_args, **_kwargs):
    raise ReseauBloque("acces reseau interdit (mode hors ligne)")


class _ReseauCoupe:
    """Interdit tout acces reseau (socket) pendant le bloc ``with``."""

    def __enter__(self):
        import socket

        self._connect = socket.socket.connect
        self._connect_ex = socket.socket.connect_ex
        self._create_connection = socket.create_connection
        self._getaddrinfo = socket.getaddrinfo
        socket.socket.connect = _bloquer
        socket.socket.connect_ex = _bloquer
        socket.create_connection = _bloquer
        socket.getaddrinfo = _bloquer
        return self

    def __exit__(self, *_exc):
        import socket

        socket.socket.connect = self._connect
        socket.socket.connect_ex = self._connect_ex
        socket.create_connection = self._create_connection
        socket.getaddrinfo = self._getaddrinfo
        return False


def _app():
    from kivy.app import App

    app = App.get_running_app()
    if app is None:
        app = MathEduX6eApp()
    return app


def _descendre(widget):
    sortie = []
    for enfant in widget.children:
        sortie.append(enfant)
        sortie.extend(_descendre(enfant))
    return sortie


def _cartes(ecran):
    trouvees = []

    def marcher(widget):
        for enfant in widget.children:
            if type(enfant).__name__ == "Carte":
                trouvees.append(enfant)
            marcher(enfant)

    marcher(ecran)
    return trouvees


def _textes(ecran):
    return [w.text for w in _descendre(ecran) if hasattr(w, "text")]


def _figure_demo(n_points=1):
    return {
        "points": [
            {
                "id": f"p{i}",
                "nom": chr(65 + i),
                "x": float(i),
                "y": 0.0,
                "libre": True,
            }
            for i in range(n_points)
        ],
        "objets": [],
        "contraintes": [],
        "compteur": n_points,
    }


# ----------------------------------------------------------------------
# sauvegardes SQLite (figures de l'atelier)
# ----------------------------------------------------------------------
def test_atelier_enregistre_et_recharge():
    avant = figures_service.compte()
    app = _app()
    routeur = app.build()
    app.naviguer("atelier_geo")
    ecran = routeur.get_screen("atelier_geo")

    p1 = ecran.figure.ajouter_point(0, 0)
    p2 = ecran.figure.ajouter_point(4, 0)
    assert ecran._construire("mediatrice", [p1.id, p2.id])
    assert ecran.figure_nom is None, "figure non enregistree au depart"

    ecran.enregistrer()
    assert figures_service.compte() == avant + 1
    nom = ecran.figure_nom
    assert nom and nom.startswith("Figure "), nom
    assert f"« {nom} » enregistrée" in ecran.statut.text

    # re-enregistrement apres modification -> mise a jour, pas de doublon
    ecran.figure.ajouter_point(2, 2)
    ecran.enregistrer()
    assert figures_service.compte() == avant + 1
    assert len(figures_service.charger(nom)["points"]) == 3

    # la carte de l'ecran « Figures » rouvre la figure dans l'atelier
    app.naviguer("figures")
    ecran_figures = routeur.get_screen("figures")
    cible = next(c for c in _cartes(ecran_figures) if c.titre == nom)
    cible.dispatch("on_release")
    assert routeur.current == "atelier_geo"
    assert ecran.figure_nom == nom
    assert len(ecran.figure.points) == 3
    assert "chargée" in ecran.statut.text

    # effacer repart d'une figure neuve non enregistree
    ecran.effacer()
    assert ecran.figure_nom is None
    assert len(ecran.figure.points) == 0


def test_figures_service_cycle():
    db.executer("DELETE FROM constructions")
    actes_avant = len(
        db.requeter("SELECT * FROM activites WHERE type = ?", ("figure",))
    )

    figures_service.enregistrer("Figure 1", _figure_demo(2))
    assert figures_service.compte() == 1
    assert figures_service.nom_suivant() == "Figure 2"

    liste = figures_service.lister()
    assert len(liste) == 1
    assert liste[0]["nom"] == "Figure 1"
    assert liste[0]["points"] == 2
    assert liste[0]["objets"] == 0

    recharge = figures_service.charger("Figure 1")
    assert len(recharge["points"]) == 2
    assert recharge["points"][0]["x"] == 0.0

    # upsert par nom : une seule entree, donnees mises a jour
    figures_service.enregistrer("Figure 1", _figure_demo(5))
    assert figures_service.compte() == 1
    assert len(figures_service.charger("Figure 1")["points"]) == 5

    # figure vide refusee, figure inconnue -> KeyError
    try:
        figures_service.enregistrer("Figure vide", {"points": []})
        raise AssertionError("ValueError attendu pour une figure vide")
    except ValueError:
        pass
    try:
        figures_service.charger("zombie")
        raise AssertionError("KeyError attendu pour une figure inconnue")
    except KeyError:
        pass

    figures_service.supprimer("Figure 1")
    assert figures_service.compte() == 0
    # le nom libere est repris au prochain enregistrement
    assert figures_service.nom_suivant() == "Figure 1"

    actes = db.requeter(
        "SELECT * FROM activites WHERE type = ?", ("figure",)
    )
    assert len(actes) >= actes_avant + 3, "insert + maj + suppression"


def test_figures_screen_liste_suppression_et_vide():
    if figures_service.compte() == 0:
        figures_service.enregistrer("Figure 1", _figure_demo(2))
    app = _app()
    routeur = app.build()
    app.naviguer("figures")
    ecran = routeur.get_screen("figures")

    cartes = _cartes(ecran)
    assert len(cartes) == figures_service.compte(), cartes
    textes = " ".join(_textes(ecran))
    assert "sauvegardée" in textes, textes[:200]

    # taper une carte ouvre la figure dans l'atelier
    cartes[0].dispatch("on_release")
    assert routeur.current == "atelier_geo"

    # suppression complete : chaque rangée a un bouton « Supprimer »
    app.naviguer("figures")
    while figures_service.compte() > 0:
        ecran = routeur.get_screen("figures")
        boutons = [
            w for w in _descendre(ecran)
            if isinstance(w, BoutonLarge) and w.text == "Supprimer"
        ]
        assert boutons, "bouton Supprimer attendu"
        boutons[0].dispatch("on_release")

    ecran = routeur.get_screen("figures")
    assert not _cartes(ecran), "plus aucune carte"
    textes = " ".join(_textes(ecran))
    assert "Aucune figure" in textes, textes[:200]


# ----------------------------------------------------------------------
# hors ligne : code + parcours + persistance
# ----------------------------------------------------------------------
def test_code_sans_dependance_reseau():
    vus = []
    for dossier, _sous, fichiers in os.walk(os.path.join(RACINE, "app")):
        if "__pycache__" in dossier:
            continue
        for nom in fichiers:
            if not nom.endswith(".py"):
                continue
            chemin = os.path.join(dossier, nom)
            with open(chemin, encoding="utf-8") as flux:
                source = flux.read()
            arbre = ast.parse(source)
            for noeud in ast.walk(arbre):
                if isinstance(noeud, ast.Import):
                    for alias in noeud.names:
                        if alias.name in _IMPORTS_INTERDITS:
                            vus.append((nom, alias.name))
                elif isinstance(noeud, ast.ImportFrom):
                    if noeud.module in _IMPORTS_INTERDITS:
                        vus.append((nom, noeud.module))
            assert "http://" not in source, f"URL reseau dans {nom}"
            assert "https://" not in source, f"URL reseau dans {nom}"
    assert not vus, f"imports reseau interdits : {vus}"


def test_ressources_katex_sans_reseau():
    with _ReseauCoupe():
        assert katex_html.ressources_disponibles()
        html = katex_html.html_document("$x^2$")
        assert "<html" in html.lower()
        assert "katex" in html.lower()
        assert "cdn" not in html.lower(), "aucun CDN externe"


def test_parcours_complet_hors_ligne():
    with _ReseauCoupe():
        app = _app()
        routeur = app.build()

        # menus et ecrans de lecture
        for nom in (
            "accueil", "objectifs", "chapitres", "espace_eleve",
            "pratique", "quiz", "jeux", "progression", "figures",
            "atelier_geo", "calculatrice",
        ):
            app.naviguer(nom)

        # une lecon
        premier = content_service.chapitres()[0]["lecons"][0]
        app.naviguer(
            "lecon", chapitre_id="ch1-nombres", lecon_id=premier["id"]
        )

        # un exercice auto-evalue
        db.executer(
            "DELETE FROM progression WHERE exercice_id = ?",
            ("ex-n1-1",),
        )
        app.naviguer("pratique_exercice", exercice_id="ex-n1-1")
        ecran_p = routeur.get_screen("pratique_exercice")
        evals = [
            w for w in _descendre(ecran_p)
            if type(w).__name__ == "BoutonEval"
        ]
        next(b for b in evals if b.reussi).dispatch("on_release")

        # un quiz complet
        app.naviguer("quiz_jeu", quiz_id="quiz-ch1")
        quiz = routeur.get_screen("quiz_jeu")
        for _ in range(len(quiz.questions)):
            quiz._repondre(quiz.questions[quiz.index]["reponse"])
            quiz._suivant()
        assert quiz.score == len(quiz.questions)

        # un jeu complet
        app.naviguer("jeu", jeu_id="calcul_mental")
        jeu = routeur.get_screen("jeu")
        for _ in range(jeu.manches):
            jeu._repondre(jeu.question["reponse"])
            jeu._suivant()
        assert jeu.score == jeu.manches

        # atelier : construire, exporter, enregistrer
        app.naviguer("atelier_geo")
        atelier = routeur.get_screen("atelier_geo")
        a = atelier.figure.ajouter_point(0, 0)
        b = atelier.figure.ajouter_point(6, 0)
        assert atelier._construire("mediatrice", [a.id, b.id])
        atelier.dossier_export = tempfile.mkdtemp(prefix="mathedux-p8-")
        atelier.export()
        atelier.enregistrer()
        app.naviguer("figures")
        assert figures_service.compte() >= 1

        # espace enseignant : banque, seance, calculatrice
        app.naviguer("banque")
        app.naviguer("seance")
        app.naviguer("calculatrice")

        # la progression reste lisible
        app.naviguer("progression")
        stats = progression_service.statistiques()
        assert stats["points"] == progression_service.points_total()

        db.executer(
            "DELETE FROM progression WHERE exercice_id = ?",
            ("ex-n1-1",),
        )

    # le patch reseau est bien retire
    import socket

    assert socket.getaddrinfo is not _bloquer
    assert socket.socket.connect is not _bloquer


def test_persistance_locale_sous_blocage():
    with _ReseauCoupe():
        db.set_pref("theme", "sombre")
        figures_service.enregistrer("Figure 100", _figure_demo(3))
        db.ajouter_activite("test", "hors ligne")

        # nouvelle connexion : les donnees vivent dans le fichier SQLite
        db.reinitialiser()
        try:
            assert db.pref("theme") == "sombre"
            noms = [f["nom"] for f in figures_service.lister()]
            assert "Figure 100" in noms, noms
            assert len(figures_service.charger("Figure 100")["points"]) == 3
            dernieres = db.activites(limit=1)
            assert dernieres[0]["titre"] == "hors ligne"
        finally:
            figures_service.supprimer("Figure 100")
            db.set_pref("theme", "clair")
