"""Logo de la marque Léonel MathX (pastille + libelles)."""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout

KV_LOGO = """
<LogoMathX>:
    orientation: "horizontal"
    spacing: dp(10)
    size_hint_y: None
    height: dp(52)
    Label:
        text: "π"
        size_hint_x: None
        width: dp(46)
        font_size: "26sp"
        bold: True
        color: 1, 1, 1, 1
        halign: "center"
        valign: "middle"
        text_size: self.width, self.height
        canvas.before:
            Color:
                rgba: app.theme.accent
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(12)]
    BoxLayout:
        orientation: "vertical"
        spacing: dp(1)
        Label:
            text: "[b]Léonel MathX[/b]"
            markup: True
            halign: "left"
            valign: "bottom"
            font_size: "17sp"
            color: app.theme.texte_en_tete
            size_hint_y: None
            height: (self.texture.height) if self.texture else dp(20)
            text_size: self.width, None
        Label:
            text: root.sous_titre
            halign: "left"
            valign: "top"
            font_size: "12sp"
            color: 0.72, 0.78, 0.86, 1
            size_hint_y: None
            height: (self.texture.height) if self.texture else dp(20)
            text_size: self.width, None
"""


class LogoMathX(BoxLayout):
    """Logo : pastille « π » + nom de marque + sous-titre."""

    sous_titre = StringProperty("MATH-EduX6e · Classe de 6e")

    def __init__(self, sous_titre=None, **kwargs):
        super().__init__(**kwargs)
        if sous_titre is not None:
            self.sous_titre = sous_titre


Builder.load_string(KV_LOGO)
