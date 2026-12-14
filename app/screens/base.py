"""Ecran de base : barre d'application + zone defilante, fond theme."""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.button import Button
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.boxlayout import BoxLayout

from app.components.barre import Barre

KV_BASE = """
<EcranBase>:
    canvas.before:
        Color:
            rgba: app.theme.fond
        Rectangle:
            pos: self.pos
            size: self.size

<BoutonLarge>:
    size_hint_y: None
    height: dp(50)
    background_normal: ""
    background_down: ""
    background_color: app.theme.accent if self.primaire else app.theme.surface
    color: (1, 1, 1, 1) if self.primaire else app.theme.texte
    font_size: "15sp"
    bold: True

<BoutonSelection>:
    size_hint_y: None
    height: dp(46)
    background_normal: ""
    background_down: ""
    background_color: app.theme.accent if self.selectionne else app.theme.surface
    color: (1, 1, 1, 1) if self.selectionne else app.theme.texte
    font_size: "13.5sp"
    halign: "left"
    valign: "middle"
    text_size: self.width - dp(22), self.height - dp(6)

<FiltreSpinner>:
    size_hint_y: None
    height: dp(44)
    background_normal: ""
    background_down: ""
    background_color: app.theme.surface
    color: app.theme.texte
    font_size: "13sp"
    bold: True

<ChampSaisie>:
    size_hint_y: None
    height: dp(50)
    padding: dp(14), dp(13)
    background_normal: ""
    background_color: app.theme.surface
    foreground_color: app.theme.texte
    cursor_color: app.theme.accent
    hint_text_color: app.theme.texte_doux
    font_size: "15sp"
    multiline: False
    write_tab: False
"""


class BoutonLarge(Button):
    """Bouton pleine largeur : primaire (accent) ou secondaire (surface)."""

    primaire = BooleanProperty(True)


class BoutonSelection(Button):
    """Bouton a bascule (selection de lecons / exercices / options)."""

    selectionne = BooleanProperty(False)


class FiltreSpinner(Spinner):
    """Liste deroulante de filtre (chapitre, niveau...)."""


class ChampSaisie(TextInput):
    """Champ de saisie monoligne mene par le theme."""


class EcranBase(Screen):
    """Barre + ScrollView ; les ecrans remplissent ``self.contenu``."""

    def __init__(self, titre="", retour=True, **kwargs):
        super().__init__(**kwargs)
        self._racine = BoxLayout(orientation="vertical")
        self.barre = Barre(titre=titre, retour=retour)
        self._scroll = ScrollView(
            size_hint_y=1, bar_width=dp(6),
            scroll_type=["bars", "content"],
        )
        self._contenu = BoxLayout(
            orientation="vertical", size_hint_y=None,
            padding=(dp(14), dp(14)), spacing=dp(10),
        )
        self._contenu.bind(minimum_height=self._contenu.setter("height"))
        self._scroll.add_widget(self._contenu)
        self._racine.add_widget(self.barre)
        self._racine.add_widget(self._scroll)
        self.add_widget(self._racine)

    @property
    def contenu(self):
        return self._contenu

    def vider(self):
        self._contenu.clear_widgets()

    def ajouter(self, widget):
        self._contenu.add_widget(widget)
        return widget

    def definir_titre(self, titre):
        self.barre.titre = titre


Builder.load_string(KV_BASE)
