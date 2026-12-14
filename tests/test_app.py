"""Tests de l'interface MATH-EduX6e (tete : Kivy, sans appareil)."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-tests-")
)

from kivy.app import App

from app.components.bloc_view import construire, conteneur
from app.components.carte import Carte
from app.components.figure_view import FigureView
from app.components.texte import mise_en_forme
from app.core.theme import THEME
from app.services import auth_service, content_service, progression_service
from main import MathEduX6eApp


def _app():
    """App Kivy instanciee (sans run) pour que les KV aient 'app'."""
    app = App.get_running_app()
    if app is None:
        app = MathEduX6eApp()
    return app


def _routeur():
    return _app().build()


def _cartes(ecran):
    trouvees = []

    def marcher(widget):
        for enfant in widget.children:
            if isinstance(enfant, Carte):
                trouvees.append(enfant)
            marcher(enfant)

    marcher(ecran)
    return trouvees


# --- mise en forme -----------------------------------------------------
def test_mise_en_forme_gras():
    assert mise_en_forme("**bonjour**") == "[b]bonjour[/b]"


def test_mise_en_forme_math_inline():
    assert mise_en_forme("compte $1+2$ fois") == "compte 1+2 fois"


def test_mise_en_forme_echappe_accolades():
    # Les crochets geometriques [EF] ne doivent pas casser le markup Kivy
    sortie = mise_en_forme("segment $[EF]$ du plan")
    assert "[EF]" not in sortie
    assert "&bl;EF&br;" in sortie, sortie


def test_mise_en_forme_sans_double_escapement():
    sortie = mise_en_forme("texte & [ET] **gras**")
    assert sortie.count("&amp;") == 1, sortie
    assert "[b]gras[/b]" in sortie


# --- thème -------------------------------------------------------------
def test_theme_basculer():
    mode_avant = THEME.mode
    THEME.basculer()
    assert THEME.mode != mode_avant
    THEME.set_mode(mode_avant)
    assert THEME.mode == mode_avant


# --- authentification enseignant --------------------------------------
def test_auth_mot_de_passe_local():
    auth_service.reinitialiser()
    assert not auth_service.mot_de_passe_defini()
    assert not auth_service.verifier("secret")

    auth_service.definir_mot_de_passe("1234")
    assert auth_service.mot_de_passe_defini()
    assert auth_service.verifier("1234")
    assert not auth_service.verifier("0000")
    assert not auth_service.verifier("")
    auth_service.reinitialiser()


def test_auth_longueur_minimum():
    auth_service.reinitialiser()
    try:
        auth_service.definir_mot_de_passe("ab")
    except ValueError:
        pass
    else:
        raise AssertionError("mot de passe trop court accepte")
    auth_service.reinitialiser()


# --- routeur -----------------------------------------------------------
def test_routeur_navigation_et_retour():
    app = _app()
    routeur = app.build()
    assert routeur.current == "accueil"

    app.naviguer("chapitres")
    assert routeur.current == "chapitres"
    assert routeur.profondeur == 1

    app.naviguer("progression")
    assert routeur.current == "progression"
    assert routeur.profondeur == 2

    assert app.retour() is True
    assert routeur.current == "chapitres"
    assert app.retour() is True
    assert routeur.current == "accueil"


def test_routeur_ecran_inconnu():
    routeur = _routeur()
    try:
        routeur.naviguer("existe_pas")
    except KeyError:
        pass
    else:
        raise AssertionError("ecran inconnu accepte")


# --- ecrans ------------------------------------------------------------
def test_accueil_quatre_cartes():
    app = _app()
    routeur = app.build()
    app.naviguer("accueil")
    ecran = routeur.get_screen("accueil")
    cartes = _cartes(ecran)
    assert len(cartes) == 4, [c.titre for c in cartes]
    titres = {c.titre for c in cartes}
    assert "Mes cours" in titres
    assert "Espace enseignant" in titres


def test_chapitres_six_cartes():
    app = _app()
    routeur = app.build()
    app.naviguer("chapitres")
    ecran = routeur.get_screen("chapitres")
    cartes = _cartes(ecran)
    assert len(cartes) == 6, [c.titre for c in cartes]


def test_lecon_affichee():
    app = _app()
    routeur = app.build()
    premier = content_service.chapitres()[0]["lecons"][0]
    app.naviguer("lecon", chapitre_id="ch1-nombres", lecon_id=premier["id"])
    ecran = routeur.get_screen("lecon")
    assert ecran.barre.titre.startswith("Chapitre 1")
    # un contenu riche : plusieurs blocs pedagogiques rendus
    from app.components.texte import TextePedago

    labels = [
        w for w in _descendre(ecran.contenu)
        if isinstance(w, TextePedago)
    ]
    assert len(labels) >= 4, len(labels)


def test_chapitre_detail():
    app = _app()
    routeur = app.build()
    app.naviguer("chapitre", chapitre_id="ch1-nombres")
    ecran = routeur.get_screen("chapitre")
    cartes = _cartes(ecran)
    # 8 lecons + bilan eventuel
    assert len(cartes) == 8, len(cartes)


def _descendre(widget):
    sortie = []
    for enfant in widget.children:
        sortie.append(enfant)
        sortie.extend(_descendre(enfant))
    return sortie


def test_espaces_et_login():
    app = _app()
    routeur = app.build()
    app.naviguer("espace_eleve")
    ecran = routeur.get_screen("espace_eleve")
    assert len(_cartes(ecran)) == 6, [c.titre for c in _cartes(ecran)]

    auth_service.reinitialiser()
    app.naviguer("espace_enseignant")
    login = routeur.get_screen("espace_enseignant")
    from app.screens.base import ChampSaisie

    champs = [
        w for w in _descendre(login) if isinstance(w, ChampSaisie)
    ]
    assert len(champs) == 2, "formulaire de creation attendu"

    # Creation du mot de passe puis menu enseignant
    from app.components.texte import TextePedago

    champs[0].text = "1234"
    champs[1].text = "1234"
    login._definir(champs[0], champs[1], TextePedago(""))
    assert routeur.current == "enseignant_menu"
    menu = routeur.get_screen("enseignant_menu")
    assert len(_cartes(menu)) == 7, [c.titre for c in _cartes(menu)]
    # L'ecran de login ne reste pas dans l'historique
    assert "espace_enseignant" not in routeur._historique
    auth_service.reinitialiser()


def test_objectifs_et_progression():
    app = _app()
    routeur = app.build()
    app.naviguer("objectifs")
    ecran = routeur.get_screen("objectifs")
    from app.components.texte import TextePedago

    textes = [
        w.text for w in _descendre(ecran)
        if isinstance(w, TextePedago)
    ]
    assert any("Composante I" in t for t in textes), textes[:3]

    app.naviguer("progression")
    prog = routeur.get_screen("progression")
    stats = progression_service.statistiques()
    assert stats["exercices"] == 0  # fresh DB dans les tests


# --- contenus pedagogiques --------------------------------------------
def test_toutes_lecons_se_construisent():
    nb = 0
    for chapitre in content_service.chapitres():
        for lecon in chapitre["lecons"]:
            widgets = construire(lecon["blocs"])
            assert widgets, f"aucun widget: {lecon['id']}"
            nb += len(widgets)
    assert nb >= 90, nb


def test_tous_exercices_se_construisent():
    for exercice in content_service.exercices():
        enonce = construire(exercice["enonce"])
        corriges = construire(exercice["corriges"])
        assert enonce, exercice["id"]
        assert corriges, exercice["id"]


def test_toutes_figures_se_dessinent():
    import glob

    fichiers = glob.glob(
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "app", "content", "figures", "*.json",
        )
    )
    assert len(fichiers) == 7, len(fichiers)
    for fichier in fichiers:
        figure_id = os.path.basename(fichier)[:-5]
        donnees = content_service.figure(figure_id)
        vue = FigureView(donnees)
        vue.size = (360, 280)
        assert vue.height > 0, figure_id
        # un second redimensionnement ne doit pas planter
        vue.size = (300, 240)


def test_conteneur_hauteur_auto():
    blocs = [
        {"type": "paragraphe", "texte": "Premier paragraphe."},
        {"type": "paragraphe", "texte": "Second paragraphe."},
    ]
    boite = conteneur(blocs)
    assert len(boite.children) == 2
    assert boite.size_hint_y is None


def _run_all():
    failures = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:
                failures.append(name)
                print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
