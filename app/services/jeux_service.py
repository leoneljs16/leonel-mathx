"""Jeux interactifs : generation de questions, scores et records.

Quatre jeux (Phase 7) : calcul mental et bataille sont generes a la
volee ; fractions et suites sont tirees d'une banque JSON (content/jeux)
avec exclusion des questions deja jouees dans la partie.

Question standard : {type, enonce, options, reponse, explication}
    type "choix"          -> 4 propositions (calcul, suites)
    type "gauche_droite"  -> 2 gros boutons (bataille, fractions)
"""

import random
import time

from app.database import db
from app.services import content_service


def lister():
    """Les jeux avec record personnel et nombre de parties."""
    return [
        {
            **cfg,
            "meilleur": meilleur_score(cfg["id"]),
            "tentatives": tentatives(cfg["id"]),
        }
        for cfg in content_service.jeux()
    ]


def jeu(jeu_id):
    return content_service.jeu(jeu_id)


def meilleur_score(jeu_id):
    lignes = db.requeter(
        "SELECT MAX(score) AS m FROM jeux_scores WHERE jeu_id = ?",
        (jeu_id,),
    )
    return lignes[0]["m"] or 0


def tentatives(jeu_id):
    lignes = db.requeter(
        "SELECT COUNT(*) AS n FROM jeux_scores WHERE jeu_id = ?",
        (jeu_id,),
    )
    return lignes[0]["n"]


def generer(jeu_id, exclusion=None):
    """Prochaine question du jeu (voir format en en-tete de module)."""
    cfg = jeu(jeu_id)
    exclusion = list(exclusion or [])
    if jeu_id == "calcul_mental":
        return _calcul_mental(cfg)
    if jeu_id == "bataille":
        return _bataille(cfg)
    if jeu_id == "fractions":
        return _fractions(cfg, exclusion)
    if jeu_id == "suites":
        return _suites(cfg, exclusion)
    raise KeyError(f"jeu sans generation : {jeu_id}")


def enregistrer_score(jeu_id, score, total):
    """Ajoute la partie ; retourne record, meilleur score et total."""
    record = score > meilleur_score(jeu_id)
    db.executer(
        "INSERT INTO jeux_scores (jeu_id, score, total, ts) "
        "VALUES (?, ?, ?, ?)",
        (jeu_id, int(score), int(total), time.time()),
    )
    db.ajouter_activite("jeu", f"Jeu : {score}/{total}", jeu_id)
    return {
        "record": record,
        "meilleur": meilleur_score(jeu_id),
        "total": int(total),
    }


# ----------------------------------------------------------------------
# generation
# ----------------------------------------------------------------------
def _fmt(valeur):
    """Formatage francais : 2.5 -> « 2,5 », 3.0 -> « 3 »."""
    if isinstance(valeur, float) and not valeur.is_integer():
        return f"{valeur:.1f}".replace(".", ",")
    return str(int(valeur))


def _distracteurs(resultat):
    """Trois mauvaises reponses plausibles, melangees avec la bonne."""
    candidats = [
        resultat + 1, resultat - 1, resultat + 2, resultat - 2,
        resultat + 10, resultat - 10, resultat * 2, resultat + 5,
    ]
    mauvais = []
    for candidat in candidats:
        if candidat >= 0 and candidat != resultat and candidat not in mauvais:
            mauvais.append(candidat)
        if len(mauvais) == 3:
            break
    index = 3
    while len(mauvais) < 3:  # tres rare (resultat tres petit)
        candidat = resultat + index
        if candidat != resultat and candidat not in mauvais:
            mauvais.append(candidat)
        index += 1
    tous = [resultat] + mauvais
    random.shuffle(tous)
    return tous


def _calcul_mental(cfg):
    gen = cfg.get("gen", {})
    operateurs = gen.get("operateurs", ["+", "-", "×", "÷"])
    mini = int(gen.get("min", 2))
    maxi = int(gen.get("max", 20))
    op = random.choice(operateurs)

    if op == "+":
        a = random.randint(mini, maxi)
        b = random.randint(mini, maxi)
        resultat = a + b
        enonce = f"{a} + {b} = ?"
    elif op == "-":
        a = random.randint(mini, maxi)
        b = random.randint(mini, a)
        resultat = a - b
        enonce = f"{a} − {b} = ?"
    elif op == "×":
        bornes = (mini, min(maxi, 12))
        a = random.randint(*bornes)
        b = random.randint(*bornes)
        resultat = a * b
        enonce = f"{a} × {b} = ?"
    else:  # division exacte
        diviseur = random.randint(2, 10)
        quotient = random.randint(mini, maxi)
        a = diviseur * quotient
        resultat = quotient
        enonce = f"{a} ÷ {diviseur} = ?"

    entiers = _distracteurs(resultat)
    options = [_fmt(v) for v in entiers]
    return {
        "type": "choix",
        "enonce": enonce,
        "options": options,
        "reponse": entiers.index(resultat),
        "explication": f"{enonce.replace(' = ?', '')} = {resultat}",
    }


def _bataille(cfg):
    gen = cfg.get("gen", {})
    mini = gen.get("min", -20)
    maxi = gen.get("max", 100)
    decimales = bool(gen.get("decimales", False))

    def tirage():
        if decimales:
            return round(random.uniform(mini, maxi), 1)
        return random.randint(int(mini), int(maxi))

    gauche = tirage()
    droite = tirage()
    while droite == gauche:
        droite = tirage()
    grand, petit = (gauche, droite) if gauche > droite else (droite, gauche)
    return {
        "type": "gauche_droite",
        "enonce": "Touche le plus grand nombre.",
        "options": [_fmt(gauche), _fmt(droite)],
        "reponse": 0 if gauche > droite else 1,
        "explication": f"{_fmt(grand)} est plus grand que {_fmt(petit)}.",
    }


def _tirage_banque(banque, exclusion):
    """Index d'un entree non encore jouee (reset si tout est vu)."""
    if not banque:
        raise ValueError("banque de jeu vide")
    indices = [i for i in range(len(banque)) if i not in exclusion]
    if not indices:
        indices = list(range(len(banque)))
    return random.choice(indices)


def _parser_fraction(texte):
    parties = texte.split("/")
    if len(parties) != 2:
        raise ValueError(f"fraction invalide : {texte!r}")
    return int(parties[0]), int(parties[1])


def _latex_fraction(texte):
    numerateur, denominateur = texte.split("/")
    return f"$\\dfrac{{{numerateur}}}{{{denominateur}}}$"


def _fractions(cfg, exclusion):
    banque = cfg.get("banque", [])
    idx = _tirage_banque(banque, exclusion)
    entree = banque[idx]
    na, da = _parser_fraction(entree["a"])
    nb, db_ = _parser_fraction(entree["b"])
    a_plus_grand = na * db_ > nb * da
    latex_a = _latex_fraction(entree["a"])
    latex_b = _latex_fraction(entree["b"])
    if random.random() < 0.5:
        options = [latex_a, latex_b]
        reponse = 0 if a_plus_grand else 1
    else:
        options = [latex_b, latex_a]
        reponse = 0 if not a_plus_grand else 1
    return {
        "type": "gauche_droite",
        "enonce": "Quelle fraction est la plus grande ?",
        "options": options,
        "reponse": reponse,
        "explication": entree["explication"],
        "index": idx,
    }


def _suites(cfg, exclusion):
    banque = cfg.get("banque", [])
    idx = _tirage_banque(banque, exclusion)
    entree = banque[idx]
    correct = entree["options"][int(entree["reponse"])]
    options = list(entree["options"])
    random.shuffle(options)
    return {
        "type": "choix",
        "enonce": ", ".join(_fmt(v) for v in entree["suite"]) + ", … ?",
        "options": [_fmt(v) for v in options],
        "reponse": options.index(correct),
        "explication": entree["explication"],
        "index": idx,
    }
