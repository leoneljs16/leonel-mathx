"""Tests Phase 4 : exercices auto-evalues, quiz notes, progression."""

import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p4-")
)

from app.components.texte import TextePedago, mise_en_forme
from app.database import db
from app.services import (
    content_service,
    progression_service,
    quiz_service,
)
from main import MathEduX6eApp


def _app():
    app = __import__("kivy.app", fromlist=["App"]).App.get_running_app()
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
    return [
        w.text for w in _descendre(ecran)
        if isinstance(w, TextePedago)
    ]


# --- contenu quiz -------------------------------------------------------
def test_quiz_contenu_valide():
    quiz = content_service.quiz()
    assert len(quiz) == 6, len(quiz)
    for z in quiz:
        assert len(z["questions"]) == 5, z["id"]
        assert z["chapitre"].startswith("ch")
        for question in z["questions"]:
            assert len(question["options"]) == 4, question
            assert 0 <= question["reponse"] < 4, question
            assert question["explication"], question
            # aucune formule ne doit rester en brut apres conversion
            for texte in (
                [question["q"]] + question["options"]
                + [question["explication"]]
            ):
                assert mise_en_forme(texte).find("$") == -1, texte
    # chaque chapitre a son quiz
    chapitres = {c["id"] for c in content_service.chapitres()}
    assert {z["chapitre"] for z in quiz} == chapitres


def test_quiz_points_accessibles():
    baremes = sum(
        int(re.match(r"(\d+)", e["bareme"]).group(1))
        for e in content_service.exercices()
    )
    quiz_points = sum(
        len(z["questions"]) for z in content_service.quiz()
    )
    palier_max = max(p for p, _n, _d in progression_service.BADGES)
    assert baremes + quiz_points >= palier_max, (
        baremes, quiz_points, palier_max
    )


# --- progression : auto-evaluation -------------------------------------
def test_evaluer_exercice_premiere_reussite_seule():
    db.executer(
        "DELETE FROM progression WHERE exercice_id = ?",
        ("ex-test-p4",),
    )
    premier = progression_service.evaluer_exercice(
        "ex-test-p4", True, 3
    )
    assert premier["points"] == 3, premier

    seconde = progression_service.evaluer_exercice(
        "ex-test-p4", True, 3
    )
    assert seconde["points"] == 0, "pas de points en double"

    echec = progression_service.evaluer_exercice(
        "ex-test-p4", False, 3
    )
    assert echec["points"] == 0

    assert progression_service.etats_exercices()["ex-test-p4"] == "reussi"
    assert progression_service.deja_reussi("ex-test-p4")

    db.executer(
        "DELETE FROM progression WHERE exercice_id = ?",
        ("ex-test-p4",),
    )


def test_badges_franchisement():
    assert progression_service.badge_gagne(0, 0) is None
    badge = progression_service.badge_gagne(4, 6)
    assert badge and badge["nom"] == "Premier pas"
    # premier franchi seulement
    badge = progression_service.badge_gagne(0, 100)
    assert badge and badge["points"] == 5
    assert progression_service.badge_gagne(6, 100)["points"] == 15


# --- quiz_service -------------------------------------------------------
def test_quiz_service_sur20():
    assert quiz_service.sur20(5, 5) == 20
    assert quiz_service.sur20(4, 5) == 16
    assert quiz_service.sur20(0, 5) == 0
    assert quiz_service.sur20(3, 0) == 0


def test_quiz_service_records_et_points():
    quiz_id = "quiz-test-p4"
    db.executer(
        "DELETE FROM quiz_resultats WHERE quiz_id = ?", (quiz_id,)
    )
    premier = quiz_service.enregistrer_resultat(quiz_id, 6, 6)
    assert premier["record"] is True
    assert premier["note"] == 20
    assert premier["points"] == 6, premier
    assert premier["badge"], "6 points franchissent le palier à 5"

    moins_bon = quiz_service.enregistrer_resultat(quiz_id, 4, 6)
    assert moins_bon["record"] is False
    assert moins_bon["points"] == 0, "record non battu = 0 point"

    # record conserve
    assert quiz_service.meilleur_score(quiz_id) == 6
    assert quiz_service.tentatives(quiz_id) == 2
    assert quiz_service.lister()[0]  # liste exploitable

    db.executer(
        "DELETE FROM quiz_resultats WHERE quiz_id = ?", (quiz_id,)
    )


# --- ecrans eleve -------------------------------------------------------
def test_ecran_pratique_liste_et_filtres():
    db.executer("DELETE FROM progression")
    app = _app()
    routeur = app.build()
    app.naviguer("pratique")
    ecran = routeur.get_screen("pratique")
    assert len(_cartes(ecran)) == 23

    ecran._filtrer_etat("Nouveaux")
    assert len(_cartes(ecran)) == 23
    ecran._filtrer_chapitre(
        next(
            lib for lib, cle in ecran._libelles_chapitres.items()
            if cle == "ch1-nombres"
        )
    )
    assert len(_cartes(ecran)) == 9, len(_cartes(ecran))


def test_ecran_pratique_exercice_auto_evaluation():
    app = _app()
    routeur = app.build()
    db.executer(
        "DELETE FROM progression WHERE exercice_id = ?", ("ex-n1-1",)
    )

    app.naviguer("pratique_exercice", exercice_id="ex-n1-1")
    ecran = routeur.get_screen("pratique_exercice")
    assert ecran.exercice_id == "ex-n1-1"

    boutons = [w for w in _descendre(ecran) if type(w).__name__ == "BoutonEval"]
    assert len(boutons) == 2, "auto-evaluation attendue"

    # « J'ai réussi » -> points + etat mis a jour
    bouton_reussi = next(b for b in boutons if b.reussi)
    bouton_reussi.dispatch("on_release")
    assert progression_service.etats_exercices().get("ex-n1-1") == "reussi"
    textes = _textes(ecran)
    assert any("point" in t for t in textes), textes[-3:]
    assert any("Réussi" in t for t in textes), textes[-4:]

    # filtre « Réussis » de la liste
    app.naviguer("pratique")
    liste = routeur.get_screen("pratique")
    liste._filtrer_etat("Réussis")
    assert len(_cartes(liste)) == 1, [c.titre for c in _cartes(liste)]

    db.executer(
        "DELETE FROM progression WHERE exercice_id = ?", ("ex-n1-1",)
    )


def test_ecran_quiz_liste():
    app = _app()
    routeur = app.build()
    app.naviguer("quiz")
    ecran = routeur.get_screen("quiz")
    cartes = _cartes(ecran)
    assert len(cartes) == 6, [c.titre for c in cartes]
    titres = " ".join(c.titre for c in cartes)
    assert "Chapitre 1" in titres and "Chapitre 6" in titres


def test_ecran_quiz_jeu_deroule_et_score():
    app = _app()
    routeur = app.build()
    db.executer(
        "DELETE FROM quiz_resultats WHERE quiz_id = ?", ("quiz-ch3",)
    )

    app.naviguer("quiz_jeu", quiz_id="quiz-ch3")
    ecran = routeur.get_screen("quiz_jeu")
    assert len(ecran.questions) == 5

    # 5 bonnes reponses
    for _ in range(5):
        bonne = ecran.questions[ecran.index]["reponse"]
        ecran._repondre(bonne)
        assert ecran._options[bonne].etat == "bon"
        ecran._suivant()

    textes = _textes(ecran)
    assert any("Nouveau record" in t for t in textes), textes[:4]
    assert any("20" in t and "/20" in t for t in textes), textes[:4]
    assert quiz_service.meilleur_score("quiz-ch3") == 5

    # reprise : 5 mauvaises reponses -> record conserve
    ecran.entrer()
    for _ in range(5):
        bonne = ecran.questions[ecran.index]["reponse"]
        ecran._repondre((bonne + 1) % 4)
        assert ecran._options[(bonne + 1) % 4].etat == "mauvais"
        ecran._suivant()
    assert quiz_service.meilleur_score("quiz-ch3") == 5
    assert quiz_service.tentatives("quiz-ch3") == 2

    db.executer(
        "DELETE FROM quiz_resultats WHERE quiz_id = ?", ("quiz-ch3",)
    )


def test_menu_eleve_sept_acces():
    app = _app()
    routeur = app.build()
    app.naviguer("espace_eleve")
    ecran = routeur.get_screen("espace_eleve")
    titres = [c.titre for c in _cartes(ecran)]
    assert len(titres) == 7, titres
    assert "M'exercer" in titres
    assert "Quiz notés" in titres
    assert "Atelier géométrie" in titres
    assert "Jeux" in titres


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
