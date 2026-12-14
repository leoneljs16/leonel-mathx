"""Jeux interactifs (Phase 7) : menu des 4 jeux + partie chronometree.

Chaque partie compte N manches ; le score est enregistre en base
(table ``jeux_scores``) : meilleur score et nombre de parties.
Aucun point de progression n'est accorde (les 64 points du cours
restent reserves aux exercices et quiz).
"""

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

from app.components.carte import Carte
from app.components.math_label import etiquette
from app.components.texte import TextePedago
from app.core.theme import THEME
from app.screens.base import BoutonLarge, EcranBase
from app.services import jeux_service

KV_JEUX = """
<OptionJeu>:
    background_normal: ""
    background_down: ""
    background_color:
        (
        app.theme.succes if self.etat == "bon" else
        (app.theme.erreur if self.etat == "mauvais" else app.theme.surface)
        )
    color:
        (
        (1, 1, 1, 1) if self.etat in ("bon", "mauvais")
        else (app.theme.texte_doux if self.etat == "neutre"
        else app.theme.texte)
        )
    font_size: "16sp"
    halign: "center"
    valign: "middle"
    text_size: self.width - dp(24), self.height - dp(8)
    opacity: 0.6 if self.etat == "neutre" else 1
"""


class OptionJeu(Button):
    """Option d'un jeu : etat = '' | bon | mauvais | neutre.

    Texte nu (nombres) ou formule ``$...$`` affichee en enfant centre.
    """

    etat = StringProperty("")

    def __init__(self, texte="", **kwargs):
        super().__init__(**kwargs)
        self._formule = None
        if "$" in str(texte):
            self.text = ""
            self._formule = etiquette(texte, taille=18, aligne="center")
            self.add_widget(self._formule)
            self.bind(size=self._placer, pos=self._placer)
        else:
            self.text = str(texte)

    def _placer(self, *_):
        if self._formule is None:
            return
        forme = self._formule
        forme.width = self.width
        forme.pos = (
            self.x,
            self.y + max(0.0, (self.height - forme.height) / 2.0),
        )


class JeuxListScreen(EcranBase):
    """Menu des 4 jeux : une carte par jeu, record affiche."""

    def __init__(self, **kwargs):
        super().__init__(titre="Jeux", **kwargs)

    def entrer(self, **_):
        self.vider()
        self.ajouter(
            TextePedago(
                "Quatre jeux pour t'entraîner : calcule vite, compare "
                "les nombres et les fractions, déchiffre les suites. "
                "Tes records restent enregistrés sur l'appareil.",
                taille=14,
            )
        )
        app = App.get_running_app()
        for cfg in jeux_service.lister():
            manches = cfg.get("manches", 8)
            if cfg["meilleur"]:
                record = f"Record : {cfg['meilleur']}/{manches}"
            else:
                record = "Pas encore joué"
            carte = Carte(
                icone=cfg["icone"],
                titre=cfg["titre"],
                sous_texte=f"{cfg['description']} · {record}",
                hauteur=dp(96),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _id=cfg["id"]:
                    _app.naviguer("jeu", jeu_id=_id)
            )
            self.ajouter(carte)


class JeuScreen(EcranBase):
    """Partie d'un jeu : N manches, correction, score et record."""

    def __init__(self, **kwargs):
        super().__init__(titre="Jeu", **kwargs)
        self.jeu_id = None
        self.cfg = None
        self.manches = 8
        self.index = 0
        self.score = 0
        self.question = {}
        self._options = []
        self._repondu = False
        self._horloge = None
        self._chrono_reste = 0
        self._utilises = []
        self._entete = None

    def entrer(self, jeu_id=None, **_):
        if jeu_id:
            self.jeu_id = jeu_id
        if not self.jeu_id:
            return
        self._arreter_chrono()
        self.cfg = jeux_service.jeu(self.jeu_id)
        self.manches = int(self.cfg.get("manches", 8))
        self.index = 0
        self.score = 0
        self._utilises = []
        self._afficher_manche()

    # ------------------------------------------------------------------
    def _afficher_manche(self):
        self._arreter_chrono()
        question = jeux_service.generer(
            self.jeu_id, exclusion=self._utilises
        )
        if "index" in question:
            self._utilises.append(question["index"])
        self.question = question
        self._options = []
        self._repondu = False

        self.vider()
        self.definir_titre(
            f"{self.cfg['titre']} — {self.index + 1}/{self.manches}"
        )
        self._entete = TextePedago("", taille=13)
        self.ajouter(self._entete)
        self._maj_entete()
        self.ajouter(
            etiquette(question["enonce"], taille=17, aligne="center")
        )

        if question.get("type") == "gauche_droite":
            rang = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(76),
                spacing=dp(10),
            )
            for choix, texte in enumerate(question["options"]):
                bouton = OptionJeu(texte)
                bouton.size_hint_y = 1
                bouton.bind(
                    on_release=lambda _b, c=choix: self._repondre(c)
                )
                rang.add_widget(bouton)
                self._options.append(bouton)
            self.ajouter(rang)
        else:
            for choix, texte in enumerate(question["options"]):
                bouton = OptionJeu(texte)
                bouton.size_hint_y = None
                bouton.height = dp(54)
                bouton.bind(
                    on_release=lambda _b, c=choix: self._repondre(c)
                )
                self.ajouter(bouton)
                self._options.append(bouton)

        self._demarrer_chrono()

    def _maj_entete(self):
        if self._entete is None:
            return
        texte = (
            f"Manche **{self.index + 1}/{self.manches}**"
            f" · score **{self.score}**"
        )
        if self.cfg and self.cfg.get("chrono"):
            texte += f" · ⏱ **{self._chrono_reste} s**"
        self._entete.text = texte

    def _demarrer_chrono(self):
        chrono = (self.cfg or {}).get("chrono")
        self._chrono_reste = int(chrono or 0)
        self._maj_entete()
        if chrono:
            self._horloge = Clock.schedule_interval(self._tiquer, 1)

    def _tiquer(self, _dt):
        if not (self.cfg or {}).get("chrono"):
            self._arreter_chrono()
            return False
        # l'horloge s'arrete toute seule si l'on quitte le jeu
        if self.manager is not None and self.manager.current != self.name:
            self._arreter_chrono()
            return False
        self._chrono_reste -= 1
        self._maj_entete()
        if self._chrono_reste <= 0:
            self._repondre(-1)  # temps ecoule : explication sans score
            return False
        return True

    def _arreter_chrono(self):
        if self._horloge is not None:
            self._horloge.cancel()
            self._horloge = None

    # ------------------------------------------------------------------
    def _repondre(self, choix):
        if self._repondu:
            return
        self._repondu = True
        self._arreter_chrono()
        question = self.question
        bonne = question["reponse"]
        if choix == bonne:
            self.score += 1
        for index, bouton in enumerate(self._options):
            if index == bonne:
                bouton.etat = "bon"
            elif index == choix:
                bouton.etat = "mauvais"
            else:
                bouton.etat = "neutre"

        if choix == -1:
            self.ajouter(
                TextePedago(
                    "**Temps écoulé !**",
                    taille=13,
                    aligne="center",
                    couleur_speciale=(0.9, 0.22, 0.27, 1),
                )
            )
        self.ajouter(
            etiquette(
                question.get("explication", ""),
                taille=13,
                italique=True,
            )
        )
        dernier = self.index >= self.manches - 1
        bouton = BoutonLarge(
            text="Voir mon score" if dernier else "Manche suivante ▸"
        )
        bouton.bind(on_release=lambda *_: self._suivant())
        self.ajouter(bouton)

    def _suivant(self):
        self.index += 1
        if self.index >= self.manches:
            self._fin()
        else:
            self._afficher_manche()

    def _fin(self):
        self._arreter_chrono()
        resultat = jeux_service.enregistrer_score(
            self.jeu_id, self.score, self.manches
        )
        self.vider()
        self.definir_titre("Partie terminée")
        self.ajouter(
            TextePedago(
                f"**{self.score}** / **{self.manches}**",
                taille=26,
                aligne="center",
            )
        )
        mention = " — **Nouveau record !**" if resultat["record"] else ""
        self.ajouter(
            TextePedago(
                f"Meilleur score : **{resultat['meilleur']}"
                f"/{self.manches}**{mention}",
                taille=15,
                aligne="center",
                couleur_speciale=(
                    THEME.succes if resultat["record"] else None
                ),
            )
        )
        actions = BoxLayout(
            size_hint_y=None, height=dp(50), spacing=dp(10)
        )
        recommencer = BoutonLarge(text="Recommencer", primaire=False)
        recommencer.bind(on_release=lambda *_: self.entrer())
        retour = BoutonLarge(text="Retour aux jeux")
        retour.bind(on_release=lambda *_: self._app().naviguer("jeux"))
        actions.add_widget(recommencer)
        actions.add_widget(retour)
        self.ajouter(actions)

    @staticmethod
    def _app():
        return App.get_running_app()


Builder.load_string(KV_JEUX)
