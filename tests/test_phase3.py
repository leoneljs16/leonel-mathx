"""Tests Phase 3 : banque, preparation de seance, export PDF, calculatrice."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p3-")
)

from app.components.texte import TextePedago
from app.services import (
    calculatrice_service,
    content_service,
    pdf_service,
    seance_service,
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


# --- calculatrice (service) --------------------------------------------
def test_calculatrice_priorites():
    c = calculatrice_service.Calculatrice()
    for chiffre in "2":
        c.chiffre(chiffre)
    c.operateur("+")
    c.chiffre("3")
    c.operateur("×")
    c.chiffre("4")
    assert c.egal() == "14", "2 + 3 x 4 doit valoir 14 (priorite)"


def test_calculatrice_calcul_simple():
    c = calculatrice_service.Calculatrice()
    c.chiffre("5")
    c.operateur("+")
    c.chiffre("3")
    assert c.egal() == "8"
    # expression lisible pendant la saisie
    c.chiffre("1")
    c.chiffre("2")
    c.operateur("+")
    c.chiffre("5")
    assert c.expression == "12 + 5", c.expression
    assert c.egal() == "17"


def test_calculatrice_division_par_zero():
    c = calculatrice_service.Calculatrice()
    c.chiffre("5")
    c.operateur("÷")
    c.chiffre("0")
    assert c.egal() == calculatrice_service.ERREUR
    # apres erreur, la saisie repart proprement
    assert c.chiffre("7") == "7"


def test_calculatrice_operations_unaires():
    c = calculatrice_service.Calculatrice()
    c.chiffre("4")
    assert c.carre() == "16"
    c.chiffre("9")
    assert c.racine() == "3"
    c.chiffre("4")
    assert c.inverse() == "0.25"
    c.chiffre("5")
    c.chiffre("0")
    assert c.pourcent() == "0.5"


def test_calculatrice_racine_negative_et_inverse_zero():
    c = calculatrice_service.Calculatrice()
    c.chiffre("4")
    c.signe()
    assert c.racine() == calculatrice_service.ERREUR
    c.chiffre("0")
    assert c.inverse() == calculatrice_service.ERREUR


def test_calculatrice_ans_et_retour():
    c = calculatrice_service.Calculatrice()
    c.chiffre("2")
    c.operateur("+")
    c.chiffre("3")
    c.egal()
    assert c.rappeler() == "5"
    c.reinitialiser()
    c.chiffre("1")
    c.chiffre("2")
    assert c.retour() == "1"
    assert c.retour() == "0"


# --- export PDF ---------------------------------------------------------
def test_pdf_export_seance_valide():
    seance = seance_service.creer(
        "Séance test PDF",
        chapitre_id="ch1-nombres",
        lecon_ids=[content_service.chapitres()[0]["lecons"][0]["id"]],
        exercice_ids=[content_service.exercices()[0]["id"]],
        notes="Notes de séance",
        corriges=True,
    )
    fichier = os.path.join(
        tempfile.mkdtemp(prefix="mathedux-pdf-"), "seance.pdf"
    )
    info = pdf_service.exporter_seance(seance, fichier=fichier)

    assert os.path.isfile(fichier)
    with open(fichier, "rb") as fh:
        data = fh.read()
    assert data.startswith(b"%PDF-1.4"), data[:20]
    assert data.rstrip().endswith(b"%%EOF")
    assert info["pages"] >= 1
    assert info["taille"] == len(data) > 1000
    # titre encode en WinAnsi (e acute = 0xe9)
    assert "Séance test PDF".encode("cp1252") in data
    assert b"Leonel MathX" in data


def test_pdf_textes_sans_latex_ni_markdown():
    for chapitre in content_service.chapitres():
        for lecon in chapitre["lecons"]:
            lignes = pdf_service.textes_de_blocs(lecon["blocs"])
            texte = " ".join(t for _s, _i, t in lignes)
            assert "$" not in texte, lecon["id"]
            assert "**" not in texte, lecon["id"]
    for exercice in content_service.exercices():
        for blocs in (exercice["enonce"], exercice["corriges"]):
            lignes = pdf_service.textes_de_blocs(blocs)
            texte = " ".join(t for _s, _i, t in lignes)
            assert "$" not in texte, exercice["id"]
            assert "**" not in texte, exercice["id"]


def test_pdf_vers_winansi_symboles():
    assert pdf_service.vers_winansi("π") == "pi"
    assert pdf_service.vers_winansi("→") == "->"
    assert pdf_service.vers_winansi("≈") == "~="
    assert pdf_service.vers_winansi("≠") == "!="
    assert pdf_service.vers_winansi("é") == "é"  # deja WinAnsi
    assert pdf_service.vers_winansi("△") == "tri"


def test_pdf_seance_vide_rejetee():
    vide = seance_service.creer("Vide")
    try:
        pdf_service.exporter_seance(vide, fichier="/tmp/inutile.pdf")
    except ValueError:
        pass
    else:
        raise AssertionError("seance vide acceptee en export")


# --- seance_service -----------------------------------------------------
def test_seance_service_cycle_complet():
    avant = seance_service.compte()
    seance = seance_service.creer(
        "Séance cycle",
        chapitre_id="ch1-nombres",
        lecon_ids=["lecon-x"],
        exercice_ids=["ex-n1-1"],
        notes="avec notes",
        corriges=True,
    )
    assert not seance_service.est_vide(seance)
    seance_service.enregistrer(seance)
    assert seance_service.compte() == avant + 1

    ids = [s["id"] for s in seance_service.lister()]
    assert seance["id"] in ids

    charge = seance_service.charger(seance["id"])
    assert charge["titre"] == "Séance cycle"
    assert charge["lecon_ids"] == ["lecon-x"]
    assert charge["notes"] == "avec notes"
    assert charge["corriges"] is True
    assert seance_service.resume(charge) == (1, 1)

    seance_service.supprimer(seance["id"])
    assert seance_service.compte() == avant


def test_seance_service_refuse_vide():
    vide = seance_service.creer("Rien")
    assert seance_service.est_vide(vide)
    try:
        seance_service.enregistrer(vide)
    except ValueError:
        pass
    else:
        raise AssertionError("seance vide enregistree")


# --- ecran banque -------------------------------------------------------
def test_ecran_banque_filtres_et_detail():
    app = _app()
    routeur = app.build()
    app.naviguer("banque")
    ecran = routeur.get_screen("banque")
    assert len(_cartes(ecran)) == 23

    libelle_n1 = next(
        k for k in ecran._libelles_niveaux if k.startswith("1 ")
    )
    ecran._filtrer_niveau(libelle_n1)
    filtre = _cartes(ecran)
    assert 0 < len(filtre) < 23, len(filtre)

    ecran._filtrer_niveau("Tous les niveaux")
    assert len(_cartes(ecran)) == 23

    libelle_ch1 = next(
        k for k, v in ecran._libelles_chapitres.items()
        if v == "ch1-nombres"
    )
    ecran._filtrer_chapitre(libelle_ch1)
    dans_ch1 = _cartes(ecran)
    assert 0 < len(dans_ch1) < 23

    # consultation detaillee
    app.naviguer("exercice", exercice_id="ex-n1-1")
    detail = routeur.get_screen("exercice")
    assert detail.exercice_id == "ex-n1-1"
    textes = [
        w.text for w in _descendre(detail)
        if isinstance(w, TextePedago)
    ]
    assert any("Énoncé" in t for t in textes), textes[:3]
    assert not detail.corriges_visibles

    detail._basculer_corriges()
    assert detail.corriges_visibles
    textes = [
        w.text for w in _descendre(detail)
        if isinstance(w, TextePedago)
    ]
    assert any("Corrigé" in t for t in textes)


# --- ecran seance -------------------------------------------------------
def test_ecran_seance_enregistre_et_exporte():
    from app.screens.base import BoutonSelection

    app = _app()
    routeur = app.build()
    app.naviguer("seance")
    ecran = routeur.get_screen("seance")
    assert ecran.chapitre_id == "ch1-nombres"

    lecon = content_service.chapitres()[0]["lecons"][0]
    exercice = content_service.exercices_de_chapitre("ch1-nombres")[0]
    ecran._basculer_lecon(lecon["id"], BoutonSelection())
    ecran._basculer_exercice(exercice["id"], BoutonSelection())
    assert lecon["id"] in ecran.lecons_sel
    assert exercice["id"] in ecran.exercices_sel

    ecran.champ_titre.text = "Séance test écran"
    avant = seance_service.compte()
    ecran._enregistrer()
    assert seance_service.compte() == avant + 1
    assert "Enregistrée" in ecran._status.text

    # export PDF reel
    ecran._exporter()
    assert "PDF généré" in ecran._status.text, ecran._status.text
    assert ".pdf" in ecran._status.text

    # selection vide -> message d'erreur, rien d'enregistre
    ecran.lecons_sel.clear()
    ecran.exercices_sel.clear()
    ecran._enregistrer()
    assert "au moins" in ecran._status.text
    assert seance_service.compte() == avant + 1

    # la liste affiche la seance enregistree
    titres = [
        c.titre for c in _cartes(ecran)
    ]
    assert any("Séance test écran" in t for t in titres), titres

    # nettoyage
    for s in seance_service.lister():
        if s["titre"] == "Séance test écran":
            seance_service.supprimer(s["id"])


# --- ecran calculatrice -------------------------------------------------
def test_ecran_calculatrice_boutons():
    app = _app()
    routeur = app.build()
    app.naviguer("calculatrice")
    ecran = routeur.get_screen("calculatrice")
    assert len(ecran._boutons) == 24

    for action in ("2", "+", "3", "×", "4", "="):
        ecran._presser(action)
    assert ecran.label_resultat.text == "14"
    assert ecran.label_expression.text == "14"

    for action in ("C", "5", "÷", "0", "="):
        ecran._presser(action)
    assert ecran.label_resultat.text == "Erreur"

    # bouton Ans rappelle le dernier resultat valide
    for action in ("C", "7", "+", "1", "="):
        ecran._presser(action)
    assert ecran.label_resultat.text == "8"
    ecran._presser("Ans")
    assert ecran.label_resultat.text == "8"


# --- menu enseignant ----------------------------------------------------
def test_menu_enseignant_sept_outils():
    app = _app()
    routeur = app.build()
    auth_service = __import__(
        "app.services.auth_service", fromlist=["reinitialiser"]
    )
    auth_service.reinitialiser()
    auth_service.definir_mot_de_passe("1234")
    app.naviguer("enseignant_menu")
    menu = routeur.get_screen("enseignant_menu")
    titres = [c.titre for c in _cartes(menu)]
    assert len(titres) == 7, titres
    assert "Banque d'exercices" in titres
    assert "Préparer une séance" in titres
    assert "Calculatrice" in titres
    assert "Atelier géométrie" in titres
    auth_service.reinitialiser()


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
