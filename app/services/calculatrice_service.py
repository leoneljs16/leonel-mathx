"""Calculatrice a priorites (x et / avant + et -), testable sans interface."""

ERREUR = "Erreur"


class Calculatrice:
    """Machine a etats : entree courante + pile (noms, operateurs).

    Comportement attendu (calculatrice de college) :
      - priorites : 2 + 3 x 4 = 14 ;
      - division par zero -> « Erreur » ;
      - operations unaires : carre, racine, inverse, pourcentage, signe ;
      - « Ans » rappelle le dernier resultat.
    """

    def __init__(self):
        self.reinitialiser()

    # -- etat ----------------------------------------------------------
    def reinitialiser(self):
        self.entree = "0"          # nombre en cours de saisie
        self.saisie = False        # True si l'utilisateur tape un nombre
        self.nombres = []          # nombres saisis / calcules
        self.ops = []              # operateurs entre les nombres
        self.dernier = 0.0         # Ans
        self.erreur = False
        return self.affichage()

    @property
    def expression(self):
        """Historique lisible (« 12 + 5 = »)."""
        parties = []
        for nombre, op in zip(self.nombres, self.ops):
            parties.append(self._fmt(nombre))
            parties.append(op)
        if self.saisie or not self.nombres:
            parties.append(self.entree)
        return " ".join(parties)

    def affichage(self):
        return ERREUR if self.erreur else self.entree

    # -- saisie --------------------------------------------------------
    def chiffre(self, chiffre):
        if self.erreur:
            self.reinitialiser()
        if not self.saisie:
            self.entree = chiffre
            self.saisie = True
        elif self.entree == "0":
            self.entree = chiffre
        elif self.entree == "-0":
            self.entree = "-" + chiffre
        elif len(self.entree.replace("-", "").replace(".", "")) < 12:
            self.entree += chiffre
        return self.affichage()

    def virgule(self):
        if self.erreur:
            self.reinitialiser()
        if not self.saisie:
            self.entree = "0."
            self.saisie = True
        elif "." not in self.entree:
            self.entree += "."
        return self.affichage()

    def retour(self):
        """Supprime le dernier caractere saisi."""
        if self.erreur:
            return self.reinitialiser()
        if not self.saisie:
            return self.affichage()
        self.entree = self.entree[:-1] or "0"
        if self.entree in ("-", ""):
            self.entree = "0"
            self.saisie = False
        return self.affichage()

    def signe(self):
        if self.erreur:
            return self.affichage()
        if self.entree.startswith("-"):
            self.entree = self.entree[1:] or "0"
        else:
            self.entree = "-" + self.entree
        return self.affichage()

    # -- operateurs ----------------------------------------------------
    def _consommer_entree(self):
        """Pousse l'entree courante dans la pile si besoin."""
        if self.saisie or not self.nombres:
            self.nombres.append(float(self.entree))
            self.saisie = False

    def operateur(self, op):
        if self.erreur:
            return self.expression
        self._consommer_entree()
        if self.ops and len(self.ops) >= len(self.nombres):
            self.ops[-1] = op          # deux operateurs de suite : remplace
        else:
            self.ops.append(op)
        return self.expression

    def egal(self):
        if self.erreur:
            return self.affichage()
        if not self.nombres and not self.saisie:
            return self.affichage()
        if self.saisie or not self.nombres:
            self.nombres.append(float(self.entree))
            self.saisie = False
        elif self.ops and len(self.ops) >= len(self.nombres):
            # « 5 + = » : l'operande droit est le meme nombre
            self.nombres.append(self.nombres[-1])
        try:
            resultat = self._evaluer(self.nombres, self.ops)
        except ZeroDivisionError:
            self.erreur = True
            self.nombres, self.ops = [], []
            return ERREUR
        self.dernier = resultat
        self.entree = self._fmt(resultat)
        self.nombres, self.ops = [], []
        self.saisie = False
        return self.entree

    def _evaluer(self, nombres, ops):
        # Passe 1 : x et / s'appliquent immediatement au nombre suivant ;
        # + et - sont differees entre les valeurs ainsi obtenues.
        valeurs = [nombres[0]]
        signes = []
        for op, nombre in zip(ops, nombres[1:]):
            if op == "\u00d7":
                valeurs[-1] *= nombre
            elif op == "\u00f7":
                if nombre == 0:
                    raise ZeroDivisionError
                valeurs[-1] /= nombre
            else:
                signes.append(op)
                valeurs.append(nombre)
        resultat = valeurs[0]
        for signe, valeur in zip(signes, valeurs[1:]):
            resultat = resultat + valeur if signe == "+" else resultat - valeur
        return resultat

    # -- operations unaires -------------------------------------------
    def _unaire(self, fonction):
        if self.erreur:
            return self.affichage()
        try:
            valeur = fonction(float(self.entree))
        except (ValueError, ZeroDivisionError):
            self.erreur = True
            return ERREUR
        if valeur != valeur or valeur in (float("inf"), float("-inf")):
            self.erreur = True
            return ERREUR
        self.entree = self._fmt(valeur)
        self.saisie = False
        return self.entree

    def carre(self):
        return self._unaire(lambda v: v * v)

    def racine(self):
        import math

        def _rac(v):
            if v < 0:
                raise ValueError
            return math.sqrt(v)

        return self._unaire(_rac)

    def inverse(self):
        def _inv(v):
            if v == 0:
                raise ZeroDivisionError
            return 1.0 / v

        return self._unaire(_inv)

    def pourcent(self):
        return self._unaire(lambda v: v / 100.0)

    def pourcentage_de(self):
        """Pourcentage dans un calcul : « 200 + 10% » -> 200 + 20."""
        if self.erreur or not self.nombres:
            return self.pourcent()
        base = self.nombres[-1]
        valeur = base * float(self.entree) / 100.0
        self.entree = self._fmt(valeur)
        self.saisie = True
        return self.entree

    def rappeler(self):
        """Ans : rappelle le dernier resultat."""
        self.entree = self._fmt(self.dernier)
        self.saisie = True
        self.erreur = False
        return self.entree

    # -- formatage -----------------------------------------------------
    @staticmethod
    def _fmt(valeur):
        if isinstance(valeur, str):
            return valeur
        if valeur == int(valeur) and abs(valeur) < 1e15:
            return str(int(valeur))
        arrondi = round(valeur, 10)
        texte = f"{arrondi:.10g}"
        return texte
