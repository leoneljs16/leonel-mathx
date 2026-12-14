"""Barre d'application (en-tete) : retour, titre, actions."""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout

KV_BARRE = """
<Barre>:
    size_hint_y: None
    height: dp(58)
    padding: dp(10), dp(4)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: app.theme.en_tete
        Rectangle:
            pos: self.pos
            size: self.size
    Button:
        id: retour
        text: "←"
        size_hint_x: None
        width: dp(42) if root.retour_active else dp(0)
        opacity: 1 if root.retour_active else 0
        disabled: not root.retour_active
        background_normal: ""
        background_down: ""
        background_color: 0, 0, 0, 0
        color: app.theme.texte_en_tete
        font_size: "24sp"
        bold: True
        on_release: app.retour()
    Label:
        id: titre
        text: root.titre
        markup: True
        halign: "left"
        valign: "middle"
        text_size: self.width, None
        color: app.theme.texte_en_tete
        font_size: "17sp"
        bold: True
    BoxLayout:
        id: slot
        size_hint_x: None
        width: self.minimum_width
        spacing: dp(6)
"""


class Barre(BoxLayout):
    """En-tete de page : fond bleu nuit, retour optionnel, actions a droite."""

    titre = StringProperty("")
    retour_active = BooleanProperty(True)

    def __init__(self, titre="", retour=True, **kwargs):
        kwargs.setdefault("orientation", "horizontal")
        super().__init__(**kwargs)
        self.titre = titre
        self.retour_active = retour

    @property
    def slot(self):
        return self.ids["slot"]

    def ajouter_action(self, widget):
        """Ajoute un bouton/element d'action a droite du titre."""
        self.slot.add_widget(widget)
        return widget


Builder.load_string(KV_BARRE)


def bouton_action(texte, taille=14, largeur=None, on_release=None):
    """Petit bouton d'action dans la barre (theme clair/sombre)."""
    from kivy.uix.button import Button

    bouton = Button(
        text=texte,
        size_hint_x=None,
        width=largeur or (dp(14) * len(texte) + dp(24)),
        font_size=f"{taille}sp",
        bold=True,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        color=(1, 1, 1, 1),
        halign="center",
        valign="middle",
    )
    if on_release:
        bouton.bind(on_release=on_release)
    return bouton
