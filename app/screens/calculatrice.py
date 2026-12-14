"""Calculatrice : operations avec priorites, boutons reels, affichage theme."""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label

from app.screens.base import EcranBase
from app.services.calculatrice_service import Calculatrice

# (action, role) : chiffre | op | action | egal
DISPOSITION = (
    ("C", "action"), ("⌫", "action"), ("%", "action"), ("÷", "op"),
    ("7", "chiffre"), ("8", "chiffre"), ("9", "chiffre"), ("×", "op"),
    ("4", "chiffre"), ("5", "chiffre"), ("6", "chiffre"), ("−", "op"),
    ("1", "chiffre"), ("2", "chiffre"), ("3", "chiffre"), ("+", "op"),
    ("±", "action"), ("0", "chiffre"), (".", "chiffre"), ("=", "egal"),
    ("x²", "action"), ("√", "action"), ("1/x", "action"),
    ("Ans", "action"),
)

KV_CALC = """
<CalcButton>:
    size_hint_y: None
    height: dp(54)
    font_size: "19sp"
    bold: self.role in ("op", "egal", "action")
    background_normal: ""
    background_down: ""
    background_color:
        (
        app.theme.accent if self.role == "op" else
        (app.theme.accent2 if self.role == "egal" else
        (app.theme.erreur if self.action in ("C", "⌫") else
        app.theme.surface))
        )
    color:
        (
        (0.1, 0.08, 0.05, 1) if self.role == "egal" else
        ((1, 1, 1, 1) if (self.role == "op" or self.action in ("C", "⌫"))
        else app.theme.texte)
        )
    canvas.after:
        Color:
            rgba: app.theme.bordure
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(8))
            width: 1
"""


class CalcButton(Button):
    """Bouton de la calculatrice : action (= contenu) + role (couleur)."""

    action = StringProperty("")
    role = StringProperty("chiffre")


class CalculatriceScreen(EcranBase):
    """Calculatrice de college : priorites, unaires, Ans, Erreur."""

    def __init__(self, **kwargs):
        super().__init__(titre="Calculatrice", **kwargs)
        self.calc = Calculatrice()

    def entrer(self, **_):
        self.vider()
        self.calc.reinitialiser()

        from app.core.theme import THEME

        self.label_expression = Label(
            text="",
            size_hint_y=None,
            height=dp(24),
            font_size="14sp",
            color=THEME.texte_doux,
            halign="right",
            valign="middle",
        )
        self.label_expression.bind(
            size=lambda w, s: setattr(w, "text_size", s)
        )
        self.ajouter(self.label_expression)

        self.label_resultat = Label(
            text="0",
            size_hint_y=None,
            height=dp(58),
            font_size="34sp",
            bold=True,
            color=THEME.texte,
            halign="right",
            valign="middle",
        )
        self.label_resultat.bind(
            size=lambda w, s: setattr(w, "text_size", s)
        )
        self.ajouter(self.label_resultat)

        grille = GridLayout(cols=4, size_hint_y=None, spacing=dp(8))
        grille.bind(minimum_height=grille.setter("height"))
        self._boutons = {}
        for action, role in DISPOSITION:
            bouton = CalcButton(action=action, role=role)
            bouton.bind(
                on_release=lambda _b: self._presser(_b.action)
            )
            self._boutons[action] = bouton
            grille.add_widget(bouton)
        self.ajouter(grille)

        self.ajouter(
            Label(
                text="Priorités : × et ÷ avant + et −   ·   "
                     "Ans rappelle le dernier résultat",
                size_hint_y=None,
                height=dp(34),
                font_size="12sp",
                color=THEME.texte_doux,
                halign="center",
                valign="middle",
            )
        )
        self._rafraichir()

    def _presser(self, action):
        calc = self.calc
        if action == "C":
            calc.reinitialiser()
        elif action == "⌫":
            calc.retour()
        elif action == "=":
            calc.egal()
        elif action == "±":
            calc.signe()
        elif action == "%":
            if calc.ops:
                calc.pourcentage_de()
            else:
                calc.pourcent()
        elif action == "x²":
            calc.carre()
        elif action == "√":
            calc.racine()
        elif action == "1/x":
            calc.inverse()
        elif action == "Ans":
            calc.rappeler()
        elif action in ("÷", "×", "−", "+"):
            calc.operateur(action)
        elif action == ".":
            calc.virgule()
        else:
            calc.chiffre(action)
        self._rafraichir()

    def _rafraichir(self):
        self.label_expression.text = self.calc.expression
        self.label_resultat.text = self.calc.affichage()


Builder.load_string(KV_CALC)
