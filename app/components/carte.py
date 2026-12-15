"""Carte interactive (menus, listes de chapitres...)."""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import ColorProperty, StringProperty
from kivy.uix.button import Button

KV_CARTE = """
<Carte>:
    background_normal: ""
    background_down: ""
    background_color: 0, 0, 0, 0
    text: ""
    halign: "left"
    valign: "middle"
    canvas.before:
        Color:
            rgba: app.theme.surface
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: app.theme.bordure
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(14))
            width: 1.2
    BoxLayout:
        orientation: "horizontal"
        # un Button n'est pas un Layout : l'enfant doit suivre la taille
        # et la position de la carte (sinon largeur par defaut 100 px et
        # texte qui wrap en colonne sur telephone)
        size: root.size
        pos: root.pos
        spacing: dp(12)
        padding: dp(14), dp(10)
        Label:
            text: root.icone
            size_hint_x: None
            width: dp(46) if root.icone else dp(0)
            font_size: "26sp"
            color: root.accent if root.accent else app.theme.accent
            halign: "center"
            valign: "middle"
        BoxLayout:
            orientation: "vertical"
            spacing: dp(3)
            Label:
                text: "[b]" + root.titre + "[/b]"
                markup: True
                halign: "left"
                valign: "middle"
                font_size: "16sp"
                color: app.theme.texte
                size_hint_y: None
                height: (self.texture.height + dp(2)) if self.texture else dp(20)
                text_size: self.width, None
            Label:
                text: root.sous_texte
                halign: "left"
                valign: "top"
                font_size: "13sp"
                color: app.theme.texte_doux
                size_hint_y: None
                height: ((self.texture.height + dp(2)) if self.texture else dp(16)) if root.sous_texte else 0
                opacity: 1 if root.sous_texte else 0
                text_size: self.width, None
"""


class Carte(Button):
    """Bouton carte : fond arrondi lie au theme, icone + titre + sous-texte."""

    icone = StringProperty("")
    titre = StringProperty("")
    sous_texte = StringProperty("")
    accent = ColorProperty(None, allownone=True)

    def __init__(self, **kwargs):
        hauteur = kwargs.pop("hauteur", None)
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = hauteur or dp(96)


Builder.load_string(KV_CARTE)
