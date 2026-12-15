"""Tests Phase 11 : corrections d'interface Android (telephone reel).

Critere de fin : texte parasite du layout p4a retire, icônes lisibles
(police DejaVuSans embarquee), cartes du tableau de bord et des menus
visibles en 360x800, aucun texte qui wrap en colonne, glyphes couverts
par les polices embarquees, workflow de build qui nettoie main.xml.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p11-")
)

from app.components.carte import Carte
from app.components.police import police_icones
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


def _layout_recursif(widget):
    from kivy.uix.layout import Layout
    from kivy.uix.scrollview import ScrollView

    if isinstance(widget, ScrollView):
        widget.update_from_scroll()
    elif isinstance(widget, Layout):
        widget.do_layout()
    for enfant in list(widget.children):
        _layout_recursif(enfant)


def _ouvrir(nom, largeur=360, hauteur=800, **kwargs):
    """Dimensionne la fenetre, ouvre l'ecran et calcule le layout."""
    from kivy.core.window import Window

    Window.size = (largeur, hauteur)
    app = _app()
    routeur = app.build()
    routeur.size = (largeur, hauteur)
    app.naviguer(nom, **kwargs)
    ecran = routeur.get_screen(nom)
    ecran.size = (largeur, hauteur)
    _layout_recursif(ecran)
    return app, routeur, ecran


# ----------------------------------------------------------------------
# police d'icones embarquee
# ----------------------------------------------------------------------
def test_police_icones_embarquee():
    from kivy.uix.label import Label

    chemin = os.path.join(RACINE, "fonts", "DejaVuSans.ttf")
    assert os.path.isfile(chemin), chemin
    assert os.path.getsize(chemin) > 100_000, os.path.getsize(chemin)

    spec = open(
        os.path.join(RACINE, "buildozer.spec"), encoding="utf-8"
    ).read()
    ligne = [
        l for l in spec.splitlines() if l.startswith("source.include_exts")
    ]
    assert ligne and "ttf" in ligne[0], ligne

    # la regle globale <Label> pointe vers la police embarquee
    assert police_icones().endswith("DejaVuSans.ttf"), police_icones()
    assert os.path.isfile(police_icones()), police_icones()
    probe = Label(text="probe")
    assert "DejaVuSans" in probe.font_name, probe.font_name


def test_glyphes_sources_couverts_par_polices():
    """Tous les caracteres non-ASCII des sources app ont un glyphe."""
    import kivy
    from fontTools.ttLib import TTFont

    def cmap(path):
        pol = TTFont(path, lazy=True)
        jeu = set()
        for table in pol["cmap"].tables:
            jeu.update(table.cmap.keys())
        return jeu

    couvert = cmap(os.path.join(RACINE, "fonts", "DejaVuSans.ttf"))
    roboto = os.path.join(
        os.path.dirname(kivy.__file__), "data", "fonts", "Roboto-Regular.ttf"
    )
    if os.path.isfile(roboto):
        couvert |= cmap(roboto)

    manques = []
    for racine, sous, fichiers in os.walk(os.path.join(RACINE, "app")):
        if "__pycache__" in racine:
            continue
        for nom in fichiers:
            if not nom.endswith(".py"):
                continue
            with open(os.path.join(racine, nom), encoding="utf-8") as flux:
                source = flux.read()
            for ch in set(source):
                if ord(ch) > 126 and ord(ch) not in couvert:
                    manques.append((nom, f"U+{ord(ch):04X}", ch))
    assert not manques, manques


# ----------------------------------------------------------------------
# cartes du tableau de bord (360x800 : telephone courant)
# ----------------------------------------------------------------------
def test_cartes_accueil_visibles_etroit():
    from kivy.core.window import Window
    from kivy.metrics import dp
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label

    taille = Window.size
    try:
        _app, routeur, ecran = _ouvrir("accueil")

        cartes = [w for w in _descendre(ecran) if isinstance(w, Carte)]
        assert len(cartes) == 4, len(cartes)

        grilles = [
            w for w in _descendre(ecran) if isinstance(w, GridLayout)
        ]
        assert grilles, "grille d'acces absente"
        assert grilles[0].cols == 1, (
            "1 colonne attendue sur un telephone etroit"
        )

        for carte in cartes:
            assert carte.icone, carte.titre
            assert carte.titre, carte
            assert carte.sous_texte, carte.titre
            assert carte.width >= dp(300), (carte.titre, carte.width)
            assert carte.height >= dp(90), (carte.titre, carte.height)
            # aucun label de la carte ne wrap en colonne (largeur ~ nulle)
            for widget in _descendre(carte):
                if isinstance(widget, Label) and widget.text:
                    assert widget.width >= dp(30), (
                        carte.titre, widget.text, widget.width
                    )
            # titre + description tiennent dans la hauteur de la carte
            texte_bas = [
                w for w in _descendre(carte)
                if isinstance(w, Label)
                and w.text
                and w.size_hint_y is None
            ]
            total = sum(w.height for w in texte_bas)
            assert total <= carte.height, (
                carte.titre, total, carte.height
            )
    finally:
        Window.size = taille


def test_espaces_cartes_visibles_etroit():
    from kivy.core.window import Window
    from kivy.metrics import dp
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label

    taille = Window.size
    try:
        for nom, attendues in (("espace_eleve", 7), ("enseignant_menu", 7)):
            _app, routeur, ecran = _ouvrir(nom)
            cartes = [w for w in _descendre(ecran) if isinstance(w, Carte)]
            assert len(cartes) == attendues, (nom, len(cartes))
            grilles = [
                w for w in _descendre(ecran) if isinstance(w, GridLayout)
            ]
            assert grilles and grilles[0].cols == 1, (nom, grilles)
            for carte in cartes:
                assert carte.titre and carte.sous_texte and carte.icone, (
                    nom, carte.titre
                )
                assert carte.width >= dp(300), (nom, carte.titre, carte.width)
                for widget in _descendre(carte):
                    if isinstance(widget, Label) and widget.text:
                        assert widget.width >= dp(30), (
                            nom, carte.titre, widget.text, widget.width
                        )
    finally:
        Window.size = taille


def test_aucun_texte_en_colonne_360():
    """Aucun Label visible ne doit wrap caractère par caractère."""
    from kivy.core.window import Window
    from kivy.metrics import dp
    from kivy.uix.label import Label

    taille = Window.size
    parcours = (
        "accueil",
        "espace_eleve",
        "enseignant_menu",
        "chapitres",
        "pratique",
        "quiz",
        "jeux",
        "progression",
        "figures",
    )
    try:
        for nom in parcours:
            _app, routeur, ecran = _ouvrir(nom)
            for widget in _descendre(ecran):
                if (
                    isinstance(widget, Label)
                    and widget.text
                    and widget.opacity > 0
                ):
                    assert widget.width >= dp(20), (
                        nom, widget.text[:40], widget.width
                    )
            if hasattr(ecran, "_arreter_chrono"):
                ecran._arreter_chrono()
    finally:
        Window.size = taille


# ----------------------------------------------------------------------
# workflow : nettoyage du layout p4a (texte parasite)
# ----------------------------------------------------------------------
def test_workflow_nettoie_main_xml():
    chemin = os.path.join(
        RACINE, ".github", "workflows", "build-android.yml"
    )
    with open(chemin, encoding="utf-8") as flux:
        contenu = flux.read()
    # le step de patch cible bien le layout de l'activite sdl2
    assert "_sdl_common" in contenu, "chemin du layout p4a absent"
    assert "main.xml" in contenu, "nettoyage main.xml absent"
    assert "Hello World" in contenu, "cible du texte parasite absente"
    assert 'android:background="#0D1B2A"' in contenu, (
        "nouveau layout (fond theme) absent"
    )
