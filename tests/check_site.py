#!/usr/bin/env python3
"""Vérifications du site statique Léonel MathX (liens, pages, JSON, quiz, formules).

Usage : python3 tests/check_site.py
Sortie : 0 si tout est OK, 1 sinon.
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

ERRORS: list[str] = []
WARNINGS: list[str] = []


def error(msg: str) -> None:
    ERRORS.append(msg)


def warn(msg: str) -> None:
    WARNINGS.append(msg)


class PageParser(HTMLParser):
    """Collecte href/src/defer et les textes de page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[str] = []
        self.ids: set[str] = set()
        self.has_mathjax_config = False
        self.scripts: list[str] = []
        self._in_script = False
        self._script_src: str | None = None
        self._script_body: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = dict(attrs)
        if d.get("id"):
            self.ids.add(d["id"])
        if tag in ("a", "link") and d.get("href"):
            self.refs.append(d["href"])
        if tag in ("img", "source") and d.get("src"):
            self.refs.append(d["src"])
        if tag == "script":
            if d.get("src"):
                self.refs.append(d["src"])
                self._in_script = True
                self._script_src = d["src"]
                self._script_body = []
            else:
                # Script inline : on lit son corps pour détecter la config MathJax.
                self._in_script = True
                self._script_src = None
                self._script_body = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_script:
            body = "".join(self._script_body)
            if self._script_src:
                self.scripts.append(self._script_src)
            elif "MathJax" in body:
                self.has_mathjax_config = True
            self._in_script = False
            self._script_src = None

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._script_body.append(data)


def check_required_files() -> None:
    required = [
        "index.html",
        "cours.html",
        "exercices.html",
        "ressources.html",
        "quiz.html",
        "404.html",
        ".nojekyll",
        "css/style.css",
        "js/app.js",
        "js/accueil.js",
        "js/cours.js",
        "js/exercices.js",
        "js/ressources.js",
        "js/quiz.js",
        "data/cours.json",
        "data/exercices.json",
        "data/ressources.json",
        "data/quiz.json",
        "vendor/bootstrap/css/bootstrap.min.css",
        "vendor/bootstrap/js/bootstrap.bundle.min.js",
        "vendor/bootstrap-icons/bootstrap-icons.css",
        "vendor/bootstrap-icons/fonts/bootstrap-icons.woff2",
    ]
    for rel in required:
        if not (SITE / rel).is_file():
            error(f"Fichier manquant : site/{rel}")


def check_local_ref(page: Path, ref: str) -> None:
    if ref.startswith(("http://", "https://", "//", "data:", "mailto:", "tel:", "#")):
        return
    path_part = ref.split("?", 1)[0].split("#", 1)[0]
    if not path_part:
        return
    target = (page.parent / path_part).resolve()
    try:
        target.relative_to(SITE.resolve())
    except ValueError:
        error(f"{page.name} : lien sortant du site -> {ref}")
        return
    if not target.exists():
        error(f"{page.name} : lien cassé -> {ref}")


PAGES = ["index.html", "cours.html", "exercices.html", "ressources.html", "quiz.html", "404.html"]
NAV_TARGETS = {"index.html", "cours.html", "exercices.html", "ressources.html", "quiz.html"}


def check_pages() -> dict[str, PageParser]:
    parsed: dict[str, PageParser] = {}
    for name in PAGES:
        page = SITE / name
        if not page.is_file():
            continue
        parser = PageParser()
        parser.feed(page.read_text(encoding="utf-8"))
        parsed[name] = parser

        for ref in parser.refs:
            check_local_ref(page, ref)

        # Navigation fluide : toutes les rubriques doivent être atteignables.
        nav_links = {
            ref.split("?", 1)[0]
            for ref in parser.refs
            if ref.endswith(".html") or ".html?" in ref
        }
        if name != "404.html":
            missing = NAV_TARGETS - nav_links
            if missing:
                error(f"{name} : navigation incomplète, rubriques absentes : {sorted(missing)}")

        # Les pages de contenu doivent charger MathJax.
        if name in ("index.html", "cours.html", "exercices.html", "quiz.html"):
            if not parser.has_mathjax_config:
                error(f"{name} : configuration MathJax absente")
            if not any("mathjax" in s for s in parser.scripts):
                error(f"{name} : script MathJax absent")
        if not any(s.startswith("js/app.js") for s in parser.scripts):
            error(f"{name} : js/app.js non chargé")
        if not any("bootstrap" in s for s in parser.scripts):
            error(f"{name} : Bootstrap JS non chargé")

        # Le bouton « retour en haut » et l'année doivent exister (hors 404).
        if name != "404.html":
            if "btn-top" not in parser.ids:
                error(f"{name} : bouton #btn-top absent")
            if "year" not in parser.ids:
                error(f"{name} : span #year absent")
    return parsed


def load_json(rel: str):
    path = SITE / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        error(f"JSON absent : {rel}")
    except json.JSONDecodeError as exc:
        error(f"JSON invalide ({rel}) : {exc}")
    return None


def check_math_dollars(label: str, text: str) -> None:
    """Un nombre pair de '$' : les formules inline doivent être refermées."""
    if text.count("$") % 2 != 0:
        error(f"{label} : nombre impair de '$' (formule non fermée) -> {text[:60]}")


def check_blocks(label: str, blocks: list) -> None:
    if not isinstance(blocks, list) or not blocks:
        error(f"{label} : contenu vide")
        return
    for i, block in enumerate(blocks):
        if not isinstance(block, dict) or len(block) != 1:
            error(f"{label} : bloc {i} invalide (attendu : un seul mot-clé p/math/liste)")
            continue
        key = next(iter(block))
        if key not in ("p", "math", "liste"):
            error(f"{label} : bloc {i} inconnu '{key}'")
            continue
        if key == "liste":
            if not block["liste"]:
                error(f"{label} : liste vide")
            for item in block["liste"]:
                check_math_dollars(f"{label} (liste)", item)
        elif not str(block[key]).strip():
            error(f"{label} : bloc {key} vide")
        if key == "math" and "\\[" not in block[key] and not block[key].strip():
            error(f"{label} : formule vide")


def check_cours(data) -> dict:
    index = {"niveaux": {}, "chapitres": {}, "lecons": {}}
    if not data:
        return index
    niveaux = data.get("niveaux")
    if not isinstance(niveaux, list) or not niveaux:
        error("cours.json : 'niveaux' manquant ou vide")
        return index

    for niv in niveaux:
        nid = niv.get("id")
        if not nid:
            error("cours.json : niveau sans id")
            continue
        if nid in index["niveaux"]:
            error(f"cours.json : id de niveau dupliqué '{nid}'")
        index["niveaux"][nid] = niv
        if not niv.get("titre"):
            error(f"cours.json : niveau '{nid}' sans titre")
        for ch in niv.get("chapitres", []):
            cid = ch.get("id")
            if not cid:
                error(f"cours.json : chapitre sans id dans '{nid}'")
                continue
            if cid in index["chapitres"]:
                error(f"cours.json : id de chapitre dupliqué '{cid}'")
            index["chapitres"][cid] = (nid, ch)
            if not ch.get("titre"):
                error(f"cours.json : chapitre '{cid}' sans titre")
            for lec in ch.get("lecons", []):
                lid = lec.get("id")
                if not lid:
                    error(f"cours.json : leçon sans id dans '{cid}'")
                    continue
                if lid in index["lecons"]:
                    error(f"cours.json : id de leçon dupliqué '{lid}'")
                index["lecons"][lid] = (nid, cid, lec)
                if not lec.get("titre"):
                    error(f"cours.json : leçon '{lid}' sans titre")
                if not lec.get("resume"):
                    warn(f"cours.json : leçon '{lid}' sans résumé")
                check_blocks(f"cours.json ({lid})", lec.get("contenu"))
    return index


def check_exercices(data, cours_index) -> None:
    if not data:
        return
    exercices = data.get("exercices")
    if not isinstance(exercices, list) or not exercices:
        error("exercices.json : 'exercices' manquant ou vide")
        return
    difficultes = {"facile", "moyen", "difficile"}
    seen = set()
    for ex in exercices:
        eid = ex.get("id", "?")
        if eid in seen:
            error(f"exercices.json : id dupliqué '{eid}'")
        seen.add(eid)

        niveau = ex.get("niveau")
        chapitre = ex.get("chapitre")
        if niveau not in cours_index["niveaux"]:
            error(f"exercices.json ({eid}) : niveau inconnu '{niveau}'")
        if chapitre not in cours_index["chapitres"]:
            error(f"exercices.json ({eid}) : chapitre inconnu '{chapitre}'")
        else:
            owner, _ = cours_index["chapitres"][chapitre]
            if owner != niveau:
                error(
                    f"exercices.json ({eid}) : chapitre '{chapitre}' "
                    f"appartient à '{owner}', pas à '{niveau}'"
                )
        if ex.get("difficulte") not in difficultes:
            error(f"exercices.json ({eid}) : difficulté invalide '{ex.get('difficulte')}'")
        enonce = ex.get("enonce", "")
        if not enonce:
            error(f"exercices.json ({eid}) : énoncé vide")
        check_math_dollars(f"exercices.json ({eid}) énoncé", enonce)
        check_blocks(f"exercices.json ({eid}) solution", ex.get("solution"))


def check_ressources(data, cours_index) -> None:
    if not data:
        return
    ressources = data.get("ressources")
    types = {t.get("id") for t in data.get("types", [])}
    if not isinstance(ressources, list) or not ressources:
        error("ressources.json : 'ressources' manquant ou vide")
        return
    seen = set()
    for res in ressources:
        rid = res.get("id", "?")
        if rid in seen:
            error(f"ressources.json : id dupliqué '{rid}'")
        seen.add(rid)
        if res.get("type") not in types:
            error(f"ressources.json ({rid}) : type inconnu '{res.get('type')}'")
        for field in ("titre", "description", "url"):
            if not res.get(field):
                error(f"ressources.json ({rid}) : champ '{field}' vide")
        url = res.get("url", "")
        if url.startswith(("http://", "https://")):
            warn(f"ressources.json ({rid}) : lien externe à vérifier manuellement -> {url}")
            continue
        page, _, query = url.partition("?")
        if page:
            if not (SITE / page).is_file():
                error(f"ressources.json ({rid}) : page inconnue '{page}'")
            if query:
                params = dict(
                    part.split("=", 1) for part in query.split("&") if "=" in part
                )
                niveau = params.get("niveau")
                if niveau and niveau not in cours_index["niveaux"]:
                    error(f"ressources.json ({rid}) : niveau inconnu '{niveau}'")
                lecon = params.get("lecon")
                if lecon and lecon not in cours_index["lecons"]:
                    error(f"ressources.json ({rid}) : leçon inconnue '{lecon}'")


def check_quiz(data, cours_index) -> None:
    if not data:
        return
    quiz_list = data.get("quiz")
    if not isinstance(quiz_list, list) or not quiz_list:
        error("quiz.json : 'quiz' manquant ou vide")
        return
    seen = set()
    total_questions = 0
    for quiz in quiz_list:
        qid = quiz.get("id", "?")
        if qid in seen:
            error(f"quiz.json : id dupliqué '{qid}'")
        seen.add(qid)
        for field in ("titre", "niveau", "description"):
            if not quiz.get(field):
                error(f"quiz.json ({qid}) : champ '{field}' vide")
        niveau = quiz.get("niveau")
        if niveau not in cours_index["niveaux"]:
            error(f"quiz.json ({qid}) : niveau inconnu '{niveau}'")
        questions = quiz.get("questions", [])
        if not questions:
            error(f"quiz.json ({qid}) : aucune question")
        for i, question in enumerate(questions, 1):
            total_questions += 1
            label = f"quiz.json ({qid} q{i})"
            q = question.get("q", "")
            if not q:
                error(f"{label} : énoncé vide")
            check_math_dollars(f"{label} énoncé", q)
            options = question.get("options", [])
            if len(options) != 4:
                error(f"{label} : {len(options)} options (4 attendues)")
            for opt in options:
                check_math_dollars(f"{label} option", opt)
            reponse = question.get("reponse")
            if not isinstance(reponse, int) or not 0 <= reponse < len(options):
                error(f"{label} : index de réponse invalide ({reponse})")
            if not question.get("explication"):
                error(f"{label} : explication absente")
            else:
                check_math_dollars(f"{label} explication", question["explication"])
    if total_questions < 10:
        warn(f"quiz.json : seulement {total_questions} questions au total")


def check_mathjax_usage(cours, exercices, quiz) -> None:
    """Les blocs de formules doivent être exploitables par MathJax."""
    count = 0
    if cours:
        for niv in cours.get("niveaux", []):
            for ch in niv.get("chapitres", []):
                for lec in ch.get("lecons", []):
                    for block in lec.get("contenu", []):
                        if "math" in block:
                            count += 1
                            if not block["math"].strip():
                                error(f"formule vide dans {lec.get('id')}")
    if count < 30:
        warn(f"seulement {count} blocs de formules dans cours.json")
    else:
        print(f"  - {count} blocs de formules MathJax dans les cours")
    if quiz:
        n = sum(len(q.get("questions", [])) for q in quiz.get("quiz", []))
        print(f"  - {n} questions de quiz avec options et explications")


def main() -> int:
    print("Vérification du site Léonel MathX…")
    if not SITE.is_dir():
        print("ERREUR : dossier site/ introuvable", file=sys.stderr)
        return 1

    check_required_files()
    check_pages()

    cours_data = load_json("data/cours.json")
    ex_data = load_json("data/exercices.json")
    res_data = load_json("data/ressources.json")
    quiz_data = load_json("data/quiz.json")

    cours_index = check_cours(cours_data)
    check_exercices(ex_data, cours_index)
    check_ressources(res_data, cours_index)
    check_quiz(quiz_data, cours_index)
    check_mathjax_usage(cours_data, ex_data, quiz_data)

    if cours_index["niveaux"]:
        print(f"  - {len(cours_index['niveaux'])} niveaux, "
              f"{len(cours_index['chapitres'])} chapitres, "
              f"{len(cours_index['lecons'])} leçons")
    if ex_data:
        print(f"  - {len(ex_data.get('exercices', []))} exercices corrigés")
    if res_data:
        print(f"  - {len(res_data.get('ressources', []))} ressources")

    for w in WARNINGS:
        print(f"ATTENTION : {w}")
    for e in ERRORS:
        print(f"ERREUR : {e}")

    if ERRORS:
        print(f"\nÉCHEC : {len(ERRORS)} erreur(s), {len(WARNINGS)} avertissement(s).")
        return 1
    print(f"\nOK : site valide ({len(WARNINGS)} avertissement(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
