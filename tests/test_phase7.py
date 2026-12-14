"""Tests Phase 7 : quiz chronometres et 4 jeux interactifs.

Criteres de fin : quiz + 4 jeux jouables — generation de questions,
correction, chrono, scores et records en base (sans points de
progression).
"""

import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p7-")
)

from app.database import db
from app.screens.base import BoutonLarge
from app.services import (
    content_service,
    jeux_service,
    progression_service,
    quiz_service,
)
from main import MathEduX6eApp


def _app():
    from kivy.app import App

    app = App.get_running_app()
    if app is None:
        app = MathEduX6eApp()
    return app


def _routeur():
    return _app().build()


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


def _boutons(ecran):
    return [w for w in _descendre(ecran) if isinstance(w, BoutonLarge)]


def _parse_latex_fraction(texte):
    m = re.search(r"dfrac\{(\d+)\}\{(\d+)\}", texte)
    assert m, texte
    return int(m.group(1)), int(m.group(2))


# ----------------------------------------------------------------------
# contenus
# ----------------------------------------------------------------------
def test_contenu_jeux_present():
    jeux = content_service.jeux()
    assert [j["id"] for j in jeux] == [
        "bataille",
        "calcul_mental",
        "fractions",
        "suites",
    ], [j["id"] for j in jeux]
    for cfg in jeux:
        for cle in ("titre", "icone", "description", "manches"):
            assert cfg.get(cle), (cfg.get("id"), cle)
        assert cfg["manches"] >= 5, cfg["id"]

    fractions = content_service.jeu("fractions")
    assert len(fractions["banque"]) >= 10
    for entree in fractions["banque"]:
        na, da = map(int, entree["a"].split("/"))
        nb, db_ = map(int, entree["b"].split("/"))
        assert na * db_ != nb * da, entree
        assert entree["explication"], entree

    suites = content_service.jeu("suites")
    assert len(suites["banque"]) >= 10
    for entree in suites["banque"]:
        assert len(entree["suite"]) >= 3, entree
        assert len(entree["options"]) == 4, entree
        assert len(set(entree["options"])) == 4, entree
        assert 0 <= entree["reponse"] < 4, entree
        assert entree["explication"], entree

    for jeu_id in ("bataille", "calcul_mental"):
        assert content_service.jeu(jeu_id).get("gen"), jeu_id


def test_content_service_jeux():
    cfg = content_service.jeu("calcul_mental")
    assert cfg["titre"] == "Défi de calcul mental"
    try:
        content_service.jeu("inconnu")
        raise AssertionError("KeyError attendu pour un jeu inconnu")
    except KeyError:
        pass
    liste = jeux_service.lister()
    assert len(liste) == 4, len(liste)
    for item in liste:
        assert "meilleur" in item and "tentatives" in item, item["id"]
        assert item["manches"] >= 5, item["id"]


# ----------------------------------------------------------------------
# generation des questions
# ----------------------------------------------------------------------
def test_calcul_mental_generation():
    motif = re.compile(r"^(\d+) ([+−×÷]) (\d+) = \?$")
    operations = set()
    for _ in range(40):
        q = jeux_service.generer("calcul_mental")
        assert q["type"] == "choix", q
        m = motif.match(q["enonce"])
        assert m, q["enonce"]
        a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
        operations.add(op)
        attendu = {"+": a + b, "−": a - b, "×": a * b, "÷": a // b}[op]
        assert attendu >= 0, q
        assert len(q["options"]) == 4, q
        assert len(set(q["options"])) == 4, q
        assert 0 <= q["reponse"] < 4, q
        assert int(q["options"][q["reponse"]]) == attendu, q
        assert q["explication"].endswith(f"= {attendu}"), q
    assert len(operations) >= 3, operations


def test_bataille_generation():
    decimales_vues = False
    for _ in range(40):
        q = jeux_service.generer("bataille")
        assert q["type"] == "gauche_droite", q
        assert len(q["options"]) == 2, q
        assert q["options"][0] != q["options"][1], q
        gauche = float(q["options"][0].replace(",", "."))
        droite = float(q["options"][1].replace(",", "."))
        attendu = 0 if gauche > droite else 1
        assert q["reponse"] == attendu, q
        grand = jeux_service._fmt(max(gauche, droite))
        assert grand in q["explication"], q
        if "," in q["options"][0] or "," in q["options"][1]:
            decimales_vues = True
    assert decimales_vues, "aucune decimale observee en 40 tirages"


def test_fractions_generation():
    banque = content_service.jeu("fractions")["banque"]
    for i in range(len(banque)):
        autres = [j for j in range(len(banque)) if j != i]
        q = jeux_service.generer("fractions", exclusion=autres)
        assert q["index"] == i, q
        attendus = {
            jeux_service._latex_fraction(banque[i]["a"]),
            jeux_service._latex_fraction(banque[i]["b"]),
        }
        assert set(q["options"]) == attendus, q
        # le bon choix designe bien la plus grande fraction
        n1, d1 = _parse_latex_fraction(q["options"][q["reponse"]])
        n2, d2 = _parse_latex_fraction(q["options"][1 - q["reponse"]])
        assert n1 * d2 > n2 * d1, q
        assert q["explication"] == banque[i]["explication"], q
        assert q["type"] == "gauche_droite"


def test_suites_generation():
    banque = content_service.jeu("suites")["banque"]
    for i in range(len(banque)):
        autres = [j for j in range(len(banque)) if j != i]
        q = jeux_service.generer("suites", exclusion=autres)
        entree = banque[i]
        correct = entree["options"][entree["reponse"]]
        assert q["index"] == i, q
        assert q["options"][q["reponse"]] == jeux_service._fmt(correct), q
        assert len(q["options"]) == 4, q
        assert len(set(q["options"])) == 4, q
        attendu_enonce = (
            ", ".join(jeux_service._fmt(v) for v in entree["suite"])
            + ", … ?"
        )
        assert q["enonce"] == attendu_enonce, q
        assert q["explication"] == entree["explication"], q


def test_sans_repetition_dans_la_partie():
    banque = content_service.jeu("fractions")["banque"]
    n = len(banque)
    vus = []
    for _ in range(n):
        q = jeux_service.generer("fractions", exclusion=vus)
        vus.append(q["index"])
    assert sorted(vus) == list(range(n)), vus
    # banque epuisee : on repart sans erreur
    q = jeux_service.generer("fractions", exclusion=vus)
    assert 0 <= q["index"] < n, q


# ----------------------------------------------------------------------
# chronometre des quiz
# ----------------------------------------------------------------------
def test_chrono_quiz_configuration():
    quiz = content_service.quiz()
    assert len(quiz) == 6, len(quiz)
    for z in quiz:
        assert z.get("chrono") == 30, z["id"]
        assert quiz_service.chrono(z["id"]) == 30, z["id"]


def test_chrono_quiz_decompte_et_expiration():
    app = _app()
    routeur = app.build()
    app.naviguer("quiz_jeu", quiz_id="quiz-ch1")
    ecran = routeur.get_screen("quiz_jeu")
    assert ecran._horloge is not None, "horloge attendue (chrono 30 s)"
    assert ecran._chrono_reste == 30
    assert ecran._tiquer(None) is True
    assert ecran._chrono_reste == 29

    # quitter l'ecran : le prochain tic desactive l'horloge
    routeur.naviguer("accueil")
    assert ecran._tiquer(None) is False
    assert ecran._horloge is None

    # retour au quiz : nouvelle horloge, puis temps ecoule
    app.naviguer("quiz_jeu", quiz_id="quiz-ch1")
    assert ecran._horloge is not None
    ecran._chrono_reste = 1
    assert ecran._tiquer(None) is False
    assert ecran._horloge is None
    assert ecran._repondu, "auto-validation attendue a 0"
    assert ecran.score == 0, "aucun point sur expiration"
    bonne = ecran.questions[0]["reponse"]
    assert ecran._options[bonne].etat == "bon"
    texte = " ".join(_textes(ecran))
    assert "Temps" in texte, texte[:200]
    suivant = [b for b in _boutons(ecran) if "suivante" in b.text]
    assert suivant, "bouton de passage attendu"


def test_chrono_quiz_sans_chrono():
    app = _app()
    routeur = app.build()
    app.naviguer("quiz_jeu", quiz_id="quiz-ch2")
    ecran = routeur.get_screen("quiz_jeu")
    assert ecran._horloge is not None
    try:
        content_service.quiz_par_id("quiz-ch2")["chrono"] = None
        ecran.entrer(quiz_id="quiz-ch2")
        assert ecran._horloge is None, "sans chrono, pas d'horloge"
        assert ecran._label_chrono.text == ""
        assert ecran._tiquer(None) is False
        assert ecran._horloge is None
        assert not ecran._repondu, "pas d'expiration sans chrono"
    finally:
        content_service.vider_cache()


# ----------------------------------------------------------------------
# chronometre des jeux
# ----------------------------------------------------------------------
def test_chrono_jeu_expiration():
    app = _app()
    routeur = app.build()
    app.naviguer("jeu", jeu_id="calcul_mental")
    ecran = routeur.get_screen("jeu")
    assert ecran.jeu_id == "calcul_mental"
    assert ecran.cfg.get("chrono") == 15
    assert ecran._horloge is not None, "horloge attendue (15 s)"
    ecran._chrono_reste = 1
    assert ecran._tiquer(None) is False
    assert ecran._horloge is None
    assert ecran._repondu, "auto-validation attendue a 0"
    assert ecran.score == 0, "aucun point sur expiration"
    texte = " ".join(_textes(ecran))
    assert "Temps" in texte, texte[:200]
    bonne = ecran.question["reponse"]
    assert ecran._options[bonne].etat == "bon"
    assert all(o.etat for o in ecran._options), "toutes options etatees"
    suivant = [b for b in _boutons(ecran) if "Manche suivante" in b.text]
    assert suivant, "bouton de passage attendu"


# ----------------------------------------------------------------------
# parties completes + records
# ----------------------------------------------------------------------
def test_jeu_bataille_partie():
    app = _app()
    routeur = app.build()
    app.naviguer("jeu", jeu_id="bataille")
    ecran = routeur.get_screen("jeu")
    assert ecran.question["type"] == "gauche_droite"
    assert len(ecran._options) == 2
    for _ in range(ecran.manches):
        ecran._repondre(ecran.question["reponse"])
        ecran._suivant()
    assert ecran.score == ecran.manches, ecran.score
    assert ecran.manches == 10
    assert jeux_service.meilleur_score("bataille") == 10
    texte = " ".join(_textes(ecran))
    assert "Meilleur score" in texte, texte[:200]
    assert "Nouveau record" in texte, texte[:200]


def test_jeu_calcul_partie_complete():
    avant = progression_service.points_total()
    app = _app()
    routeur = app.build()
    app.naviguer("jeu", jeu_id="calcul_mental")
    ecran = routeur.get_screen("jeu")
    assert ecran.manches == 10
    for i in range(ecran.manches):
        bonne = ecran.question["reponse"]
        if i == 1:  # une manche fausse volontairement
            ecran._repondre((bonne + 1) % 4)
        else:
            ecran._repondre(bonne)
        ecran._suivant()
    assert ecran.score == 9, ecran.score
    assert jeux_service.meilleur_score("calcul_mental") == 9
    assert progression_service.points_total() == avant, (
        "les jeux n'ajoutent aucun point de progression"
    )
    texte = " ".join(_textes(ecran))
    assert "Meilleur score" in texte, texte[:200]


def test_jeu_fractions_partie():
    app = _app()
    routeur = app.build()
    app.naviguer("jeu", jeu_id="fractions")
    ecran = routeur.get_screen("jeu")
    assert ecran.manches == 8
    vus = []
    for _ in range(ecran.manches):
        q = ecran.question
        assert all("dfrac" in o for o in q["options"]), q
        vus.append(q["index"])
        ecran._repondre(q["reponse"])
        ecran._suivant()
    assert ecran.score == 8, ecran.score
    assert len(set(vus)) == len(vus), "pas de repetition dans la partie"
    assert all(0 <= i < 14 for i in vus), vus
    assert jeux_service.meilleur_score("fractions") == 8


def test_jeu_suites_partie():
    app = _app()
    routeur = app.build()
    app.naviguer("jeu", jeu_id="suites")
    ecran = routeur.get_screen("jeu")
    assert ecran.manches == 8
    for _ in range(ecran.manches):
        q = ecran.question
        assert q["type"] == "choix", q
        assert q["enonce"].endswith(", … ?"), q["enonce"]
        assert len(q["options"]) == 4, q
        assert not any("$" in o for o in q["options"]), q
        ecran._repondre(q["reponse"])
        ecran._suivant()
    assert ecran.score == 8, ecran.score
    assert jeux_service.meilleur_score("suites") == 8


def test_jeu_records_et_activites():
    avant = progression_service.points_total()
    db.executer("DELETE FROM jeux_scores WHERE jeu_id = ?", ("suites",))
    r1 = jeux_service.enregistrer_score("suites", 5, 8)
    assert r1["record"] is True and r1["meilleur"] == 5, r1
    r2 = jeux_service.enregistrer_score("suites", 3, 8)
    assert r2["record"] is False and r2["meilleur"] == 5, r2
    r3 = jeux_service.enregistrer_score("suites", 7, 8)
    assert r3["record"] is True and r3["meilleur"] == 7, r3
    assert jeux_service.tentatives("suites") == 3
    assert progression_service.points_total() == avant, (
        "les jeux n'ajoutent aucun point de progression"
    )
    activites = db.requeter(
        "SELECT COUNT(*) AS n FROM activites WHERE details = ?",
        ("suites",),
    )
    assert activites[0]["n"] >= 3, activites


# ----------------------------------------------------------------------
# ecrans + navigation
# ----------------------------------------------------------------------
def test_jeux_liste():
    app = _app()
    routeur = app.build()
    app.naviguer("jeux")
    ecran = routeur.get_screen("jeux")
    cartes = _cartes(ecran)
    titres = [c.titre for c in cartes]
    assert set(titres) == {
        "Bataille des nombres",
        "Défi de calcul mental",
        "Course aux fractions",
        "Suites logiques",
    }, titres
    # affichage : l'ordre des enfants Kivy est l'inverse de l'insertion
    assert titres == list(reversed([
        "Bataille des nombres",
        "Défi de calcul mental",
        "Course aux fractions",
        "Suites logiques",
    ])), titres
    for carte in cartes:
        assert "Record" in carte.sous_texte, carte.sous_texte


def test_navigation_jeux():
    app = _app()
    routeur = app.build()
    app.naviguer("jeux")
    assert routeur.current == "jeux"

    app.naviguer("jeu", jeu_id="suites")
    ecran = routeur.get_screen("jeu")
    assert ecran.name == "jeu"
    assert ecran.jeu_id == "suites"
    assert ecran.cfg["id"] == "suites"

    # retour via la fleche de la barre
    assert app.retour() is True
    assert routeur.current == "jeux"

    # la carte « Jeux » du menu eleve ouvre le menu
    app.naviguer("espace_eleve")
    cartes = _cartes(routeur.get_screen("espace_eleve"))
    titres = [c.titre for c in cartes]
    assert len(titres) == 7, titres
    assert "Jeux" in titres, titres
    carte_jeux = [c for c in cartes if c.titre == "Jeux"][0]
    carte_jeux.dispatch("on_release")
    assert routeur.current == "jeux"
