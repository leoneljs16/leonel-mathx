"""Tests Phase 9 : suite elargie — sources, contenus, workflows,
tailles d'ecran, performances et polices.

Critere de fin : ``tests.yml`` vert + suite de tests elargie (perf,
tailles d'ecran, polices) sans regressions.
"""

import glob
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p9-")
)

import yaml

from app.components.carte import Carte
from app.math_renderer import katex_html
from app.math_renderer.native import convertir
from app.screens.base import BoutonLarge, BoutonSelection
from app.services import content_service, jeux_service
from main import MathEduX6eApp

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def _sources_app():
    """Tous les fichiers .py de main.py, app/ et tests/."""
    chemins = [os.path.join(RACINE, "main.py")]
    for racine, sous, fichiers in os.walk(os.path.join(RACINE, "app")):
        if "__pycache__" in racine:
            continue
        chemins += [
            os.path.join(racine, f) for f in fichiers if f.endswith(".py")
        ]
    for fichier in os.listdir(os.path.join(RACINE, "tests")):
        if fichier.endswith(".py"):
            chemins.append(os.path.join(RACINE, "tests", fichier))
    return sorted(chemins)


def _json_contenu():
    return sorted(
        glob.glob(os.path.join(RACINE, "app", "content", "**", "*.json"),
                  recursive=True)
    )


def _layout_recursif(widget):
    from kivy.uix.layout import Layout
    from kivy.uix.scrollview import ScrollView

    if isinstance(widget, ScrollView):
        # taille le viewport (size_hint) de facon synchrone
        widget.update_from_scroll()
    elif isinstance(widget, Layout):
        widget.do_layout()
    for enfant in list(widget.children):
        _layout_recursif(enfant)


# ----------------------------------------------------------------------
# validation : sources, contenus, workflows
# ----------------------------------------------------------------------
def test_sources_compilent():
    echecs = []
    for chemin in _sources_app():
        with open(chemin, encoding="utf-8") as flux:
            source = flux.read()
        try:
            compile(source, chemin, "exec")
        except SyntaxError as exc:
            echecs.append(f"{chemin}: {exc}")
    assert not echecs, echecs


def test_json_contenu_valides():
    fichiers = _json_contenu()
    assert len(fichiers) == 20, [os.path.basename(f) for f in fichiers]
    donnees = {}
    for chemin in fichiers:
        with open(chemin, encoding="utf-8") as flux:
            donnees[os.path.relpath(chemin, RACINE)] = json.load(flux)

    chapitres = [
        k for k in donnees if k.startswith("app/content/chapitres/")
    ]
    assert len(chapitres) == 6, chapitres
    quiz = donnees["app/content/quiz.json"]["quiz"]
    assert len(quiz) == 6 and all(q.get("questions") for q in quiz)
    jeux = [
        k for k in donnees if k.startswith("app/content/jeux/")
    ]
    assert len(jeux) == 4, jeux
    figures = [
        k for k in donnees if k.startswith("app/content/figures/")
    ]
    assert len(figures) == 7, figures
    exercices = donnees["app/content/exercices.json"]
    assert exercices, "banque d'exercices vide"
    assert donnees["app/content/intro.json"]["objectifs"]


def test_workflows_yaml_valides():
    fichiers = sorted(
        glob.glob(os.path.join(RACINE, ".github", "workflows", "*.yml"))
    )
    assert len(fichiers) >= 3, fichiers
    noms = []
    for chemin in fichiers:
        with open(chemin, encoding="utf-8") as flux:
            donnees = yaml.safe_load(flux)
        assert isinstance(donnees, dict), chemin
        assert donnees.get("jobs"), chemin
        noms.append(donnees.get("name") or os.path.basename(chemin))
    assert len(set(noms)) == len(noms), noms
    # le critere de la phase 9 : le workflow de tests existe
    assert any(
        os.path.basename(f) == "tests.yml" for f in fichiers
    ), "workflow tests.yml absent"


# ----------------------------------------------------------------------
# tailles d'ecran (petit telephone -> grand ecran)
# ----------------------------------------------------------------------
def test_petites_et_grandes_fenetres():
    from kivy.core.window import Window
    from kivy.metrics import dp

    taille_originale = Window.size
    premier = content_service.chapitres()[0]["lecons"][0]
    parcours = (
        ("accueil", {}),
        ("objectifs", {}),
        ("chapitres", {}),
        ("chapitre", {"chapitre_id": "ch1-nombres"}),
        (
            "lecon",
            {"chapitre_id": "ch1-nombres", "lecon_id": premier["id"]},
        ),
        ("espace_eleve", {}),
        ("espace_enseignant", {}),
        ("pratique", {}),
        ("quiz", {}),
        ("quiz_jeu", {"quiz_id": "quiz-ch1"}),
        ("jeux", {}),
        ("jeu", {"jeu_id": "calcul_mental"}),
        ("progression", {}),
        ("banque", {}),
        ("seance", {}),
        ("calculatrice", {}),
        ("atelier_geo", {}),
        ("figures", {}),
    )
    try:
        for largeur, hauteur in (
            (320, 568),
            (360, 800),
            (412, 915),
            (720, 1280),
            (1280, 800),
        ):
            Window.size = (largeur, hauteur)
            app = _app()
            routeur = app.build()
            routeur.size = (largeur, hauteur)
            for nom, kwargs in parcours:
                app.naviguer(nom, **kwargs)
                ecran = routeur.get_screen(nom)
                ecran.size = (largeur, hauteur)
                _layout_recursif(ecran)
                for widget in _descendre(ecran):
                    assert widget.width == widget.width, (
                        f"NaN width sur {widget} ({nom})"
                    )
                    assert widget.height == widget.height, (
                        f"NaN height sur {widget} ({nom})"
                    )
                    assert widget.width >= 0 and widget.height >= 0, (
                        f"taille negative sur {widget} ({nom})"
                    )
                for widget in _descendre(ecran):
                    if isinstance(
                        widget, (BoutonLarge, BoutonSelection, Carte)
                    ):
                        assert widget.width > 0, (nom, widget, widget.width)
                        assert widget.height > 0, (nom, widget)
                assert ecran._scroll.width > 0
                assert ecran._scroll.height > 0
                if hasattr(ecran, "_arreter_chrono"):
                    ecran._arreter_chrono()

            # l'atelier reste utilisable sur les deux tailles
            atelier = routeur.get_screen("atelier_geo")
            assert atelier.vue.height >= dp(300), atelier.vue.height
            barres = [
                w for w in _descendre(atelier)
                if w.__class__.__name__ == "ScrollView"
                and getattr(w, "do_scroll_x", False)
                and getattr(w, "do_scroll_y", True) is False
            ]
            assert barres, "barre d'outils horizontale attendue"
            assert all(abs(b.height - dp(50)) < 1 for b in barres)
    finally:
        Window.size = taille_originale


# ----------------------------------------------------------------------
# performances (budgets larges : non-regression, pas un bench)
# ----------------------------------------------------------------------
def test_perf_constructions_et_jeux():
    from app.geometry import constructions
    from app.geometry.model import Figure

    debut = time.perf_counter()
    for _ in range(200):
        fig = Figure()
        a = fig.ajouter_point(0.0, 0.0)
        b = fig.ajouter_point(10.0, 0.0)
        constructions.mediatrice(fig, a.id, b.id)
        fig.deplacer(a.id, 3.0, 1.0)  # resolution des contraintes
    duree_constructions = time.perf_counter() - debut
    assert duree_constructions < 5.0, duree_constructions

    debut = time.perf_counter()
    for _ in range(100):
        jeux_service.generer("calcul_mental")
        jeux_service.generer("bataille")
    duree_jeux = time.perf_counter() - debut
    assert duree_jeux < 5.0, duree_jeux


def test_perf_repli_toutes_formules():
    fichiers = _json_contenu()
    texte = ""
    for chemin in fichiers:
        with open(chemin, encoding="utf-8") as flux:
            texte += flux.read()
    formules = re.findall(r"\$([^$\n]+)\$", texte)
    assert len(formules) >= 300, len(formules)

    debut = time.perf_counter()
    for formule in formules:
        convertir(formule)
    duree = time.perf_counter() - debut
    assert duree < 5.0, f"{len(formules)} formules en {duree:.2f}s"


# ----------------------------------------------------------------------
# polices
# ----------------------------------------------------------------------
def test_polices_katex_coherentes():
    www = katex_html.WWW
    css = os.path.join(www, "katex.min.css")
    with open(css, encoding="utf-8") as flux:
        contenu = flux.read()
    references = set(re.findall(r"url\((fonts/[^)]+?\.woff2)\)", contenu))
    dossier = os.path.join(www, "fonts")
    presentes = {
        f"fonts/{nom}"
        for nom in os.listdir(dossier)
        if nom.endswith(".woff2")
    }
    assert len(references) >= 10, references
    assert presentes == references, (
        f"CSS/polices desynchronises : "
        f"sans fichier={presentes - references}, "
        f"sans reference={references - presentes}"
    )
    # aucune police externe (ttf/otf) n'est referencée par l'application
    for chemin in _sources_app():
        with open(chemin, encoding="utf-8") as flux:
            source = flux.read()
        for trouve in re.findall(r"font_name\s*=\s*['\"]([^'\"]+)['\"]",
                                 source):
            assert trouve.lower().endswith(
                (".ttf", ".otf")
            ) is False or os.path.isfile(
                os.path.join(RACINE, trouve)
            ), (chemin, trouve)
