"""Export PDF en pur Python : aucune dependance externe (compatible APK).

Produit des PDF valides (Helvetica + WinAnsiEncoding) a partir des blocs
pedagogiques. Les symboles mathematiques hors WinAnsi sont remplaces par
des equivalents ASCII lisibles (voir MAP_UNICODE).
"""

import os
import re
import time

from app.math_renderer.native import convertir, texte_de_bloc_texte

# --- Geometrie de la page (A4 en points) --------------------------------
A4 = (595.0, 842.0)
MARGE = 50.0
LARGEUR_UTILE = A4[0] - 2 * MARGE
HAUTEUR_LIGNE_BASE = 15.0
BAS_DE_PAGE = 56.0

# --- Polices ------------------------------------------------------------
POLICES = {
    "normal": ("F1", 11.0),
    "gras": ("F2", 11.0),
    "titre": ("F2", 14.0),
    "sous_titre": ("F2", 12.0),
    "math": ("F1", 11.5),
    "italique": ("F3", 10.5),
}

# --- Symboles hors WinAnsi -> equivalent ASCII --------------------------
MAP_UNICODE = {
    "\u0108": "C", "\u011c": "G", "\u0124": "H",   # C/G/H circonflexe
    "\u0302": "",                                   # accent circonflexe combinant
    "\u03c0": "pi",
    "\u2192": "->",
    "\u2248": "~=",
    "\u2260": "!=",
    "\u22a5": "_|_",
    "\u25b3": "tri",
    "\u2713": "OK",
    "\u2212": "-", "\u2013": "-",                   # minuses
    "\u2070": "0", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3",
    "\u2074": "4", "\u2075": "5", "\u2076": "6",
    "\u2077": "7", "\u2078": "8", "\u2079": "9",
    "\u207a": "+", "\u207b": "-", "\u208a": "+", "\u208b": "-",
    "\u2080": "0", "\u2081": "1", "\u2082": "2", "\u2083": "3",
    "\u2084": "4", "\u2085": "5", "\u2086": "6",
    "\u2087": "7", "\u2088": "8", "\u2089": "9",
}


def vers_winansi(texte):
    """Convertit un texte Unicode en texte encodable WinAnsi (cp1252)."""
    out = []
    for ch in str(texte):
        if ch in MAP_UNICODE:
            out.append(MAP_UNICODE[ch])
            continue
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            # Dernier recours : decomposition Unicode sans accent
            import unicodedata

            decompose = "".join(
                c for c in unicodedata.normalize("NFD", ch)
                if not unicodedata.combining(c)
            )
            try:
                decompose.encode("cp1252")
                out.append(decompose)
            except UnicodeEncodeError:
                out.append("?")
    return "".join(out)


def _nettoyer(texte):
    """Math inline convertie + markdown **gras** retire (PDF sans gras inline)."""
    texte = texte_de_bloc_texte(str(texte))
    return texte.replace("**", "")


# --- Extraction de texte a partir des blocs ------------------------------
def textes_de_blocs(blocs, indent=0, sortie=None):
    """Liste de (style, indent, texte) a partir de blocs pedagogiques."""
    if sortie is None:
        sortie = []
    for bloc in blocs:
        type_ = bloc.get("type")
        if type_ == "paragraphe":
            sortie.append(("normal", indent, _nettoyer(bloc.get("texte", ""))))
        elif type_ == "liste":
            enumere = bool(bloc.get("enumere"))
            for i, item in enumerate(bloc.get("items", []), 1):
                texte = item.get("texte", "") if isinstance(item, dict) \
                    else str(item)
                prefixe = f"{i}. " if enumere else "\u2022 "
                sortie.append(
                    ("normal", indent, prefixe + _nettoyer(texte))
                )
        elif type_ == "math":
            sortie.append(("math", indent + 1, convertir(bloc.get("latex", ""))))
        elif type_ == "tableau":
            entetes = bloc.get("entetes", [])
            if entetes:
                sortie.append(
                    ("gras", indent,
                     " | ".join(_nettoyer(e) for e in entetes))
                )
            for ligne in bloc.get("lignes", []):
                sortie.append(
                    ("normal", indent,
                     " | ".join(_nettoyer(c) for c in ligne))
                )
        elif type_ == "figure":
            legende = _nettoyer(bloc.get("legende", ""))
            ref = bloc.get("ref", "")
            sortie.append(
                ("italique", indent, f"[Figure {ref} : {legende}]")
            )
        elif type_ == "note":
            sortie.append(("italique", indent, _nettoyer(bloc.get("texte", ""))))
        elif type_ in (
            "definition", "propriete", "methode", "exemple",
            "retenir", "probleme", "activite",
        ):
            titre = bloc.get("titre") or type_.capitalize()
            sortie.append(("sous_titre", indent, _nettoyer(titre)))
            textes_de_blocs(bloc.get("corps", []), indent + 1, sortie)
        elif "texte" in bloc:
            sortie.append(("normal", indent, _nettoyer(bloc["texte"])))
    return sortie


def lignes_de_texte(brut, style="normal", indent=0):
    """Ajoute un paragraphe libre (deja converti ou brut)."""
    return [(style, indent, str(brut))]


# --- Mise en page -------------------------------------------------------
def _decaler(texte, taille, largeur=LARGEUR_UTILE):
    """Coupe un texte en lignes de ``largeur`` (estimation 0.5 * taille)."""
    texte = str(texte)
    if not texte:
        return [""]
    max_car = max(12, int(largeur / (taille * 0.50)))
    mots = texte.split(" ")
    lignes, courante = [], ""
    for mot in mots:
        candidat = (courante + " " + mot).strip()
        if len(candidat) <= max_car:
            courante = candidat
            continue
        if courante:
            lignes.append(courante)
        while len(mot) > max_car:
            lignes.append(mot[:max_car])
            mot = mot[max_car:]
        courante = mot
    if courante:
        lignes.append(courante)
    return lignes or [""]


def _echapper(texte):
    """Echappe les caracteres speciaux d'une chaine PDF."""
    out = []
    for ch in texte:
        if ch in "\\()":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def _poser_lignes(lignes):
    """(style, indent, texte) -> pages de [(y, police, taille, x, texte)]."""
    pages = [[]]
    y = A4[1] - MARGE - 10
    for style, indent, texte in lignes:
        police, taille = POLICES.get(style, POLICES["normal"])
        x = MARGE + indent * 18
        hauteur = taille * 1.38
        for morceau in _decaler(texte, taille, LARGEUR_UTILE - indent * 18):
            if y < BAS_DE_PAGE:
                pages.append([])
                y = A4[1] - MARGE - 10
            pages[-1].append((y, police, taille, x, morceau))
            y -= hauteur
        y -= 2  # interligne extra apres chaque bloc
    return [p for p in pages if p] or [[]]


# --- Ecriture du fichier PDF --------------------------------------------
def ecrire_pdf(chemin, lignes, pied="MATH-EduX6e \u2014 Leonel MathX"):
    """Ecrit un PDF multi-pages a partir de (style, indent, texte)."""
    pages = _poser_lignes(lignes)
    n_pages = len(pages)

    objets = {}
    # 1 = catalogue, 2 = pages, 3.. = paires (page, contenu)
    objets[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    ids_pages = []
    prochain = 3
    corps_pages = []
    for index, page in enumerate(pages, start=1):
        id_page, id_stream = prochain, prochain + 1
        prochain += 2
        ids_pages.append(id_page)
        flux = []
        for y, police, taille, x, texte in page:
            t = _echapper(vers_winansi(texte))
            flux.append(
                f"BT /{police} {taille} Tf {x:.1f} {y:.1f} Td ({t}) Tj ET"
            )
        # Pied de page
        pied_texte = _echapper(
            vers_winansi(f"{pied} \u2014 page {index}/{n_pages}")
        )
        flux.append(
            f"BT /F3 8 Tf {MARGE:.1f} 30 Td ({pied_texte}) Tj ET"
        )
        corps = "\n".join(flux).encode("cp1252", errors="replace")
        corps_pages.append((id_page, id_stream, corps))

    objets[2] = (
        "<< /Type /Pages /Kids ["
        + " ".join(f"{i} 0 R" for i in ids_pages)
        + f"] /Count {n_pages} >>"
    ).encode("ascii")

    ressources = (
        "<< /Font << /F1 10 0 R /F2 11 0 R /F3 12 0 R >> >>"
    )
    for id_page, id_stream, corps in corps_pages:
        objets[id_page] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4[0]:.0f} "
            f"{A4[1]:.0f}] /Resources {ressources} "
            f"/Contents {id_stream} 0 R >>"
        ).encode("ascii")
        objets[id_stream] = (
            b"<< /Length " + str(len(corps)).encode("ascii")
            + b" >>\nstream\n" + corps + b"\nendstream"
        )

    objets[10] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )
    objets[11] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
        b"/Encoding /WinAnsiEncoding >>"
    )
    objets[12] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique "
        b"/Encoding /WinAnsiEncoding >>"
    )

    # Assemblage avec table xref
    buffer_ = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for numero in sorted(objets):
        offsets[numero] = len(buffer_)
        buffer_ += f"{numero} 0 obj\n".encode("ascii")
        buffer_ += objets[numero]
        buffer_ += b"\nendobj\n"

    debut_xref = len(buffer_)
    max_obj = max(objets)
    buffer_ += f"xref\n0 {max_obj + 1}\n".encode("ascii")
    buffer_ += b"0000000000 65535 f \n"
    for numero in range(1, max_obj + 1):
        buffer_ += f"{offsets.get(numero, 0):010d} 00000 n \n".encode("ascii")
    buffer_ += (
        f"trailer\n<< /Size {max_obj + 1} /Root 1 0 R >>\n"
        f"startxref\n{debut_xref}\n%%EOF\n"
    ).encode("ascii")

    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    with open(chemin, "wb") as fh:
        fh.write(buffer_)
    return n_pages


# --- Export de seance ---------------------------------------------------
def dossier_exports():
    """Dossier local des exports (a cote de la base de donnees)."""
    from app.database import db

    return os.path.join(os.path.dirname(db.chemin_db()), "exports")


def lignes_de_seance(seance):
    """Document de preparation : titre, notes, lecons, exercices (+ corriges)."""
    from app.services import content_service

    lignes = []
    lignes.append(("titre", 0, seance.get("titre") or "Seance"))
    date = time.strftime("%d/%m/%Y")
    lignes.append(
        ("italique", 0, f"MATH-EduX6e \u2014 Leonel MathX \u2014 {date}")
    )
    chapitre_id = seance.get("chapitre_id")
    if chapitre_id:
        try:
            chapitre = content_service.chapitre(chapitre_id)
            lignes.append(
                ("normal", 0,
                 f"Chapitre {chapitre['ordre']} \u2014 {chapitre['titre']}")
            )
        except KeyError:
            pass
    if seance.get("notes"):
        lignes.append(("italique", 0, f"Notes : {_nettoyer(seance['notes'])}"))
    lignes.append(("normal", 0, ""))

    lecon_ids = seance.get("lecon_ids") or []
    exercice_ids = seance.get("exercice_ids") or []

    if lecon_ids:
        lignes.append(("sous_titre", 0, "Deroule \u2014 Lecons"))
        for index, lecon_id in enumerate(lecon_ids, 1):
            try:
                chapitre_id_l = _chapitre_de_lecon(lecon_id)
                lecon = content_service.lecon(chapitre_id_l, lecon_id)
            except (KeyError, StopIteration):
                lignes.append(("gras", 1, f"Lecon {index} ({lecon_id})"))
                continue
            lignes.append(
                ("gras", 1, f"Lecon {index} \u2014 {lecon['titre']}")
            )
            textes_de_blocs(lecon.get("blocs", []), indent=1, sortie=lignes)
            lignes.append(("normal", 1, ""))

    if exercice_ids:
        lignes.append(("sous_titre", 0, "Exercices"))
        for exercice_id in exercice_ids:
            try:
                exercice = content_service.exercice(exercice_id)
            except KeyError:
                lignes.append(("gras", 1, f"Exercice ({exercice_id})"))
                continue
            niveaux = exercice.get("niveau_libelle", "")
            chapitres = ", ".join(exercice.get("chapitres", []))
            lignes.append(
                ("gras", 1,
                 f"{exercice_id} \u2014 {niveaux} ({chapitres})")
            )
            textes_de_blocs(exercice.get("enonce", []), indent=1,
                            sortie=lignes)
            if seance.get("corriges"):
                lignes.append(("gras", 1, "Corrige :"))
                textes_de_blocs(exercice.get("corriges", []), indent=1,
                                sortie=lignes)
            lignes.append(("normal", 1, ""))

    return lignes


def _chapitre_de_lecon(lecon_id):
    from app.services import content_service

    for chapitre in content_service.chapitres():
        for lecon in chapitre["lecons"]:
            if lecon["id"] == lecon_id:
                return chapitre["id"]
    raise StopIteration(lecon_id)


def exporter_seance(seance, fichier=None):
    """Genere le PDF d'une seance. Retourne {chemin, taille, pages}."""
    if not (seance.get("lecon_ids") or seance.get("exercice_ids")):
        raise ValueError("La seance ne contient aucune lecon ni exercice")

    if fichier is None:
        brut = seance.get("titre") or "seance"
        slug = re.sub(r"[^A-Za-z0-9]+", "-", brut).strip("-")[:40]
        slug = slug or "seance"
        nom = f"{slug}-{time.strftime('%Y%m%d-%H%M%S')}.pdf"
        fichier = os.path.join(dossier_exports(), nom)

    lignes = lignes_de_seance(seance)
    pages = ecrire_pdf(fichier, lignes)
    return {
        "chemin": fichier,
        "taille": os.path.getsize(fichier),
        "pages": pages,
    }
