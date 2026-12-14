"""Gestionnaire de navigation (ecrans + historique retour)."""

from kivy.uix.screenmanager import ScreenManager, SlideTransition


class Routeur(ScreenManager):
    """ScreenManager avec historique de navigation.

    Usage :
        routeur.enregistrer_fabrique("accueil", AccueilScreen)
        routeur.naviguer("accueil")
        routeur.retour()

    Un ecran peut implementer ``entrer(**kwargs)`` : appele a chaque
    navigation (rafraichit les donnees affichees).
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("transition", SlideTransition(duration=0.18))
        super().__init__(**kwargs)
        self._historique = []
        self._fabriques = {}

    def enregistrer(self, ecran):
        """Ajoute un ecran deja construit."""
        self.add_widget(ecran)
        self._fabriques[ecran.name] = lambda: ecran
        return ecran

    def enregistrer_fabrique(self, nom, fabrique):
        """Enregistre une fabrique d'ecran (classe ou callable)."""
        self._fabriques[nom] = fabrique

    @property
    def noms_ecrans(self):
        return {s.name for s in self.screens}

    def naviguer(self, nom, **kwargs):
        """Passe a l'ecran ``nom`` (cree a la demande), en historisant."""
        if nom not in self.noms_ecrans:
            fabrique = self._fabriques.get(nom)
            if fabrique is None:
                raise KeyError(f"ecran inconnu : {nom}")
            ecran = fabrique()
            ecran.name = nom
            self.add_widget(ecran)
        if self.current and self.current != nom:
            if not self._historique or self._historique[-1] != self.current:
                self._historique.append(self.current)
        self.current = nom
        ecran = self.get_screen(nom)
        if hasattr(ecran, "entrer"):
            ecran.entrer(**kwargs)
        return ecran

    def remplacer(self, nom, **kwargs):
        """Navigue sans creer d'entree d'historique supplementaire."""
        if nom in self.noms_ecrans:
            self._historique = [h for h in self._historique if h != nom]
        return self.naviguer(nom, **kwargs)

    def revenir(self):
        """Reviens a l'ecran precedent. Retourne False s'il n'y en a pas."""
        while self._historique:
            precedent = self._historique.pop()
            if precedent != self.current and precedent in self.noms_ecrans:
                self.current = precedent
                ecran = self.get_screen(precedent)
                if hasattr(ecran, "entrer"):
                    ecran.entrer()
                return True
        return False

    def oublier(self, nom):
        """Retire un ecran de l'historique (apres une connexion, etc.)."""
        self._historique = [h for h in self._historique if h != nom]

    def vider_historique(self):
        self._historique = []

    @property
    def profondeur(self):
        return len(self._historique)
