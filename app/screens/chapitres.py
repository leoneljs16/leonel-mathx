"""Ecrans des chapitres : liste, detail de chapitre, lecon."""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.screens.base import BoutonLarge, EcranBase
from app.services import content_service


class ChapitresScreen(EcranBase):
    """Liste des 6 chapitres du programme."""

    def __init__(self, **kwargs):
        super().__init__(titre="Chapitres", **kwargs)

    def entrer(self, **_):
        app = App.get_running_app()
        self.vider()
        self.ajouter(
            TextePedago(
                "Programme de mathématiques — classe de 6e "
                "(FRP Madagascar, T6 révisé).",
                taille=13,
                italique=True,
            )
        )
        for chapitre in content_service.chapitres():
            n_lecons = len(chapitre["lecons"])
            n_exos = len(chapitre.get("exercice_ids", []))
            resume = chapitre["resume"]
            if len(resume) > 90:
                resume = resume[:87].rstrip() + "…"
            carte = Carte(
                icone=chapitre["composante"],
                titre=f"{chapitre['ordre']}. {chapitre['titre']}",
                sous_texte=(
                    f"{resume}\n{n_lecons} leçons · {n_exos} exercices"
                ),
                hauteur=dp(116),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _id=chapitre["id"]:
                    _app.naviguer("chapitre", chapitre_id=_id)
            )
            self.ajouter(carte)


class ChapitreScreen(EcranBase):
    """Detail d'un chapitre : objectifs, lecons, bilan."""

    def __init__(self, **kwargs):
        super().__init__(titre="Chapitre", **kwargs)
        self.chapitre_id = None

    def entrer(self, chapitre_id=None, **_):
        if chapitre_id is None:
            chapitre_id = self.chapitre_id
        if chapitre_id is None:
            return
        self.chapitre_id = chapitre_id
        app = App.get_running_app()

        chapitre = content_service.chapitre(chapitre_id)
        self.vider()
        self.definir_titre(
            f"Chapitre {chapitre['ordre']} · {chapitre['titre']}"
        )

        self.ajouter(TextePedago(chapitre["titre"], taille=20, gras=True))
        self.ajouter(TextePedago(chapitre["resume"], taille=13))

        if chapitre.get("objectifs"):
            from app.components.bloc_view import construire

            self.ajouter(TextePedago("[b]Objectifs[/b]", taille=15))
            for widget in construire([
                {"type": "liste", "enumere": True,
                 "items": chapitre["objectifs"]}
            ]):
                self.ajouter(widget)

        self.ajouter(TextePedago("[b]Leçons[/b]", taille=15))
        for i, lecon in enumerate(chapitre["lecons"], start=1):
            carte = Carte(
                icone=str(i),
                titre=lecon["titre"],
                sous_texte=f"{len(lecon['blocs'])} parties",
                hauteur=dp(86),
            )
            carte.bind(
                on_release=lambda _btn, _app=app, _c=chapitre_id, _l=lecon["id"]:
                    _app.naviguer("lecon", chapitre_id=_c, lecon_id=_l)
            )
            self.ajouter(carte)

        if chapitre.get("bilan"):
            self.ajouter(TextePedago("[b]Bilan du chapitre[/b]", taille=15))
            from app.components.bloc_view import conteneur

            self.ajouter(conteneur(chapitre["bilan"]))

        n_exos = len(chapitre.get("exercice_ids", []))
        self.ajouter(
            TextePedago(
                f"{n_exos} exercices liés à ce chapitre — "
                "disponibles dans l'espace élève.",
                taille=13,
                italique=True,
            )
        )


class LeconScreen(EcranBase):
    """Affichage complet d'une lecon (blocs pedagogiques)."""

    def __init__(self, **kwargs):
        super().__init__(titre="Leçon", **kwargs)
        self.chapitre_id = None
        self.lecon_id = None

    def entrer(self, chapitre_id=None, lecon_id=None, **_):
        if chapitre_id is None:
            chapitre_id = self.chapitre_id
        if lecon_id is None:
            lecon_id = self.lecon_id
        if chapitre_id is None or lecon_id is None:
            return
        self.chapitre_id = chapitre_id
        self.lecon_id = lecon_id

        chapitre = content_service.chapitre(chapitre_id)
        lecons = chapitre["lecons"]
        index = next(
            (i for i, l in enumerate(lecons) if l["id"] == lecon_id), None
        )
        if index is None:
            return
        lecon = lecons[index]

        self.vider()
        self.definir_titre(
            f"Chapitre {chapitre['ordre']} · Leçon {index + 1}"
        )
        self.ajouter(TextePedago(lecon["titre"], taille=19, gras=True))

        from app.components.bloc_view import conteneur

        self.ajouter(conteneur(lecon["blocs"]))

        # Navigation precedente / suivante
        navigation = BoxLayout(
            size_hint_y=None, height=dp(50), spacing=dp(10),
        )
        app = App.get_running_app()

        if index > 0:
            prec = BoutonLarge(text="‹ Précédente", primaire=False)
            prec.bind(
                on_release=lambda _btn, _app=app, _c=chapitre_id,
                    _l=lecons[index - 1]["id"]:
                    _app.naviguer("lecon", chapitre_id=_c, lecon_id=_l)
            )
            navigation.add_widget(prec)
        else:
            retour = BoutonLarge(text="‹ Chapitre", primaire=False)
            retour.bind(
                on_release=lambda _btn, _app=app, _c=chapitre_id:
                    _app.naviguer("chapitre", chapitre_id=_c)
            )
            navigation.add_widget(retour)

        if index < len(lecons) - 1:
            suiv = BoutonLarge(text="Suivante ›")
            suiv.bind(
                on_release=lambda _btn, _app=app, _c=chapitre_id,
                    _l=lecons[index + 1]["id"]:
                    _app.naviguer("lecon", chapitre_id=_c, lecon_id=_l)
            )
            navigation.add_widget(suiv)

        self.ajouter(navigation)
