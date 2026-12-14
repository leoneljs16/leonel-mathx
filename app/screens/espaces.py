"""Espaces eleve et enseignant (authentification locale hors ligne)."""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.screens.base import BoutonLarge, ChampSaisie, EcranBase
from app.services import auth_service


def _cartes(ecran, entrees):
    """Ajoute une grille de cartes (icone, titre, sous-texte, cible)."""
    grille = GridLayout(cols=1, size_hint_y=None, spacing=dp(10))
    grille.bind(minimum_height=grille.setter("height"))
    app = App.get_running_app()
    for icone, titre, sous, cible in entrees:
        carte = Carte(icone=icone, titre=titre, sous_texte=sous,
                      hauteur=dp(92))
        carte.bind(on_release=lambda _btn, _app=app, _c=cible: _app.naviguer(_c))
        grille.add_widget(carte)
    return grille


class EspaceEleveScreen(EcranBase):
    """Menu de l'eleve : objectifs, cours, progression."""

    def __init__(self, **kwargs):
        super().__init__(titre="Espace élève", **kwargs)

    def entrer(self, **_):
        self.vider()
        self.ajouter(
            TextePedago(
                "Bienvenue ! Choisis ce que tu veux faire.",
                taille=14,
            )
        )
        self.ajouter(
            _cartes(self, (
                ("◎", "Objectifs & prérequis", "Ce que tu vas apprendre",
                 "objectifs"),
                ("∑", "Mes cours", "Les 6 chapitres du programme",
                 "chapitres"),
                ("✎", "M'exercer", "Exercices corrigés, auto-évaluation",
                 "pratique"),
                ("?", "Quiz notés", "Questions à choix, note sur 20",
                 "quiz"),
                ("△", "Atelier géométrie", "Règle, compas, médiatrice…",
                 "atelier_geo"),
                ("🎲", "Jeux", "4 jeux chronométrés, records enregistrés",
                 "jeux"),
                ("★", "Ma progression", "Points, badges et statistiques",
                 "progression"),
            ))
        )


class EnseignantLoginScreen(EcranBase):
    """Connexion enseignant : mot de passe defini localement la 1re fois."""

    def __init__(self, **kwargs):
        super().__init__(titre="Espace enseignant", **kwargs)

    def entrer(self, **_):
        self.vider()
        if auth_service.mot_de_passe_defini():
            self._formulaire_connexion()
        else:
            self._formulaire_creation()

    def _formulaire_creation(self):
        self.ajouter(
            TextePedago(
                "**Première utilisation :** choisis un mot de passe "
                "enseignant (il reste sur cet appareil, hors ligne).",
                taille=14,
            )
        )
        champ1 = ChampSaisie(hint_text="Mot de passe (4 caractères min.)",
                             password=True)
        champ2 = ChampSaisie(hint_text="Confirmer le mot de passe",
                             password=True)
        erreur = TextePedago("", taille=13, couleur_speciale=(0.9, 0.22, 0.27, 1))
        self.ajouter(champ1)
        self.ajouter(champ2)
        self.ajouter(erreur)

        bouton = BoutonLarge(text="Définir le mot de passe")
        bouton.bind(
            on_release=lambda *_: self._definir(champ1, champ2, erreur)
        )
        self.ajouter(bouton)

    def _definir(self, champ1, champ2, erreur):
        mdp, confirmation = champ1.text, champ2.text
        if len(mdp) < 4:
            erreur.text = "Le mot de passe doit contenir au moins 4 caractères."
            return
        if mdp != confirmation:
            erreur.text = "Les deux saisies ne correspondent pas."
            return
        auth_service.definir_mot_de_passe(mdp)
        app = App.get_running_app()
        app.naviguer("enseignant_menu")
        app.routeur.oublier("espace_enseignant")

    def _formulaire_connexion(self):
        self.ajouter(
            TextePedago("Saisis le mot de passe enseignant.", taille=14)
        )
        champ = ChampSaisie(hint_text="Mot de passe", password=True)
        erreur = TextePedago("", taille=13,
                             couleur_speciale=(0.9, 0.22, 0.27, 1))
        self.ajouter(champ)
        self.ajouter(erreur)

        bouton = BoutonLarge(text="Entrer")
        bouton.bind(on_release=lambda *_: self._connecter(champ, erreur))
        self.ajouter(bouton)

        self._champ_mdp = champ

    def _connecter(self, champ, erreur):
        if auth_service.verifier(champ.text):
            app = App.get_running_app()
            app.naviguer("enseignant_menu")
            app.routeur.oublier("espace_enseignant")
        else:
            erreur.text = "Mot de passe incorrect."
            champ.text = ""


class EspaceEnseignantScreen(EcranBase):
    """Menu enseignant (session ouverte) : outils de preparation."""

    def __init__(self, **kwargs):
        super().__init__(titre="Espace enseignant", **kwargs)

    def entrer(self, **_):
        self.vider()
        self.ajouter(
            TextePedago(
                "**Session enseignant ouverte** — prépare tes séances, "
                "explore la banque d'exercices et suis la progression.",
                taille=14,
            )
        )
        self.ajouter(
            _cartes(self, (
                ("∑", "Consulter les cours", "Chapitres, leçons, bilans",
                 "chapitres"),
                ("✎", "Banque d'exercices", "23 exercices filtrables",
                 "banque"),
                ("▤", "Préparer une séance", "Sélection + export PDF",
                 "seance"),
                ("±", "Calculatrice", "Priorités et opérations",
                 "calculatrice"),
                ("△", "Atelier géométrie", "Médiatrice, bissectrice, parallèle",
                 "atelier_geo"),
                ("◎", "Objectifs & prérequis", "Programme de la classe",
                 "objectifs"),
                ("★", "Progression", "Statistiques de travail",
                 "progression"),
            ))
        )

        bouton = BoutonLarge(text="Verrouiller la session", primaire=False)
        bouton.bind(
            on_release=lambda *_: App.get_running_app().naviguer("accueil")
        )
        self.ajouter(bouton)
