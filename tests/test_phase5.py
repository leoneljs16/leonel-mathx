"""Tests Phase 5 : moteur de rendu mathematique KaTeX hors ligne.

Critere de fin : toutes les formules du support sont rendues —
generation HTML pour chaque formule des contenus, et rendu JS reel
par KaTeX (node, si disponible) ; repli texte lisible jamais brut.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", tempfile.mkdtemp(prefix="mathedux-p5-")
)

from app.math_renderer import katex_html
from app.math_renderer.native import convertir, texte_de_bloc_texte
from app.services import content_service
from main import MathEduX6eApp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Validation KaTeX via node : renderToString en mode strict sur chaque
# formule du support (les macros PPCM/PGCD sont definies comme en app).
_JS_CHECK = r"""
const katex = require(process.argv[1]);
const macros = {"\\PPCM": "\\text{PPCM}", "\\PGCD": "\\text{PGCD}"};
let input = "";
process.stdin.on("data", (d) => { input += d; });
process.stdin.on("end", () => {
  const liste = JSON.parse(input);
  let erreurs = 0;
  for (const tex of liste) {
    try {
      katex.renderToString(tex, {
        displayMode: true, throwOnError: true, strict: false, macros: macros
      });
    } catch (e) {
      erreurs++;
      console.error("ERREUR " + JSON.stringify(tex) + " -> " + e.message);
    }
  }
  console.log("rendues " + (liste.length - erreurs) + "/" + liste.length);
  process.exit(erreurs ? 1 : 0);
});
"""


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


def _textes_et_formules():
    """Tous les textes et formules de bloc des contenus du support."""
    textes, formules = [], []

    def marcher(blocs):
        for bloc in blocs:
            if bloc.get("type") == "math":
                formules.append(bloc.get("latex", ""))
            for cle in ("texte", "titre", "legende"):
                if bloc.get(cle):
                    textes.append(bloc[cle])
            for item in bloc.get("items", []):
                textes.append(
                    item.get("texte", "") if isinstance(item, dict)
                    else str(item)
                )
            for ligne in bloc.get("lignes", []):
                for cellule in ligne:
                    textes.append(str(cellule))
            for entete in bloc.get("entetes", []):
                textes.append(str(entete))
            if "corps" in bloc:
                marcher(bloc["corps"])

    for chapitre in content_service.chapitres():
        for lecon in chapitre.get("lecons", []):
            marcher(lecon.get("blocs", []))
    for exercice in content_service.exercices():
        marcher(exercice.get("enonce", []))
        marcher(exercice.get("corriges", []))
    for quiz in content_service.quiz():
        for question in quiz["questions"]:
            textes.append(question["q"])
            textes.append(question["explication"])
            textes.extend(question["options"])
    return textes, formules


# --- ressources embarquees ---------------------------------------------
def test_ressources_katex_embarquees():
    www = katex_html.WWW
    js = os.path.join(www, "katex.min.js")
    css = os.path.join(www, "katex.min.css")
    assert os.path.isfile(js), js
    assert os.path.isfile(css), css
    contenu_js = open(js, encoding="utf-8", errors="replace").read()
    assert "katex" in contenu_js.lower()
    contenu_css = open(css, encoding="utf-8").read()
    assert "@font-face" in contenu_css
    assert "cdn.jsdelivr" not in contenu_css
    assert "cdnjs" not in contenu_css
    polices = [
        n for n in os.listdir(os.path.join(www, "fonts"))
        if n.endswith(".woff2")
    ]
    assert len(polices) >= 10, len(polices)
    assert katex_html.ressources_disponibles()


def test_spec_inclut_extensions_web():
    spec = open(
        os.path.join(ROOT, "buildozer.spec"), encoding="utf-8"
    ).read()
    m = re.search(r"source\.include_exts\s*=\s*(.+)", spec)
    assert m, "source.include_exts absent"
    exts = {e.strip() for e in m.group(1).split(",")}
    for exte in ("js", "css", "woff2", "py", "json"):
        assert exte in exts, exts


# --- decoupage / echappement -------------------------------------------
def test_segments_inline_et_display():
    segs = katex_html.segments("Prix $3\\,5$ et $$E=mc^2$$ fin")
    assert segs[0] == ("texte", "Prix ", False)
    assert segs[1] == ("math", "3\\,5", False)
    assert segs[2] == ("texte", " et ", False)
    assert segs[3] == ("math", "E=mc^2", True)
    assert segs[4] == ("texte", " fin", False)


def test_segments_sans_formule_et_dollar_orphelin():
    assert katex_html.segments("") == []
    assert katex_html.segments("texte nu") == [
        ("texte", "texte nu", False)
    ]
    segs = katex_html.segments("coût 5 $ et plus")
    assert segs == [
        ("texte", "coût 5 ", False),
        ("texte", "$ et plus", False),
    ]


def test_echapper_html():
    assert (
        katex_html.echapper('<a href="x">&')
        == "&lt;a href=&quot;x&quot;&gt;&amp;"
    )


# --- documents HTML -----------------------------------------------------
def test_html_document_autonome():
    doc = katex_html.html_document("Théorème : $a^2+b^2=c^2$")
    assert doc.lstrip().startswith("<!DOCTYPE html>")
    assert 'href="katex.min.css"' in doc
    assert 'src="katex.min.js"' in doc
    assert not re.search(r"https?://", doc), "aucun lien externe"
    assert 'data-tex="a^2+b^2=c^2"' in doc
    assert "<style>" in doc


def test_html_document_styles_et_display():
    doc = katex_html.html_document("**Théorème** : $x$")
    assert "<strong>Théorème</strong>" in doc
    doc2 = katex_html.html_document("note", italique=True, aligne="center")
    assert "<em>note</em>" in doc2
    assert "text-align: center" in doc2
    doc3 = katex_html.html_document("y=ax", display=True)
    assert "data-display" in doc3
    assert 'data-tex="y=ax"' in doc3
    doc4 = katex_html.html_document("$x$", largeur=320)
    assert 'content="width=320, initial-scale=1"' in doc4


def test_tous_les_documents_se_generent():
    textes, formules = _textes_et_formules()
    assert len(formules) >= 40, len(formules)
    for texte in textes:
        doc = katex_html.html_document(texte)
        assert 'src="katex.min.js"' in doc, texte
        assert not re.search(r"https?://", doc), texte
    for latex in formules:
        doc = katex_html.html_document(latex, display=True)
        assert "data-display" in doc, latex


# --- repli texte lisible ------------------------------------------------
def test_repli_lisible_jamais_de_latex_brut():
    textes, formules = _textes_et_formules()
    for texte in textes:
        rendu = texte_de_bloc_texte(texte)
        assert "$" not in rendu, texte
        assert "\\" not in rendu, texte
    for latex in formules:
        rendu = convertir(latex)
        assert "$" not in rendu, latex
        assert "\\" not in rendu, latex


def test_katex_js_rend_toutes_les_formules():
    node = shutil.which("node")
    if not node:
        print("SKIP : node absent, validation JS sautee")
        return
    textes, formules = _textes_et_formules()
    liste = list(formules)
    for texte in textes:
        for seg in katex_html.segments(texte):
            if seg.type == "math" and seg.contenu:
                liste.append(seg.contenu)
    assert len(liste) >= 300, len(liste)
    proc = subprocess.run(
        [node, "-e", _JS_CHECK,
         os.path.join(katex_html.WWW, "katex.min.js")],
        input=json.dumps(liste),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "rendues" in proc.stdout, proc.stdout


# --- MathLabel / integration -------------------------------------------
def test_math_label_repli_desktop():
    _app()
    from app.components.math_label import MathLabel
    from app.components.texte import TextePedago

    m = MathLabel("Coût : $3\\,\\dfrac{2}{5}$ €")
    assert len(m.children) == 1, m.children
    enfant = m.children[0]
    assert isinstance(enfant, TextePedago)
    assert "$" not in enfant.text
    assert "3" in enfant.text and "2/5" in enfant.text
    assert m._hote is None, "pas de WebView sur desktop"

    d = MathLabel(
        "\\dfrac{3}{4}+\\dfrac{5}{6}", display=True, aligne="center",
        taille=17,
    )
    e = d.children[0]
    assert isinstance(e, TextePedago)
    assert e.aligne == "center" and e.taille == 17
    assert "3/4" in e.text and "5/6" in e.text


def test_etiquette_bascule():
    _app()
    from app.components.math_label import MathLabel, etiquette
    from app.components.texte import TextePedago

    assert isinstance(etiquette("texte nu"), TextePedago)
    etiquette_nue = etiquette("nu", couleur=(1, 0, 0, 1), taille=16)
    assert isinstance(etiquette_nue, TextePedago)
    assert tuple(etiquette_nue.couleur_speciale) == (1, 0, 0, 1)
    assert etiquette_nue.taille == 16

    label = etiquette("formule $x^2$", taille=16)
    assert isinstance(label, MathLabel)
    assert label.taille == 16
    assert "$" not in label.children[0].text


def test_bloc_view_integre_math_label():
    _app()
    from app.components import bloc_view
    from app.components.math_label import MathLabel
    from app.components.texte import TextePedago

    blocs = [
        {"type": "paragraphe", "texte": "On écrit $x^2+3x-4=0$ ici."},
        {"type": "paragraphe", "texte": "Pas de formule."},
        {"type": "math", "latex": "y=ax"},
        {"type": "liste", "items": ["$AB=AC$", "simple"]},
    ]
    widgets = bloc_view.construire(blocs)
    assert isinstance(widgets[0], MathLabel)
    assert isinstance(widgets[1], TextePedago)
    assert isinstance(widgets[2], MathLabel) and widgets[2].display
    types_liste = {type(c).__name__ for c in widgets[3].children}
    assert "MathLabel" in types_liste and "TextePedago" in types_liste

    for widget in widgets:
        for c in _descendre(widget):
            if isinstance(c, TextePedago):
                assert "$" not in c.text, c.text
                assert "\\" not in c.text, c.text


def test_toutes_lecons_repli_propre():
    _app()
    from app.components import bloc_view
    from app.components.texte import TextePedago

    nb = 0
    for chapitre in content_service.chapitres():
        for lecon in chapitre["lecons"]:
            for widget in bloc_view.construire(lecon["blocs"]):
                assert widget, lecon["id"]
                for c in _descendre(widget):
                    if isinstance(c, TextePedago):
                        assert "$" not in c.text, (lecon["id"], c.text)
                        assert "\\" not in c.text, (lecon["id"], c.text)
                        nb += 1
    assert nb >= 50, nb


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
