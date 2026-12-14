"""Validation des contenus pedagogiques (app/content/*.json)."""

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "app", "content")

BLOCS_BOITE = {"definition", "propriete", "methode", "exemple", "retenir",
               "probleme", "activite"}
BLOCS_FEUILLES = {"paragraphe", "liste", "math", "tableau", "figure", "note"}
TYPES_BLOCS = BLOCS_BOITE | BLOCS_FEUILLES


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _files(subdir, ext=".json"):
    d = os.path.join(CONTENT, subdir)
    if not os.path.isdir(d):
        return []
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(ext))


def _check_texte(texte, where):
    assert isinstance(texte, str) and texte.strip(), f"texte vide : {where}"
    assert texte.count("$") % 2 == 0, f"$ non apparie dans : {where} -> {texte!r}"
    return texte


def _check_blocs(blocs, where):
    assert isinstance(blocs, list) and blocs, f"blocs vides : {where}"
    for i, b in enumerate(blocs):
        w = f"{where}[{i}]"
        assert isinstance(b, dict), f"bloc non-dict : {w}"
        t = b.get("type")
        assert t in TYPES_BLOCS, f"type inconnu {t!r} : {w}"
        if t in BLOCS_BOITE:
            assert "titre" in b, f"titre absent : {w}"
            _check_blocs(b["corps"], f"{w}.corps")
        elif t == "paragraphe":
            _check_texte(b.get("texte", ""), w)
        elif t == "liste":
            assert isinstance(b.get("items"), list) and b["items"], f"items vides : {w}"
            for j, item in enumerate(b["items"]):
                _check_texte(item, f"{w}.items[{j}]")
            assert isinstance(b.get("enumere"), bool), f"enumere absent : {w}"
        elif t == "math":
            latex = b.get("latex", "")
            assert latex.strip(), f"latex vide : {w}"
            assert "$" not in latex, f"latex ne doit pas contenir de $ : {w}"
        elif t == "tableau":
            assert b.get("entetes"), f"entetes absentes : {w}"
            lignes = b.get("lignes")
            assert isinstance(lignes, list) and lignes, f"lignes vides : {w}"
            for ligne in lignes:
                assert isinstance(ligne, list), f"ligne non-liste : {w}"
                assert len(ligne) == len(b["entetes"]), (
                    f"largeur de ligne incoherente : {w}"
                )
        elif t == "figure":
            assert b.get("ref"), f"ref figure absente : {w}"
        elif t == "note":
            _check_texte(b.get("texte", ""), w)


def _all_blocs(blocs):
    """Parcourt recursivement tous les blocs d'une liste."""
    for b in blocs:
        yield b
        if b.get("type") in BLOCS_BOITE:
            yield from _all_blocs(b["corps"])


def test_intro_present():
    intro = _load(os.path.join(CONTENT, "intro.json"))
    assert len(intro["objectifs"]) == 6, intro["objectifs"]
    assert len(intro["prerequis"]) >= 5
    assert "6e" in intro["titre"]


def test_chapitres():
    fichiers = _files("chapitres")
    assert fichiers, "aucun chapitre dans app/content/chapitres"
    ids, lecons_vus = [], set()
    figures_refs, exercice_refs = set(), set()

    for path in fichiers:
        ch = _load(path)
        cid = ch.get("id", "")
        assert re.fullmatch(r"ch\d+-[a-z0-9-]+", cid), f"id chapitre invalide : {cid}"
        assert cid not in ids, f"id duplique : {cid}"
        ids.append(cid)
        for champ in ("ordre", "composante", "titre", "resume", "objectifs",
                      "lecons", "bilan"):
            assert champ in ch, f"champ {champ!r} absent de {cid}"
        assert isinstance(ch["ordre"], int)

        for lecon in ch["lecons"]:
            lid = lecon.get("id", "")
            assert lid, f"lecon sans id dans {cid}"
            assert lid not in lecons_vus, f"id lecon duplique : {lid}"
            lecons_vus.add(lid)
            assert lecon.get("titre"), f"lecon sans titre : {lid}"
            _check_blocs(lecon["blocs"], f"{cid}/{lid}")

        _check_blocs(ch["bilan"], f"{cid}/bilan")

        for b in _all_blocs([b for l in ch["lecons"] for b in l["blocs"]]
                            + ch["bilan"]):
            if b["type"] == "figure":
                figures_refs.add(b["ref"])
            if b["type"] == "liste":
                pass

        for eid in ch.get("exercice_ids", []):
            exercice_refs.add(eid)

    # ordre unique et croissant
    ordres = sorted(_load(p)["ordre"] for p in fichiers)
    assert ordres == list(range(1, len(ordres) + 1)), f"ordres invalides : {ordres}"

    # figures referencees
    fig_ids = {os.path.splitext(os.path.basename(p))[0] for p in _files("figures")}
    for ref in sorted(figures_refs):
        assert ref in fig_ids, f"figure referencee introuvable : {ref}"

    # exercices references
    ex_ids = {e["id"] for e in _load(os.path.join(CONTENT, "exercices.json"))["exercices"]}
    for eid in sorted(exercice_refs):
        assert eid in ex_ids, f"exercice reference introuvable : {eid}"


def test_exercices():
    data = _load(os.path.join(CONTENT, "exercices.json"))
    exs = data["exercices"]
    assert len(exs) >= 20, f"banque trop courte : {len(exs)}"
    ids = set()
    niveaux = set()
    for ex in exs:
        eid = ex.get("id", "")
        assert re.fullmatch(r"ex-n[123]-\d+", eid), f"id exercice invalide : {eid}"
        assert eid not in ids, f"id duplique : {eid}"
        ids.add(eid)
        assert ex["niveau"] in (1, 2, 3), f"niveau invalide : {eid}"
        niveaux.add(ex["niveau"])
        assert ex.get("niveau_libelle"), f"niveau_libelle absent : {eid}"
        assert ex.get("chapitres"), f"chapitres vides : {eid}"
        _check_blocs(ex["enonce"], f"{eid}/enonce")
        _check_blocs(ex["corriges"], f"{eid}/corriges")
        assert ex.get("origine") in ("support-cours", "corige-application"), eid
        assert ex.get("bareme"), f"bareme absent : {eid}"
    assert niveaux == {1, 2, 3}, f"niveaux presents : {niveaux}"

    # coherence chapitres <-> exercices
    chap_ids = {os.path.splitext(os.path.basename(p))[0]
                for p in _files("chapitres")}
    for ex in exs:
        for cid in ex["chapitres"]:
            assert cid in chap_ids, f"chapitre inconnu {cid} dans {ex['id']}"


def test_figures():
    fichiers = _files("figures")
    assert fichiers, "aucune figure"
    types_valides = {"point", "segment", "demi_droite", "droite", "cercle",
                     "arc", "angle", "polygone", "texte", "axe", "rectangle",
                     "grille"}
    for path in fichiers:
        fig = _load(path)
        fid = fig.get("id", "")
        assert fid == os.path.splitext(os.path.basename(path))[0], (
            f"id figure {fid!r} != nom de fichier"
        )
        assert fig.get("objets"), f"objets vides : {fid}"
        for obj in fig["objets"]:
            assert obj.get("type") in types_valides, (
                f"type d'objet inconnu {obj.get('type')!r} dans {fid}"
            )


def test_latex_usages():
    """Les formules du support doivent etre representables (debut de liste)."""
    formules = [
        r"\dfrac{3}{4}+\dfrac{5}{6}",
        r"A=\{1,2,3,4,5\}",
        r"x^2+3x-4=0",
        r"AB=AC",
        r"3\dfrac{2}{5}",
        r"81{,}357",
        r"35\,961",
        r"\PPCM(a,b)",
        r"\widehat{A}=55°",
        r"d=2r",
        r"C=2\pi r",
        r"y=ax",
        r"(AC)\perp(BD)",
        r"A(3\,;\,2)",
    ]
    for f in formules:
        assert f and "$" not in f, f
