"""Construction des widgets a partir des blocs pedagogiques JSON.

Schema (docs/schema-contenus.md) :
    paragraphe | liste | math | tableau | figure | note | boites
    (definition, propriete, methode, exemple, retenir, probleme, activite)

Les textes dans les cartes pedagogiques / tableaux / figures sont en
couleur constante (fond « papier » clair) ; les paragraphes libres suivent
le theme clair/sombre.
"""

from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex

from app.components.figure_view import FigureView
from app.components.math_label import MathLabel, etiquette
from app.components.texte import TextePedago
from app.core.theme import BOX_COULEURS, BOX_TITRES

BOITES = {
    "definition", "propriete", "methode", "exemple",
    "retenir", "probleme", "activite",
}

_PAPIER = (0.106, 0.141, 0.188, 1)      # texte sur fond clair
_BLANC = (1, 1, 1, 1)
_ACCENT = (0.106, 0.427, 0.878, 1)      # entete de tableau
_ALTERNES = ((1, 1, 1, 1), (0.957, 0.969, 0.984, 1))


def construire(blocs):
    """Retourne la liste de widgets correspondant a une liste de blocs."""
    widgets = []
    for bloc in blocs:
        type_ = bloc.get("type")
        if type_ == "paragraphe":
            widgets.append(etiquette(bloc.get("texte", "")))
        elif type_ == "liste":
            widgets.append(_liste(bloc))
        elif type_ == "math":
            widgets.append(
                MathLabel(
                    bloc.get("latex", ""),
                    display=True,
                    aligne="center",
                    taille=17,
                )
            )
        elif type_ == "tableau":
            widgets.append(_tableau(bloc.get("entetes", []),
                                    bloc.get("lignes", [])))
        elif type_ == "figure":
            widgets.append(_figure(bloc))
        elif type_ == "note":
            widgets.append(
                etiquette(bloc.get("texte", ""), italique=True, taille=13)
            )
        elif type_ in BOITES:
            widgets.append(_boite(bloc))
        elif "texte" in bloc:
            widgets.append(etiquette(bloc["texte"]))
    return widgets


def conteneur(blocs, padding=(dp(14), dp(10)), spacing=dp(8)):
    """Boite verticale contenant les widgets des blocs (hauteur auto)."""
    boite = BoxLayout(
        orientation="vertical", size_hint_y=None,
        padding=padding, spacing=spacing,
    )
    boite.bind(minimum_height=boite.setter("height"))
    for widget in construire(blocs):
        boite.add_widget(widget)
    return boite


# ----------------------------------------------------------------------
def _liste(bloc):
    boite = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
    boite.bind(minimum_height=boite.setter("height"))
    enumere = bool(bloc.get("enumere"))
    for i, item in enumerate(bloc.get("items", []), start=1):
        texte = item.get("texte", "") if isinstance(item, dict) else str(item)
        prefixe = f"{i}. " if enumere else "• "
        boite.add_widget(etiquette(prefixe + texte))
    return boite


def _boite(bloc):
    """Carte pedagogique : bandeau colore + corps sur fond teinte."""
    type_ = bloc["type"]
    couleur_titre, couleur_fond = BOX_COULEURS.get(
        type_, ("#5A6B7B", "#F4F7FB")
    )
    titre = bloc.get("titre") or BOX_TITRES.get(type_, type_.capitalize())

    racine = BoxLayout(
        orientation="vertical", size_hint_y=None, spacing=0,
    )
    racine.bind(minimum_height=racine.setter("height"))

    with racine.canvas.before:
        Color(*get_color_from_hex(couleur_fond))
        fond = RoundedRectangle(radius=[dp(10)] * 4)
    racine.bind(
        pos=lambda i, v: setattr(fond, "pos", v),
        size=lambda i, v: setattr(fond, "size", v),
    )

    entete = BoxLayout(
        size_hint_y=None, padding=(dp(12), dp(7)), spacing=0,
    )
    entete.bind(minimum_height=entete.setter("height"))
    with entete.canvas.before:
        Color(*get_color_from_hex(couleur_titre))
        bandeau = RoundedRectangle(radius=[dp(10), dp(10), 0, 0])
    entete.bind(
        pos=lambda i, v: setattr(bandeau, "pos", v),
        size=lambda i, v: setattr(bandeau, "size", v),
    )
    entete.add_widget(
        TextePedago(titre, gras=True, taille=13.5, couleur_speciale=_BLANC)
    )

    corps = BoxLayout(
        orientation="vertical", size_hint_y=None,
        padding=(dp(12), dp(8)), spacing=dp(6),
    )
    corps.bind(minimum_height=corps.setter("height"))
    for widget in construire(bloc.get("corps", [])):
        corps.add_widget(widget)

    racine.add_widget(entete)
    racine.add_widget(corps)
    return racine


def _figure(bloc):
    from app.services import content_service

    donnees = content_service.figure(bloc["ref"])
    boite = BoxLayout(
        orientation="vertical", size_hint_y=None,
        padding=(dp(4), dp(4)), spacing=dp(4),
    )
    boite.bind(minimum_height=boite.setter("height"))
    boite.add_widget(FigureView(donnees))
    if bloc.get("legende"):
        boite.add_widget(
            etiquette(
                "Fig. — " + bloc["legende"],
                taille=12,
                italique=True,
                aligne="center",
            )
        )
    return boite


# ----------------------------------------------------------------------
def _tableau(entetes, lignes):
    """Tableau : entete surligne + lignes alternees, defilement si large."""
    n = max(len(entetes), 1)
    lignes_data = [list(entetes)] + [list(r) for r in lignes]
    large = n > 4

    conteneur_tab = BoxLayout(
        orientation="vertical", size_hint_y=None, spacing=dp(1),
        padding=(dp(2), dp(2)),
    )
    conteneur_tab.bind(minimum_height=conteneur_tab.setter("height"))

    with conteneur_tab.canvas.before:
        Color(1, 1, 1, 1)
        fond_tab = RoundedRectangle(radius=[dp(8)] * 4)
    conteneur_tab.bind(
        pos=lambda i, v: setattr(fond_tab, "pos", v),
        size=lambda i, v: setattr(fond_tab, "size", v),
    )

    for index, valeurs in enumerate(lignes_data):
        premiere = index == 0
        conteneur_tab.add_widget(
            _ligne(valeurs, premiere=premiere,
                   fond=_ALTERNES[index % 2])
        )

    if not large:
        return conteneur_tab

    scroll = ScrollView(
        size_hint_y=None, do_scroll_x=True, do_scroll_y=False,
        bar_width=dp(5), scroll_type=["bars", "content"],
    )
    scroll.add_widget(conteneur_tab)
    conteneur_tab.size_hint_x = None

    def _largeur(scroll_, largeur_):
        conteneur_tab.width = max(largeur_, n * dp(88))

    scroll.bind(width=_largeur)
    conteneur_tab.bind(minimum_height=lambda i, h: setattr(scroll, "height", h))
    scroll.height = conteneur_tab.minimum_height
    return scroll


def _ligne(valeurs, premiere=False, fond=(1, 1, 1, 1)):
    """Une ligne : cellules a largeur egale, hauteur = plus haute cellule."""
    rang = BoxLayout(
        orientation="horizontal", size_hint_y=None, spacing=dp(1),
        padding=(dp(1), dp(5)),
    )

    with rang.canvas.before:
        couleur = Color(*(_ACCENT if premiere else fond))
        rect = Rectangle()
    rang.bind(
        pos=lambda i, v: setattr(rect, "pos", v),
        size=lambda i, v: setattr(rect, "size", v),
    )

    def _maj_hauteur(inst, *_):
        hauteurs = [c.height for c in inst.children]
        if hauteurs:
            inst.height = max(hauteurs) + dp(10)

    rang.bind(children=_maj_hauteur)

    for valeur in valeurs:
        cellule = etiquette(
            str(valeur),
            taille=12.5,
            gras=premiere,
            couleur=_BLANC if premiere else _PAPIER,
        )
        cellule.bind(height=_maj_hauteur)
        rang.add_widget(cellule)

    return rang
