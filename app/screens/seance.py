"""Preparation de seances : selection, enregistrement, export PDF."""

import os
import time

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

from app.components.carte import Carte
from app.components.texte import TextePedago
from app.screens.base import (
    BoutonLarge,
    BoutonSelection,
    ChampSaisie,
    EcranBase,
    FiltreSpinner,
)
from app.services import content_service, pdf_service, seance_service


class SeanceScreen(EcranBase):
    """Editeur de seance + liste des seances enregistrees + export PDF."""

    def __init__(self, **kwargs):
        super().__init__(titre="Préparer une séance", **kwargs)
        self.chapitre_id = None
        self.lecons_sel = set()
        self.exercices_sel = set()
        self.corriges = False
        self._libelles_chapitres = {}

    # -- construction --------------------------------------------------
    def entrer(self, **_):
        self.vider()
        chapitres = content_service.chapitres()
        if self.chapitre_id is None:
            self.chapitre_id = chapitres[0]["id"]

        self._libelles_chapitres = {
            f"{c['ordre']}. {c['titre']}": c["id"] for c in chapitres
        }

        self.champ_titre = ChampSaisie(
            hint_text="Titre de la séance",
            text=self.champ_titre.text if getattr(self, "champ_titre", None)
            else f"Séance du {time.strftime('%d/%m/%Y')}",
        )
        self.ajouter(self.champ_titre)

        libelle_courant = next(
            (lib for lib, cid in self._libelles_chapitres.items()
             if cid == self.chapitre_id),
            next(iter(self._libelles_chapitres)),
        )
        self.spin_chapitre = FiltreSpinner(
            text=libelle_courant,
            values=list(self._libelles_chapitres.keys()),
        )
        self.spin_chapitre.bind(on_text=self._changer_chapitre)
        self.ajouter(self.spin_chapitre)

        self.ajouter(TextePedago("**Leçons à inclure**", taille=14))
        self._zone_lecons = self._nouvelle_zone()
        self.ajouter(self._zone_lecons)

        self.ajouter(TextePedago("**Exercices à inclure**", taille=14))
        self._zone_exercices = self._nouvelle_zone()
        self.ajouter(self._zone_exercices)

        self.champ_notes = ChampSaisie(
            hint_text="Notes personnelles (optionnel)",
            text=getattr(self, "_notes_courantes", ""),
        )
        self.champ_notes.multiline = True
        self.champ_notes.height = dp(90)
        self.ajouter(self.champ_notes)

        self.bouton_corriges = BoutonSelection(
            text="  Inclure les corrigés dans le PDF",
            selectionne=self.corriges,
        )
        self.bouton_corriges.bind(
            on_release=lambda *_: self._basculer_corriges()
        )
        self.ajouter(self.bouton_corriges)

        self._status = TextePedago("", taille=13)
        self.ajouter(self._status)

        actions = BoxLayout(size_hint_y=None, height=dp(50),
                            spacing=dp(10))
        enregistrer = BoutonLarge(text="Enregistrer")
        enregistrer.bind(on_release=lambda *_: self._enregistrer())
        exporter = BoutonLarge(text="Exporter en PDF", primaire=False)
        exporter.bind(on_release=lambda *_: self._exporter())
        actions.add_widget(enregistrer)
        actions.add_widget(exporter)
        self.ajouter(actions)

        self._remplir_zone(self._zone_lecons, "lecon")
        self._remplir_zone(self._zone_exercices, "exercice")

        self.ajouter(TextePedago("**Séances enregistrées**", taille=15))
        self._zone_enregistrees = self._nouvelle_zone()
        self.ajouter(self._zone_enregistrees)
        self._remplir_enregistrees()

    def _nouvelle_zone(self):
        zone = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(6),
        )
        zone.bind(minimum_height=zone.setter("height"))
        return zone

    def _changer_chapitre(self, spinner, libelle):
        nouveau = self._libelles_chapitres.get(libelle)
        if nouveau is None or nouveau == self.chapitre_id:
            return
        self.chapitre_id = nouveau
        self.lecons_sel.clear()
        self.exercices_sel.clear()
        self._remplir_zone(self._zone_lecons, "lecon")
        self._remplir_zone(self._zone_exercices, "exercice")
        self._dire("")

    def _remplir_zone(self, zone, type_):
        zone.clear_widgets()
        chapitre = content_service.chapitre(self.chapitre_id)

        if type_ == "lecon":
            elements = [
                (lecon["id"], f"{i}. {lecon['titre']}")
                for i, lecon in enumerate(chapitre["lecons"], 1)
            ]
            selection = self.lecons_sel
            basculer = self._basculer_lecon
        else:
            elements = []
            for exercice in content_service.exercices_de_chapitre(
                self.chapitre_id
            ):
                resume = (
                    exercice.get("enonce", [{}])[0].get("texte", "")
                    if exercice.get("enonce")
                    else exercice["id"]
                )
                resume = resume.replace("**", "")
                if len(resume) > 70:
                    resume = resume[:67].rstrip() + "…"
                elements.append(
                    (exercice["id"],
                     f"{exercice['id']} — {resume}")
                )
            selection = self.exercices_sel
            basculer = self._basculer_exercice

        if not elements:
            zone.add_widget(
                TextePedago("Aucun élément dans ce chapitre.",
                            taille=12, italique=True)
            )
            return

        for element_id, libelle in elements:
            bouton = BoutonSelection(
                text="  " + libelle,
                selectionne=element_id in selection,
            )
            bouton.bind(
                on_release=lambda _b, _id=element_id, _f=basculer:
                    _f(_id, _b)
            )
            zone.add_widget(bouton)

    # -- selections ----------------------------------------------------
    def _basculer_lecon(self, lecon_id, bouton):
        if lecon_id in self.lecons_sel:
            self.lecons_sel.discard(lecon_id)
            bouton.selectionne = False
        else:
            self.lecons_sel.add(lecon_id)
            bouton.selectionne = True

    def _basculer_exercice(self, exercice_id, bouton):
        if exercice_id in self.exercices_sel:
            self.exercices_sel.discard(exercice_id)
            bouton.selectionne = False
        else:
            self.exercices_sel.add(exercice_id)
            bouton.selectionne = True

    def _basculer_corriges(self):
        self.corriges = not self.corriges
        self.bouton_corriges.selectionne = self.corriges

    # -- actions -------------------------------------------------------
    def _dire(self, message, erreur=False):
        self._status.text = message
        self._status.couleur_speciale = (
            (0.9, 0.22, 0.27, 1) if erreur else None
        )

    def _construire_seance(self):
        chapitre = content_service.chapitre(self.chapitre_id)
        lecon_ids = [
            lecon["id"] for lecon in chapitre["lecons"]
            if lecon["id"] in self.lecons_sel
        ]
        exercice_ids = [
            exercice["id"]
            for exercice in content_service.exercices_de_chapitre(
                self.chapitre_id
            )
            if exercice["id"] in self.exercices_sel
        ]
        if not lecon_ids and not exercice_ids:
            self._dire(
                "Sélectionne au moins une leçon ou un exercice.",
                erreur=True,
            )
            return None
        titre = self.champ_titre.text.strip() or (
            f"Séance du {time.strftime('%d/%m/%Y')}"
        )
        self._notes_courantes = self.champ_notes.text
        return seance_service.creer(
            titre,
            chapitre_id=self.chapitre_id,
            lecon_ids=lecon_ids,
            exercice_ids=exercice_ids,
            notes=self.champ_notes.text.strip(),
            corriges=self.corriges,
        )

    def _enregistrer(self, *_):
        seance = self._construire_seance()
        if seance is None:
            return
        seance_service.enregistrer(seance)
        self._dire(f"Enregistrée : « {seance['titre']} »")
        self._remplir_enregistrees()

    def _exporter(self, *_):
        seance = self._construire_seance()
        if seance is None:
            return
        try:
            info = pdf_service.exporter_seance(seance)
        except ValueError as exc:
            self._dire(str(exc), erreur=True)
            return
        self._dire(
            f"PDF généré ({info['pages']} page(s), {info['taille']} o) : "
            f"{os.path.basename(info['chemin'])}\n{info['chemin']}"
        )

    # -- seances enregistrees -----------------------------------------
    def _remplir_enregistrees(self):
        self._zone_enregistrees.clear_widgets()
        seances = seance_service.lister()
        if not seances:
            self._zone_enregistrees.add_widget(
                TextePedago(
                    "Aucune séance enregistrée pour l'instant.",
                    taille=13, italique=True,
                )
            )
            return
        from kivy.utils import escape_markup

        for seance in seances:
            n_lecons, n_exercices = seance_service.resume(seance)
            ligne = BoxLayout(size_hint_y=None, height=dp(96),
                              spacing=dp(8))
            carte = Carte(
                icone="▤",
                titre=escape_markup(seance["titre"]),
                sous_texte=(
                    f"{time.strftime('%d/%m/%Y', time.localtime(seance['ts']))}"
                    f" · {n_lecons} leçon(s) · {n_exercices} exercice(s)"
                    + (" · corrigés inclus" if seance.get("corriges") else "")
                ),
                hauteur=dp(96),
            )
            carte.bind(
                on_release=lambda _btn, _s=seance: self._recharger(_s)
            )
            ligne.add_widget(carte)

            suppr = Button(
                text="✕",
                size_hint_x=None,
                width=dp(46),
                font_size="18sp",
                background_normal="",
                background_down="",
                background_color=(0.9, 0.22, 0.27, 1),
                color=(1, 1, 1, 1),
            )
            suppr._confirme = False
            suppr.bind(on_release=self._supprimer)
            ligne.add_widget(suppr)

            self._zone_enregistrees.add_widget(ligne)

    def _supprimer(self, bouton, *_):
        if not getattr(bouton, "_confirme", False):
            bouton._confirme = True
            bouton.text = "?"
            self._dire("Appuie encore sur ✕ pour confirmer la suppression.")
            return
        # Retrouver la seance correspondante : la ligne est l'index
        index = list(self._zone_enregistrees.children).index(
            bouton.parent
        )
        seances = seance_service.lister()
        # children est dans l'ordre inverse de l'ajout
        cible = seances[len(seances) - 1 - index]
        seance_service.supprimer(cible["id"])
        self._dire(f"Séance supprimée : « {cible['titre']} »")
        self._remplir_enregistrees()

    def _recharger(self, seance):
        self.chapitre_id = seance.get("chapitre_id") or self.chapitre_id
        self.lecons_sel = set(seance.get("lecon_ids") or [])
        self.exercices_sel = set(seance.get("exercice_ids") or [])
        self.corriges = bool(seance.get("corriges"))
        self._notes_courantes = seance.get("notes", "")
        self.entrer()
        self.champ_titre.text = seance["titre"]
        self._dire(f"Séance chargée : « {seance['titre']} »")
