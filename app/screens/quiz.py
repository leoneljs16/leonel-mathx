"""Quiz notes : liste, deroule question par question, score sur 20."""

from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

from app.components.carte import Carte
from app.components.math_label import etiquette
from app.components.texte import TextePedago, mise_en_forme
from app.screens.base import BoutonLarge, EcranBase
from app.services import quiz_service

KV_QUIZ = """
<QuizOption>:
    size_hint_y: None
    height: dp(50)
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
    font_size: "14.5sp"
    halign: "left"
    valign: "middle"
    text_size: self.width - dp(24), self.height - dp(8)
    opacity: 0.6 if self.etat == "neutre" else 1
"""


class QuizOption(Button):
    """Option de reponse : etat = '' | bon | mauvais | neutre."""

    etat = StringProperty("")


class QuizListScreen(EcranBase):
    """Les 6 quiz du cours, avec record personnel."""

    def __init__(self, **kwargs):
        super().__init__(titre="Quiz notés", **kwargs)

    def entrer(self, **_):
        self.vider()
        self.ajouter(
            TextePedago(
                "Une question à la fois, correction immédiate, "
                "note sur 20 et points en plus.",
                taille=14,
            )
        )
        from kivy.app import App

        app = App.get_running_app()
        for quiz in quiz_service.lister():
            n_questions = len(quiz["questions"])
            if quiz["meilleur"]:
                record = f"Record : {quiz['meilleur']}/{n_questions}"
            else:
                record = "Pas encore tenté"
            carte = Carte(
                icone="?",
                titre=quiz["titre"],
                sous_texte=(
                    f"{n_questions} questions · {record} "
                    f"({quiz['tentatives']} tentative(s))"
                ),
                hauteur=dp(96),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _id=quiz["id"]:
                    _app.naviguer("quiz_jeu", quiz_id=_id)
            )
            self.ajouter(carte)


class QuizJeuScreen(EcranBase):
    """Deroule d'un quiz : reponse, explication, puis score /20."""

    def __init__(self, **kwargs):
        super().__init__(titre="Quiz", **kwargs)
        self.quiz_id = None
        self._horloge = None
        self._chrono_reste = 0
        self._label_chrono = None
        self._chrono = None

    def entrer(self, quiz_id=None, **_):
        if quiz_id:
            self.quiz_id = quiz_id
        if not self.quiz_id:
            return
        from app.services import content_service

        quiz = content_service.quiz_par_id(self.quiz_id)
        self.titre_quiz = quiz["titre"]
        self.questions = quiz["questions"]
        self.index = 0
        self.score = 0
        self._afficher_question()

    def _afficher_question(self):
        self._arreter_chrono()
        self.vider()
        question = self.questions[self.index]
        total = len(self.questions)
        self.definir_titre(
            f"{self.titre_quiz} — {self.index + 1}/{total}"
        )
        self.ajouter(
            TextePedago(
                f"Question **{self.index + 1}** sur **{total}**"
                f" · bonnes réponses : **{self.score}**",
                taille=13,
            )
        )
        self._label_chrono = TextePedago("", taille=13, aligne="center")
        self.ajouter(self._label_chrono)
        self._chrono = quiz_service.chrono(self.quiz_id)
        self._chrono_reste = int(self._chrono or 0)
        self._maj_chrono()
        if self._chrono:
            self._horloge = Clock.schedule_interval(self._tiquer, 1)
        self.ajouter(etiquette(question["q"], taille=16))

        self._options = []
        for choix, texte in enumerate(question["options"]):
            bouton = QuizOption()
            bouton.markup = True
            bouton.text = mise_en_forme(texte)
            bouton.bind(
                on_release=lambda _b, _c=choix: self._repondre(_c)
            )
            self._options.append(bouton)
            self.ajouter(bouton)
        self._repondu = False

    def _maj_chrono(self):
        if self._label_chrono is None:
            return
        if self._chrono:
            self._label_chrono.text = f"⏱ **{self._chrono_reste} s**"
        else:
            self._label_chrono.text = ""

    def _tiquer(self, _dt):
        if not self._chrono:
            self._arreter_chrono()
            return False
        # l'horloge s'arrete toute seule si l'on quitte le quiz
        if self.manager is not None and self.manager.current != self.name:
            self._arreter_chrono()
            return False
        self._chrono_reste -= 1
        self._maj_chrono()
        if self._chrono_reste <= 0:
            self._repondre(-1)  # temps ecoule : explication sans score
            return False
        return True

    def _arreter_chrono(self):
        if self._horloge is not None:
            self._horloge.cancel()
            self._horloge = None

    def _repondre(self, choix):
        if self._repondu:
            return
        self._repondu = True
        self._arreter_chrono()
        question = self.questions[self.index]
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
                question["explication"], taille=13, italique=True
            )
        )
        dernier = self.index == len(self.questions) - 1
        bouton = BoutonLarge(
            text="Voir mon score" if dernier else "Question suivante ▸"
        )
        bouton.bind(on_release=lambda *_: self._suivant())
        self.ajouter(bouton)

    def _suivant(self):
        self.index += 1
        if self.index >= len(self.questions):
            self._fin()
        else:
            self._afficher_question()

    def _fin(self):
        from app.core.theme import THEME

        self.vider()
        total = len(self.questions)
        resultat = quiz_service.enregistrer_resultat(
            self.quiz_id, self.score, total
        )
        self.definir_titre("Résultat du quiz")

        self.ajouter(
            TextePedago(
                f"**{self.score}** bonne(s) réponse(s) sur "
                f"**{total}**",
                taille=18,
                aligne="center",
            )
        )
        mention = (
            " — **Nouveau record !**" if resultat["record"] else ""
        )
        self.ajouter(
            TextePedago(
                f"Note : **{resultat['note']}/20**{mention}",
                taille=16,
                aligne="center",
                couleur_speciale=THEME.accent2 if resultat["record"]
                else None,
            )
        )
        if resultat["points"]:
            self.ajouter(
                TextePedago(
                    f"+{resultat['points']} points "
                    f"(total : {resultat['total_points']})",
                    taille=14,
                    aligne="center",
                    couleur_speciale=THEME.succes,
                )
            )
        badge = resultat.get("badge")
        if badge:
            self.ajouter(
                TextePedago(
                    f"Badge « {badge['nom']} » débloqué !",
                    taille=14,
                    aligne="center",
                    couleur_speciale=THEME.succes,
                )
            )

        actions = BoxLayout(size_hint_y=None, height=dp(50),
                            spacing=dp(10))
        recommencer = BoutonLarge(text="Recommencer", primaire=False)
        recommencer.bind(on_release=lambda *_: self.entrer())
        retour = BoutonLarge(text="Retour aux quiz")
        retour.bind(
            on_release=lambda *_: self._app().naviguer("quiz")
        )
        actions.add_widget(recommencer)
        actions.add_widget(retour)
        self.ajouter(actions)

    @staticmethod
    def _app():
        from kivy.app import App

        return App.get_running_app()


Builder.load_string(KV_QUIZ)
