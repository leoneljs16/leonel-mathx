"""Identite visuelle Léonel MathX : couleurs et theme clair/sombre.

Les couleurs sont exposees comme proprietes Kivy (ColorProperty) : les
widgets liees dans les fichiers KV (``app.theme.xxx``) se mettent a jour
automatiquement quand on change de mode.
"""

from kivy.event import EventDispatcher
from kivy.properties import ColorProperty, StringProperty

from kivy.utils import get_color_from_hex

# Palette officielle Léonel MathX
BLEU_NUIT = "#0D1B2A"
BLEU_NUIT_2 = "#13293D"
BLEU_ELECTRIQUE = "#1B6DE0"
BLEU_CLAIR = "#4A90D9"
BLANC = "#FFFFFF"
GRIS_CLAIR = "#F4F7FB"
GRIS_BORD = "#DCE3EC"
ORANGE = "#FF8C1A"
ORANGE_SOMBRE = "#E07000"
VERT = "#00A86B"
ROUGE = "#E63946"
VIOLET = "#64288C"

# Couleurs des boites pedagogiques (reprend la palette du support LaTeX)
BOX_COULEURS = {
    "definition": ("#005288", "#E8F5FF"),   # bleu cours
    "propriete": ("#007850", "#E8FFE8"),     # vert cours
    "methode": ("#D26900", "#FFF8E6"),       # orange cours
    "exemple": ("#64288C", "#F5E8FF"),       # violet cours
    "retenir": ("#B41E1E", "#FFEBEB"),       # rouge cours
    "probleme": ("#D26900", "#FFF5E8"),
    "activite": ("#D26900", "#FFF8E6"),
    "note": ("#5A6B7B", "#F4F7FB"),
}

BOX_TITRES = {
    "definition": "Définition",
    "propriete": "Propriété",
    "methode": "Méthode",
    "exemple": "Exemple",
    "retenir": "À retenir",
    "probleme": "Problème",
    "activite": "Activité de découverte",
    "note": "Note",
}


class Theme(EventDispatcher):
    """Theme applicatif : mode clair (defaut) ou sombre."""

    mode = StringProperty("clair")

    # Fond / surface
    fond = ColorProperty(get_color_from_hex(GRIS_CLAIR))
    surface = ColorProperty(get_color_from_hex(BLANC))
    en_tete = ColorProperty(get_color_from_hex(BLEU_NUIT))

    # Accents
    accent = ColorProperty(get_color_from_hex(BLEU_ELECTRIQUE))
    accent2 = ColorProperty(get_color_from_hex(ORANGE))

    # Texte
    texte = ColorProperty(get_color_from_hex("#1B2430"))
    texte_doux = ColorProperty(get_color_from_hex("#5A6B7B"))
    texte_en_tete = ColorProperty(get_color_from_hex(BLANC))

    # Elements
    bordure = ColorProperty(get_color_from_hex(GRIS_BORD))
    succes = ColorProperty(get_color_from_hex(VERT))
    erreur = ColorProperty(get_color_from_hex(ROUGE))

    _CLAIR = {
        "fond": GRIS_CLAIR,
        "surface": BLANC,
        "en_tete": BLEU_NUIT,
        "accent": BLEU_ELECTRIQUE,
        "accent2": ORANGE,
        "texte": "#1B2430",
        "texte_doux": "#5A6B7B",
        "texte_en_tete": BLANC,
        "bordure": GRIS_BORD,
        "succes": VERT,
        "erreur": ROUGE,
    }

    _SOMBRE = {
        "fond": "#0D1B2A",
        "surface": "#13293D",
        "en_tete": "#08121C",
        "accent": "#4A90D9",
        "accent2": ORANGE,
        "texte": "#EDF2F7",
        "texte_doux": "#9FB0C0",
        "texte_en_tete": BLANC,
        "bordure": "#29405A",
        "succes": "#2ECB8F",
        "erreur": "#FF6B7A",
    }

    def set_mode(self, mode):
        if mode not in ("clair", "sombre"):
            mode = "clair"
        self.mode = mode
        palette = self._CLAIR if mode == "clair" else self._SOMBRE
        for nom, valeur in palette.items():
            setattr(self, nom, get_color_from_hex(valeur))

    def basculer(self):
        self.set_mode("sombre" if self.mode == "clair" else "clair")


THEME = Theme()
