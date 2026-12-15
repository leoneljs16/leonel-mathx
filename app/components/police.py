"""Police d'icones embarquee : DejaVuSans (glyphes UI hors Roboto).

Les polices systemes Android (Roboto) ne couvrent pas les pictogrammes
utilises par l'interface (etoiles, coches, fleches, cases...). La police
DejaVuSans est embarquee dans l'APK (``fonts/DejaVuSans.ttf``) et
applique a tous les ``Label`` par defaut — les kwargs ``font_name`` du
code restent prioritaires.
"""

import os

from kivy.lang import Builder

CHEMIN = "fonts/DejaVuSans.ttf"
NOM_KIVY = "DejaVuSans"


def police_icones():
    """Chemin de la police d'icones, avec repli sur le nom Kivy embarque."""
    if os.path.isfile(CHEMIN):
        return CHEMIN
    return NOM_KIVY


KV_POLICE = """
<Label>:
    font_name: "%s"
""" % police_icones()


Builder.load_string(KV_POLICE)
