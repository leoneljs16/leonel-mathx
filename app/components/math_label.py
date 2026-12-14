"""Etiquette mathematique : KaTeX (WebView) sur Android, repli lisible.

- Sur Android, un ``HoteKaTeX`` affiche le document HTML genere par
  ``katex_html`` (KaTeX embarque, hors ligne) ; la hauteur est mesuree
  puis suit le widget dans le ``ScrollView``.
- Partout ailleurs (desktop, tests) — et si le WebView echoue — un
  ``TextePedago`` de repli affiche le texte lisible (LaTeX depouille
  par ``native.convertir``). Jamais de code LaTeX brut affiche comme
  s'il etait rendu.
"""

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty,
    ColorProperty,
    NumericProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout

from app.components.texte import TextePedago
from app.math_renderer import katex_html
from app.math_renderer.native import convertir

KV_MATH = """
<MathLabel>:
    orientation: "vertical"
    size_hint_y: None
"""


class MathLabel(BoxLayout):
    """Formule ou paragraphe a formules ``$...$`` (KaTeX + repli)."""

    texte = StringProperty("")
    display = BooleanProperty(False)
    gras = BooleanProperty(False)
    italique = BooleanProperty(False)
    taille = NumericProperty(15)
    aligne = StringProperty("left")
    couleur = ColorProperty(None, allownone=True)

    def __init__(self, texte="", **kwargs):
        super().__init__(texte=texte, **kwargs)
        self._hote = None
        if katex_html.ressources_disponibles():
            try:
                from app.math_renderer.webview_android import (
                    HoteKaTeX,
                    est_android,
                )

                if est_android():
                    self._hote = HoteKaTeX(
                        self, katex_html.WWW, self._fabrique_html
                    )
                    self.bind(pos=self._placer, size=self._placer)
            except Exception:
                self._hote = None
        if self._hote is None:
            self.add_widget(self._repli())
            self.height = self.minimum_height
            self.bind(minimum_height=self.setter("height"))
        else:
            self.height = dp(22)

    # ------------------------------------------------------------------
    def _repli(self):
        """Libelle texte lisible (identique a l'affichage d'avant Phase 5)."""
        if self.display:
            contenu = convertir(self.texte)
        else:
            contenu = self.texte
        return TextePedago(
            contenu,
            gras=self.gras,
            italique=self.italique,
            taille=self.taille,
            aligne=self.aligne,
            couleur_speciale=self.couleur,
        )

    def _couleur_css(self):
        if self.couleur is not None:
            rgb = self.couleur[:3]
        else:
            try:
                from kivy.app import App

                app = App.get_running_app()
                rgb = app.theme.texte[:3] if app else (0.106, 0.141, 0.188)
            except Exception:
                rgb = (0.106, 0.141, 0.188)
        r, g, b = (int(max(0.0, min(1.0, c)) * 255) for c in rgb)
        return f"#{r:02X}{g:02X}{b:02X}"

    def _fabrique_html(self, largeur):
        return katex_html.html_document(
            self.texte,
            display=self.display,
            couleur=self._couleur_css(),
            taille=self.taille,
            aligne="center" if self.display else self.aligne,
            gras=self.gras,
            italique=self.italique,
            largeur=largeur,
        )

    def _placer(self, *_):
        if self._hote is not None:
            self._hote.placer()

    def on_parent(self, _instance, parent):
        if parent is None and self._hote is not None:
            hote, self._hote = self._hote, None
            hote.detruire()


def etiquette(texte, taille=15, couleur=None, gras=False, italique=False,
              aligne="left"):
    """TextePedago si le texte est nu, MathLabel s'il contient ``$...$``."""
    if "$" in str(texte):
        return MathLabel(
            texte,
            taille=taille,
            couleur=couleur,
            gras=gras,
            italique=italique,
            aligne=aligne,
        )
    return TextePedago(
        texte,
        gras=gras,
        italique=italique,
        taille=taille,
        couleur_speciale=couleur,
        aligne=aligne,
    )


Builder.load_string(KV_MATH)
