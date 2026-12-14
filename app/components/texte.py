"""Mise en forme du texte pedagogique pour Kivy.

- Markdown **gras** -> balises Kivy ``[b]...[/b]``
- Mathematiques inline ``$...$`` -> notation unicode (convertisseur natif)
- Echappement Kivy (``[`` / ``]`` / ``&``) via ``escape_markup``
"""

import re

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import ColorProperty, NumericProperty, StringProperty
from kivy.uix.label import Label
from kivy.utils import escape_markup

from app.math_renderer.native import texte_de_bloc_texte

_GRAS = re.compile(r"\*\*(.+?)\*\*", re.S)

KV_TEXTE = """
<TextePedago>:
    markup: True
    size_hint_y: None
    halign: self.aligne
    valign: "top"
    font_size: str(self.taille) + "sp"
    color: self.couleur_speciale if self.couleur_speciale else app.theme.texte
    text_size: self.width, None
    height: (self.texture.height + dp(4)) if self.texture else dp(20)
"""


def mise_en_forme(texte):
    """Convertit le markdown + math du contenu pedagogique en markup Kivy."""
    t = texte_de_bloc_texte(str(texte))
    t = escape_markup(t)
    t = _GRAS.sub(r"[b]\1[/b]", t)
    return t


class TextePedago(Label):
    """Label pedagogique : hauteur auto, theme lie, markup.

    ``couleur_speciale`` permet d'imposer une couleur (notes, legendes) ;
    sinon la couleur suit ``app.theme.texte`` automatiquement.
    """

    couleur_speciale = ColorProperty(None, allownone=True)
    taille = NumericProperty(15)
    aligne = StringProperty("left")

    def __init__(self, texte="", gras=False, italique=False, **kwargs):
        contenu = mise_en_forme(texte)
        if gras:
            contenu = "[b]" + contenu + "[/b]"
        if italique:
            contenu = "[i]" + contenu + "[/i]"
        kwargs.setdefault("text", contenu)
        super().__init__(**kwargs)


Builder.load_string(KV_TEXTE)


def para(texte, taille=15, couleur=None, gras=False, italique=False,
         aligne="left"):
    """Raccourci : construit un TextePedago."""
    return TextePedago(
        texte, gras=gras, italique=italique, taille=taille,
        couleur_speciale=couleur, aligne=aligne,
    )
