"""Tests Phase 6 : atelier de geometrie dynamique.

Critere de fin : mediatrice / bissectrice / parallele fonctionnelles —
constructions exactes, dynamiques apres deplacement, outils de l'atelier
reels (taps, drag, gomme, grille, zoom, historique, export PNG).
"""

import math
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p6-")
)

from app.geometry import contraintes, constructions, outils
from app.geometry.model import (
    ContrainteEquidistant,
    ContrainteMilieu,
    ContrainteSurCercle,
    ContrainteSurDroite,
    Figure,
)
from main import MathEduX6eApp

_EPS = 1e-9


def _app():
    from kivy.app import App

    app = App.get_running_app()
    if app is None:
        app = MathEduX6eApp()
    return app


def _ecran():
    app = _app()
    routeur = app.build()
    app.naviguer("atelier_geo")
    return routeur.get_screen("atelier_geo")


class _Touch:
    """TouchEvent de synthese (grab/ungrab comme Kivy)."""

    def __init__(self, x, y, id_=1):
        self.x = x
        self.y = y
        self.pos = (x, y)
        self.id = id_
        self.grab_current = None
        self._grabs = []

    def grab(self, widget):
        if widget not in self._grabs:
            self._grabs.append(widget)
        self.grab_current = widget

    def ungrab(self, widget):
        if widget in self._grabs:
            self._grabs.remove(widget)
        self.grab_current = self._grabs[-1] if self._grabs else None

    def collide_point(self, *pos):
        return True


# --- modele ------------------------------------------------------------
def test_model_points_serialisation():
    fig = Figure()
    a = fig.ajouter_point(1, 2)
    b = fig.ajouter_point(3, 4)
    assert (a.nom, b.nom) == ("A", "B")
    constructions.segment(fig, a.id, b.id)
    constructions.milieu(fig, a.id, b.id)
    assert len(fig.contraintes) == 1

    donnees = fig.to_dict()
    clone = Figure.from_dict(donnees)
    assert set(clone.points) == set(fig.points)
    assert len(clone.objets) == 1
    assert len(clone.contraintes) == 1
    assert clone.points[a.id].nom == "A"
    assert clone.points[a.id].libre is True
    # le clone est independant
    clone.points[a.id].x = 99
    assert fig.points[a.id].x == 1


def test_milieu_suit_ses_exremites():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    m = constructions.milieu(fig, a.id, b.id)
    assert abs(m.x - 2) < _EPS and abs(m.y) < _EPS
    assert m.libre is False

    fig.deplacer(b.id, 4, 6)
    assert abs(m.x - 2) < _EPS and abs(m.y - 3) < _EPS
    fig.deplacer(a.id, -2, 2)
    assert abs(m.x - 1) < _EPS and abs(m.y - 4) < _EPS


def test_projections_contraintes():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    p = fig.ajouter_point(1, 5, libre=False)
    fig.contraintes.append(ContrainteSurDroite(p.id, a.id, b.id))
    contraintes.resoudre(fig)
    assert abs(p.y) < _EPS and 0 <= p.x <= 4

    c = fig.ajouter_point(0, 0)
    passe = fig.ajouter_point(3, 0)
    q = fig.ajouter_point(0, 1, libre=False)
    fig.contraintes.append(ContrainteSurCercle(q.id, c.id, passe.id))
    contraintes.resoudre(fig)
    assert abs(math.hypot(q.x, q.y) - 3) < 1e-6

    r = fig.ajouter_point(5, 1, libre=False)
    fig.contraintes.append(ContrainteEquidistant(r.id, a.id, b.id))
    contraintes.resoudre(fig)
    assert abs(fig.distance(a.id, r.id) - fig.distance(b.id, r.id)) < 1e-6


def test_suppression_point_nettoie_objets():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    constructions.segment(fig, a.id, b.id)
    constructions.mediatrice(fig, a.id, b.id)
    constructions.milieu(fig, a.id, b.id)
    assert len(fig.objets) == 2
    assert len(fig.contraintes) == 1

    fig.supprimer_point(a.id)
    assert a.id not in fig.points
    assert fig.objets == []  # segment + mediatrice referencaient A
    assert fig.contraintes == []


# --- constructions exactes --------------------------------------------
def test_mediatrice_orthogonale_et_dynamique():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    ligne = constructions.mediatrice(fig, a.id, b.id)

    depart, d = contraintes.elements_ligne(fig, ligne)
    assert abs(depart[0] - 2) < _EPS and abs(depart[1]) < _EPS
    ab = (b.x - a.x, b.y - a.y)
    assert abs(ab[0] * d[0] + ab[1] * d[1]) < 1e-9  # perpendiculaire

    fig.deplacer(b.id, 4, 6)
    depart, d = contraintes.elements_ligne(fig, ligne)
    ab = (b.x - a.x, b.y - a.y)
    assert abs(depart[0] - 2) < _EPS and abs(depart[1] - 3) < _EPS
    assert abs(ab[0] * d[0] + ab[1] * d[1]) < 1e-9


def test_bissectrice_partage_langle():
    fig = Figure()
    s = fig.ajouter_point(0, 0)
    a = fig.ajouter_point(4, 0)
    b = fig.ajouter_point(0, 4)
    ligne = constructions.bissectrice(fig, a.id, s.id, b.id)
    depart, d = contraintes.elements_ligne(fig, ligne)
    assert abs(depart[0]) < _EPS and abs(depart[1]) < _EPS

    def angle_entre(u, v):
        nu = math.hypot(*u)
        nv = math.hypot(*v)
        cos = (u[0] * v[0] + u[1] * v[1]) / (nu * nv)
        return math.degrees(math.acos(max(-1.0, min(1.0, cos))))

    u = (a.x - s.x, a.y - s.y)
    v = (b.x - s.x, b.y - s.y)
    gauche = angle_entre(u, d)
    droite = angle_entre(d, v)
    assert abs(gauche - droite) < 1e-6, (gauche, droite)
    assert abs(gauche - 45.0) < 1e-6

    # dynamique : on bouge B, la bissectrice suit et reste exacte
    fig.deplacer(b.id, -4, 4)
    depart, d = contraintes.elements_ligne(fig, ligne)
    v = (b.x - s.x, b.y - s.y)
    gauche = angle_entre(u, d)
    droite = angle_entre(d, v)
    assert abs(gauche - droite) < 1e-6, (gauche, droite)


def test_parallele_perpendiculaire():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    p = fig.ajouter_point(1, 3)

    par = constructions.parallele(fig, a.id, b.id, p.id)
    depart, d = contraintes.elements_ligne(fig, par)
    assert abs(depart[0] - 1) < _EPS and abs(depart[1] - 3) < _EPS
    assert abs(d[1]) < _EPS  # meme direction que AB (horizontal)

    perp = constructions.perpendiculaire(fig, a.id, b.id, p.id)
    depart, d = contraintes.elements_ligne(fig, perp)
    assert abs(depart[0] - 1) < _EPS and abs(depart[1] - 3) < _EPS
    assert abs(d[0]) < _EPS  # verticale

    # apres deplacement de A : les deux suivent
    fig.deplacer(a.id, 0, 5)
    depart, d = contraintes.elements_ligne(fig, par)
    ab = (b.x - a.x, b.y - a.y)
    assert abs(ab[0] * d[1] - ab[1] * d[0]) < 1e-9  # paralleles
    assert abs(depart[0] - 1) < _EPS and abs(depart[1] - 3) < _EPS


def test_mesure_angle():
    fig = Figure()
    s = fig.ajouter_point(0, 0)
    a = fig.ajouter_point(1, 0)
    b = fig.ajouter_point(0, 1)
    ang = constructions.angle(fig, a.id, s.id, b.id)
    assert abs(constructions.mesure_angle(fig, ang) - 90.0) < 1e-6
    fig.deplacer(b.id, 1, 0)  # aligne : angle nul
    assert constructions.mesure_angle(fig, ang) < 1e-6


# --- metadonnees outils ------------------------------------------------
def test_outils_metadata_completes():
    assert len(outils.OUTILS) == 13
    for cle in outils.OUTILS:
        assert cle in outils.NOMS, cle
        assert outils.GUIDES[cle], cle
    assert set(outils.NB_REQUIS) <= set(outils.NOMS)
    assert set(outils.APERCU) == set(outils.NB_REQUIS)
    assert set(outils.CREE_POINT_VIDE) == set(outils.NB_REQUIS)

    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    c = fig.ajouter_point(0, 4)
    attendus = {
        "segment": "segment",
        "droite": "droite",
        "demi_droite": "demi_droite",
        "cercle": "cercle",
        "angle": "angle",
        "mediatrice": "construite",
        "bissectrice": "construite",
        "parallele": "construite",
        "perpendiculaire": "construite",
    }
    for outil, type_attendu in attendus.items():
        refs = [a.id, b.id, c.id][: outils.NB_REQUIS[outil]]
        objet = outils.construire(fig, outil, refs)
        assert objet.type == type_attendu, outil
    point = outils.construire(fig, "milieu", [a.id, b.id])
    assert point.libre is False
    assert any(c.type == "milieu" for c in fig.contraintes)


def test_mesure_apercu_formats():
    fig = Figure()
    a = fig.ajouter_point(0, 0)
    b = fig.ajouter_point(4, 0)
    assert outils.mesure_apercu(fig, "segment", [a.id], 3, 4) == (
        "distance = 5,0 cm"
    )
    assert outils.mesure_apercu(fig, "cercle", [a.id], 0, 3) == (
        "rayon = 3,0 cm"
    )
    texte = outils.mesure_apercu(fig, "angle", [a.id, b.id], 4, 4)
    # angle (A, B, curseur) : sommet B=(4,0), BA=(-4,0), curseur-B=(0,4)
    # -> angle droit
    assert texte == "angle = 90°", texte
    assert outils.mesure_apercu(fig, "segment", [], 1, 1) is None
    assert outils.fmt(3.14159) == "3,1"


# --- ecran : outils par taps ------------------------------------------
def test_ecran_constructions_taps():
    ecran = _ecran()
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)
    assert "1/2" in ecran.statut.text, ecran.statut.text
    ecran.taper_monde(4, 0)
    assert ecran.statut.text == "Segment créé."
    assert len(ecran.figure.objets) == 1
    assert len(ecran.figure.points) == 2

    # meme point twice : refuse
    ecran.selectionner_outil("mediatrice")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(0, 0)
    assert "différent" in ecran.statut.text, ecran.statut.text
    assert len(ecran.selection) == 1
    ecran.taper_monde(4, 0)
    assert ecran.statut.text == "Médiatrice créée."
    ligne = ecran.figure.objets[-1]
    assert ligne.type == "construite" and ligne.sorte == "mediatrice"

    # 3 points : angle
    ecran.selectionner_outil("angle")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    ecran.taper_monde(4, 4)
    assert ecran.statut.text == "Angle (rapporteur) créé."
    assert ecran.figure.objets[-1].type == "angle"

    # gomme sur un point existant cree un point si on touche le vide
    avant = len(ecran.figure.points)
    ecran.selectionner_outil("milieu")
    ecran.taper_monde(-5, -5)  # vide -> cree un point
    assert len(ecran.figure.points) == avant + 1
    ecran.taper_monde(0, 0)
    assert ecran.statut.text.startswith("Milieu")


def test_ecran_drag_point_historique():
    ecran = _ecran()
    ecran.selectionner_outil("point")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    point_b = ecran.figure.points[
        [p.id for p in ecran.figure.points.values() if p.nom == "B"][0]
    ]

    ecran.selectionner_outil("main")
    sx, sy = ecran.vue.vers_ecran(4, 0)
    touch = _Touch(sx, sy)
    assert ecran.touche_bas(ecran.vue, touch, 4, 0)
    touch.x += 40
    touch.y -= 30
    touch.pos = (touch.x, touch.y)
    mx, my = ecran.vue.vers_monde(touch.x, touch.y)
    ecran.touche_milieu(ecran.vue, touch, mx, my)
    assert ecran.statut.text.startswith("B = ")
    ecran.touche_haut(ecran.vue, touch, mx, my)
    assert ecran.statut.text == "Point déplacé."
    assert abs(point_b.x - 4) > 0.1

    # le drag est dans l'historique : annuler remet B a (4, 0)
    ecran.annuler()
    apres = [p for p in ecran.figure.points.values() if p.nom == "B"]
    assert len(apres) == 1
    assert abs(apres[0].x - 4) < 1e-9 and abs(apres[0].y) < 1e-9


def test_ecran_annuler_retablir_effacer():
    ecran = _ecran()
    ecran.selectionner_outil("point")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    assert len(ecran.figure.objets) == 1

    ecran.annuler()
    assert ecran.figure.objets == []
    assert len(ecran.figure.points) == 2  # les points restent
    ecran.retablir()
    assert len(ecran.figure.objets) == 1
    ecran.retablir()
    assert ecran.statut.text.startswith("Rien à rétablir")

    ecran.effacer()
    assert len(ecran.figure.points) == 0
    assert len(ecran.figure.objets) == 0
    assert ecran.statut.text == "Figure effacée."


def test_ecran_gomme():
    ecran = _ecran()
    ecran.selectionner_outil("point")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)

    ecran.selectionner_outil("gomme")
    ecran.taper_monde(2, 0)  # sur le segment
    assert ecran.figure.objets == []
    assert ecran.statut.text == "Objet supprimé."
    ecran.taper_monde(0, 0)  # sur le point A
    assert len(ecran.figure.points) == 1
    assert ecran.statut.text == "Point A supprimé."
    ecran.taper_monde(10, 10)  # vide
    assert ecran.statut.text == "Rien à supprimer ici."

    # l'annuler restaure
    ecran.annuler()
    assert len(ecran.figure.points) == 2


def test_ecran_grille_zoom():
    ecran = _ecran()
    assert ecran.vue.grille is True
    ecran.grille()
    assert ecran.vue.grille is False
    assert "masquée" in ecran.statut.text
    ecran.grille()
    assert ecran.vue.grille is True

    depart = ecran.vue.zoom
    ecran.zoom_plus()
    assert ecran.vue.zoom > depart
    ecran.zoom_moins()
    assert abs(ecran.vue.zoom - depart) < 1e-9
    for _ in range(30):
        ecran.zoom_moins()
    assert ecran.vue.zoom >= 6.0
    for _ in range(40):
        ecran.zoom_plus()
    assert ecran.vue.zoom <= 160.0


def test_export_png():
    ecran = _ecran()
    dossier = tempfile.mkdtemp(prefix="p6-export-")
    ecran.dossier_export = dossier
    ecran.vue.size = (420, 320)
    ecran.selectionner_outil("point")
    ecran.taper_monde(1, 1)
    ecran.taper_monde(-2, 3)
    ecran.export()
    chemin = os.path.join(dossier, "atelier-geometrie.png")
    assert os.path.isfile(chemin), chemin
    with open(chemin, "rb") as flux:
        entete = flux.read(33)
    assert entete[:8] == b"\x89PNG\r\n\x1a\n"
    largeur, hauteur = struct.unpack(">II", entete[16:24])
    assert (largeur, hauteur) == (420, 320), (largeur, hauteur)
    assert os.path.getsize(chemin) > 500
    assert "Image exportée" in ecran.statut.text


# --- vue : coordonnees, reperage, rendu --------------------------------
def test_vue_coordonnees_reperage():
    ecran = _ecran()
    vue = ecran.vue
    vue.size = (400, 300)
    vue.centre = [0.0, 0.0]
    vue.zoom = 20.0

    mx, my = vue.vers_monde(*vue.vers_ecran(3.5, -2.0))
    assert abs(mx - 3.5) < 1e-9 and abs(my + 2.0) < 1e-9

    ecran.selectionner_outil("point")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)
    ecran.taper_monde(4, 0)

    pid = vue.chercher_point(0.2, 0.1)
    assert pid is not None
    assert vue.figure.points[pid].nom == "A"
    assert vue.chercher_point(10, 10) is None

    oid = vue.chercher_objet(2, 0.1)
    assert oid is not None
    assert vue.figure.objet(oid).type == "segment"
    assert vue.chercher_objet(2, 5) is None

    # pan : la vue se deplace
    avant = list(vue.centre)
    vue.decaler(40, 0)
    assert vue.centre[0] < avant[0]

    # rendu sans exception (grille, objets, points, apercu)
    vue.redessiner()
    vue.apercu = {"refs": [pid], "vers": (2.0, 1.0)}
    vue.redessiner()
    vue.grille = False
    vue.redessiner()


def test_pinch_annule_la_construction():
    ecran = _ecran()
    vue = ecran.vue
    vue.size = (400, 300)
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)  # 1/2 en attente
    assert len(ecran.selection) == 1

    x1, y1 = vue.x + 100, vue.y + 150
    x2, y2 = vue.x + 200, vue.y + 150
    t1 = _Touch(x1, y1, 1)
    t2 = _Touch(x2, y2, 2)
    assert vue.on_touch_down(t1)  # capture (outil segment)
    assert vue.on_touch_down(t2)  # 2e doigts -> pince + annulation
    assert ecran.selection == []
    assert ecran.vue.apercu == {}

    zoom0 = vue.zoom
    t2.x += 100
    t2.pos = (t2.x, t2.y)
    vue.on_touch_move(t2)
    assert vue.zoom > zoom0  # le pince zoome reellement
    vue.on_touch_up(t2)
    vue.on_touch_up(t1)

    # aucun tap parasite : toujours 0 objet (les points du tap initial restent)
    assert len(ecran.figure.objets) == 0


def test_annuler_interaction_supprime_le_tap():
    ecran = _ecran()
    ecran.selectionner_outil("segment")
    ecran.taper_monde(0, 0)
    ecran.annuler_interaction()
    assert ecran.selection == []
    # un up arrive sans down valide : rien ne se construit
    touch = _Touch(10, 10)
    ecran._capture = True
    ecran._pas_de_tap = True
    avant = len(ecran.figure.objets)
    ecran.touche_haut(ecran.vue, touch, 1, 1)
    assert len(ecran.figure.objets) == avant
    assert ecran.selection == []


# --- navigation --------------------------------------------------------
def test_navigation_et_barre_outils():
    app = _app()
    routeur = app.build()
    app.naviguer("atelier_geo")
    ecran = routeur.get_screen("atelier_geo")
    assert type(ecran).__name__ == "AtelierGeoScreen"
    assert ecran.barre.titre == "Atelier géométrie"

    from app.screens.base import BoutonSelection

    def descendre(widget):
        sortie = []
        for enfant in widget.children:
            sortie.append(enfant)
            sortie.extend(descendre(enfant))
        return sortie

    boutons = [
        b for b in descendre(ecran.contenu) if isinstance(b, BoutonSelection)
    ]
    assert len(boutons) == 22, [b.text for b in boutons]
    assert len(ecran._boutons_outils) == 13
    libelles = [b.text for b in boutons]
    for attendu in (
        "Main",
        "Point",
        "Segment",
        "Médiatrice",
        "Bissectrice",
        "Parallèle",
        "Gomme",
        "Annuler",
        "Rétablir",
        "Export PNG",
    ):
        assert attendu in libelles, attendu
    # l'outil Main est selectionne au depart
    assert ecran.outil == "main"
    assert ecran._boutons_outils[0][0].selectionne is True
    # le guide initial est affiche
    assert ecran.statut.text == outils.GUIDES["main"]

    # changer d'outil met a jour la selection visuelle et le guide
    index_mediatrice = [
        i for i, (_b, cle) in enumerate(ecran._boutons_outils)
        if cle == "mediatrice"
    ][0]
    ecran.selectionner_outil("mediatrice")
    assert ecran._boutons_outils[index_mediatrice][0].selectionne is True
    assert ecran.statut.text == outils.GUIDES["mediatrice"]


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
