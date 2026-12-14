"""Generation HTML autonome des formules KaTeX (hors ligne).

Les documents generes ne reference que les fichiers empaquetes dans
``assets/www/`` (katex.min.css, katex.min.js, polices woff2) : aucune
requete reseau, aucun CDN. Le rendu JS (``katex.render``) a lieu cote
WebView sur Android ; sur desktop et pour les tests, ``MathLabel``
affiche le repli texte lisible (``native.convertir``).

Module pur Python, testable sans Android ni WebView :
- ``segments(texte)`` decoupe un texte en segments texte / formule ;
- ``echapper(t)`` echappe le HTML ;
- ``corps(...)`` produit le fragment ``<body>`` ;
- ``html_document(...)`` produit le document complet du WebView.
"""

import os
import re
from collections import namedtuple
from urllib.parse import quote

_RACINE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
WWW = os.path.join(_RACINE, "assets", "www")

# Macros KaTeX pour les commandes propres au support (PPCM, PGCD)
MACROS = {"\\PPCM": "\\text{PPCM}", "\\PGCD": "\\text{PGCD}"}

# (type, contenu, display) — display n'a de sens que pour type "math"
Segment = namedtuple("Segment", "type contenu display")

_GRAS = re.compile(r"\*\*(.+?)\*\*", re.S)

_CACHE = {}
_CACHE_MAX = 400

_CSS = """
html, body { margin: 0; padding: 0; background: transparent; }
body {
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  font-size: TAILLEpx;
  line-height: 1.45;
  color: COULEUR;
  padding: 2px 4px;
  text-align: ALIGNE;
}
strong { font-weight: 700; }
"""

_JS = r"""
<script src="katex.min.js"></script>
<script>
(function () {
  var macros = {"\\PPCM": "\\text{PPCM}", "\\PGCD": "\\text{PGCD}"};
  var els = document.querySelectorAll(".math");
  for (var i = 0; i < els.length; i++) {
    var el = els[i];
    var tex = el.getAttribute("data-tex") || "";
    try {
      katex.render(tex, el, {
        displayMode: el.hasAttribute("data-display"),
        throwOnError: false,
        strict: false,
        macros: macros
      });
    } catch (e) {
      el.textContent = tex;
    }
  }
})();
</script>
"""


def dossier_www():
    """Dossier des ressources KaTeX embarquees (assets/www)."""
    return WWW


def ressources_disponibles():
    """True si katex.min.js, katex.min.css et des polices sont presents."""
    js = os.path.isfile(os.path.join(WWW, "katex.min.js"))
    css = os.path.isfile(os.path.join(WWW, "katex.min.css"))
    polices = False
    try:
        polices = any(
            nom.endswith(".woff2")
            for nom in os.listdir(os.path.join(WWW, "fonts"))
        )
    except OSError:
        pass
    return js and css and polices


def segments(texte):
    """Decoupe ``$...$`` (inline) et ``$$...$$`` (display) en segments.

    Retourne une liste de ``Segment(type, contenu, display)`` avec
    type dans {"texte", "math"}. Un ``$`` non ferme est rendu tel quel.
    """
    sortie = []
    i, n = 0, len(texte)
    while i < n:
        if texte.startswith("$$", i):
            j = texte.find("$$", i + 2)
            if j != -1:
                sortie.append(Segment("math", texte[i + 2:j], True))
                i = j + 2
                continue
        if texte[i] == "$":
            j = texte.find("$", i + 1)
            if j == -1:
                sortie.append(Segment("texte", texte[i:], False))
                break
            sortie.append(Segment("math", texte[i + 1:j], False))
            i = j + 1
            continue
        j = texte.find("$", i)
        if j == -1:
            sortie.append(Segment("texte", texte[i:], False))
            break
        sortie.append(Segment("texte", texte[i:j], False))
        i = j
    return sortie


def echapper(texte):
    """Echappe les caracteres speciaux HTML."""
    return (
        str(texte)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _en_html(texte):
    """Echappe puis convertit le markdown ``**gras**`` en HTML."""
    html = _GRAS.sub(r"<strong>\1</strong>", echapper(texte))
    return html.replace("\n", "<br/>")


def corps(texte, display=False, gras=False, italique=False):
    """Fragment ``<body>`` : texte echappe + spans ``.math`` (data-tex)."""
    if display:
        morceaux = [
            '<span class="math" data-tex="'
            + echapper(texte)
            + '" data-display></span>'
        ]
    else:
        morceaux = []
        for type_, contenu, disp in segments(str(texte)):
            if type_ == "texte":
                if contenu:
                    morceaux.append(_en_html(contenu))
            elif contenu:
                attr = " data-display" if disp else ""
                morceaux.append(
                    '<span class="math" data-tex="'
                    + echapper(contenu)
                    + '"'
                    + attr
                    + "></span>"
                )
    html = "".join(morceaux)
    if gras:
        html = "<strong>" + html + "</strong>"
    if italique:
        html = "<em>" + html + "</em>"
    return html


def html_document(texte, display=False, couleur="#1B2430", taille=15,
                  aligne="left", gras=False, italique=False, largeur=None):
    """Document HTML complet et autonome pour un WebView (KaTeX local).

    ``largeur`` (px CSS) fixe la meta viewport pour que le retour a la
    ligne corresponde exactement a la largeur du widget.
    """
    cle = (texte, display, couleur, taille, aligne, gras, italique, largeur)
    doc = _CACHE.get(cle)
    if doc is not None:
        return doc

    if largeur:
        viewport = f"width={int(largeur)}, initial-scale=1"
    else:
        viewport = "width=device-width, initial-scale=1"

    css = (
        _CSS.replace("TAILLE", str(taille))
        .replace("COULEUR", couleur)
        .replace("ALIGNE", aligne)
    )
    body = corps(texte, display, gras, italique)
    doc = (
        "<!DOCTYPE html>\n"
        '<html><head><meta charset="utf-8"/>\n'
        f'<meta name="viewport" content="{viewport}"/>\n'
        '<link rel="stylesheet" href="katex.min.css"/>\n'
        "<style>"
        + css
        + "</style></head>\n<body>"
        + body
        + _JS
        + "</body></html>\n"
    )

    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.clear()
    _CACHE[cle] = doc
    return doc


def base_url():
    """URL de base ``file://`` pour resoudre katex.min.css / .js."""
    return "file://" + quote(WWW) + "/"
