"""Conversion LaTeX -> texte unicode lisible (hors KaTeX).

Ce module constitue le repli « texte lisible » du moteur de rendu
mathematique : il sert pour les paragraphes en ligne, les environnements
sans WebView, et les tests. Il couvre integralement les notations du
support de cours 6e (voir docs/schema-contenus.md §1).

Le rendu haute qualite (KaTeX dans un WebView) sera branche par-dessus en
Phase 5 sans changer l'API : `convertir(latex) -> str`.
"""

# Commandes simples -> symbole unicode
SIMPLES = {
    "times": "×", "div": "÷", "cdot": "·", "pm": "±", "mp": "∓",
    "pi": "π", "infty": "∞", "neq": "≠", "ne": "≠",
    "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥",
    "approx": "≈", "equiv": "≡", "sim": "∼", "propto": "∝",
    "ldots": "…", "dots": "…", "cdots": "⋯",
    "triangle": "△", "perp": "⊥", "parallel": "∥", "angle": "∠",
    "in": "∈", "notin": "∉", "subset": "⊂", "supset": "⊃",
    "cup": "∪", "cap": "∩", "emptyset": "∅", "forall": "∀",
    "exists": "∃", "rightarrow": "→", "leftarrow": "←",
    "Rightarrow": "⇒", "Leftrightarrow": "⇔", "mapsto": "↦",
    "degree": "°", "square": "□", "blacksquare": "■",
    "N": "ℕ", "Z": "ℤ", "R": "ℝ", "Q": "ℚ", "C": "ℂ",
    "PPCM": "PPCM", "PGCD": "PGCD",
    # Lettres grecques
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "epsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ",
    "Psi": "Ψ", "Omega": "Ω",
}

# Commandes a un argument groupe
AVEC_GROUPE_TEXTE = {
    "text", "textrm", "mathrm", "mbox", "operatorname", "boxed", "fbox",
    "textbf", "textit", "boldsymbol", "mathbf", "mathbb", "underline",
}

# Commandes de fraction (deux groupes)
FRACTIONS = {"frac", "dfrac", "cfrac", "tfrac"}

# Commandes purement decoratives (sans effet sur le texte lisible)
IGNORER = {
    "left", "right", "big", "Big", "bigg", "Bigg", "displaystyle",
    "limits", "nolimits", "mathrm", "textstyle",
}

ESPACES = {
    "": " ", ",": " ", ";": " ", ":": " ", "!": "", " ": " ",
    "quad": " ", "qquad": "   ", "thinspace": " ",
    "medspace": " ", "thickspace": " ", "enspace": " ",
}

SUPERSCRIPTS = {
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
    "+": "⁺", "-": "⁻", "=": "⁼", "(": "⁽", ")": "⁾",
    "n": "ⁿ", "i": "ⁱ", "x": "ˣ", "y": "ʸ", "a": "ᵃ",
    "e": "ᵉ", "o": "ᵒ", "d": "ᵈ", "h": "ʰ", "k": "ᵏ",
    "m": "ᵐ", "p": "ᵖ", "s": "ˢ", "t": "ᵗ", "u": "ᵘ",
}

SUBSCRIPTS = {
    "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
    "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
    "+": "₊", "-": "₋", "=": "₌", "(": "₍", ")": "₎",
    "a": "ₐ", "e": "ₑ", "h": "ₕ", "i": "ᵢ", "j": "ⱼ",
    "k": "ₖ", "l": "ₗ", "m": "ₘ", "n": "ₙ", "o": "ₒ",
    "p": "ₚ", "r": "ᵣ", "s": "ₛ", "t": "ₜ", "u": "ᵤ",
    "v": "ᵥ", "x": "ₓ",
}

_OPERATEURS = "+-×÷="

# Commandes operateurs : un espace avant elles est supprime (mode math)
OPERATEURS_CMD = {
    "times", "div", "cdot", "pm", "mp", "leq", "le", "geq", "ge",
    "neq", "ne", "approx", "equiv", "sim", "propto", "in", "notin",
    "subset", "supset", "cup", "cap", "perp", "parallel",
    "rightarrow", "leftarrow", "Rightarrow", "Leftrightarrow", "mapsto",
}


def convertir(latex):
    """Convertit une formule LaTeX en texte unicode lisible."""
    if latex is None:
        return ""
    texte, _ = _parser(str(latex), 0, None)
    return texte


def _est_simple(expr):
    return "/" not in expr and len(expr) <= 24


def _avec_parentheses_si_complexe(expr):
    if expr.startswith("(") and expr.endswith(")"):
        return expr
    if any(op in expr for op in _OPERATEURS):
        return f"({expr})"
    # texte (ex. « somme des valeurs ») : parentheses pour la lisibilite
    if " " in expr and any(ch.isalpha() for ch in expr):
        return f"({expr})"
    return expr


def _parser(s, i, fin):
    """Parse jusqu'a `fin` ('}' ou None) et retourne (texte, position)."""
    out = []
    while i < len(s):
        c = s[i]
        if fin is not None and c == fin:
            return "".join(out), i + 1
        if c == "{":
            contenu, i = _parser(s, i + 1, "}")
            out.append(contenu)
            continue
        if c == "}" and fin is None:
            # accolade fermante orpheline (hors groupe) : ignoree
            i += 1
            continue
        if c == "^":
            contenu, i = _lire_atome(s, i + 1)
            out.append(_en_exposant(contenu))
            continue
        if c == "_":
            contenu, i = _lire_atome(s, i + 1)
            out.append(_en_indice(contenu))
            continue
        if c == "\\":
            nom, i = _lire_commande(s, i + 1)
            # Espace avant un operateur mathematique : non rendu en LaTeX
            if nom in OPERATEURS_CMD and out and out[-1] == " ":
                out.pop()
            if nom in FRACTIONS:
                num, i = _lire_groupe(s, i)
                den, i = _lire_groupe(s, i)
                num = _avec_parentheses_si_complexe(num)
                den = _avec_parentheses_si_complexe(den)
                # Nombre fractionnaire : 3 \dfrac{2}{5} -> « 3 2/5 »
                if out and out[-1].isalnum():
                    out.append(" ")
                out.append(f"{num}/{den}")
                continue
            if nom == "sqrt":
                contenu, i = _lire_groupe(s, i)
                out.append(
                    "√" + (contenu if _est_simple(contenu)
                           else f"({contenu})")
                )
                continue
            if nom in ("widehat", "hat"):
                contenu, i = _lire_groupe(s, i)
                out.append(_accent(contenu, "\u0302"))
                continue
            if nom == "bar":
                contenu, i = _lire_groupe(s, i)
                out.append(_accent(contenu, "\u0304"))
                continue
            if nom == "vec":
                contenu, i = _lire_groupe(s, i)
                out.append(_accent(contenu, "\u20d7"))
                continue
            if nom in ("overline", "ligne"):
                contenu, i = _lire_groupe(s, i)
                out.append(_accent(contenu, "\u0305"))
                continue
            if nom in AVEC_GROUPE_TEXTE:
                contenu, i = _lire_groupe(s, i)
                # Evite « 10  dixièmes » (espace avant + espace initial)
                if contenu.startswith(" ") and out and out[-1] == " ":
                    contenu = contenu.lstrip(" ")
                out.append(contenu)
                continue
            if nom in IGNORER:
                continue
            if nom == "\\":
                out.append(" ")
                continue
            if nom in SIMPLES:
                out.append(SIMPLES[nom])
                continue
            if nom in ESPACES:
                out.append(ESPACES[nom])
                continue
            # Commande inconnue : on garde le nom lisible, sans barre
            if nom:
                out.append(nom)
            continue
        out.append(c)
        i += 1
    return "".join(out), i


def _lire_atome(s, i):
    """Lit l'argument de ^ ou _ : un groupe ou un caractere."""
    if i >= len(s):
        return "", i
    if s[i] == "{":
        return _parser(s, i + 1, "}")
    if s[i] == "\\":
        nom, j = _lire_commande(s, i + 1)
        return _symbole(nom), j
    return s[i], i + 1


def _lire_groupe(s, i):
    """Lit un groupe { ... } (ou un seul caractere hors accolade)."""
    while i < len(s) and s[i] in " \t":
        i += 1
    if i >= len(s):
        return "", i
    if s[i] == "{":
        return _parser(s, i + 1, "}")
    if s[i] == "\\":
        nom, j = _lire_commande(s, i + 1)
        return _symbole(nom), j
    return s[i], i + 1


def _lire_commande(s, i):
    """Lit le nom d'une commande (lettres) ou un caractere special.

    Comme en LaTeX, un espace qui suit un mot-controle est avale.
    """
    if i >= len(s):
        return "", i
    if s[i].isalpha():
        j = i
        while j < len(s) and s[j].isalpha():
            j += 1
        if j < len(s) and s[j] == " ":
            j += 1
        return s[i:j].rstrip(), j
    return s[i], i + 1


def _symbole(nom):
    if nom in SIMPLES:
        return SIMPLES[nom]
    if nom in ESPACES:
        return ESPACES[nom]
    return ""


def _en_exposant(contenu):
    if contenu and all(ch in SUPERSCRIPTS for ch in contenu):
        return "".join(SUPERSCRIPTS[ch] for ch in contenu)
    return contenu


def _en_indice(contenu):
    if contenu and all(ch in SUBSCRIPTS for ch in contenu):
        return "".join(SUBSCRIPTS[ch] for ch in contenu)
    return contenu


def _accent(contenu, combining):
    import unicodedata

    if len(contenu) <= 3:
        brut = "".join(ch + combining if ch.isalpha() else ch
                       for ch in contenu)
        # NFC : « A » + accent circonflexe devient « Â » (plus lisible)
        return unicodedata.normalize("NFC", brut)
    return contenu + combining


def texte_de_bloc_texte(texte):
    """Convertit les `$...$` inline d'un paragraphe en texte lisible.

    Les delimiteurs sont remplaces par le rendu lisible ; le reste du texte
    (dont le markdown ``**gras**``) est conserve tel quel.
    """
    if "$" not in texte:
        return texte
    out = []
    i = 0
    while i < len(texte):
        if texte[i] == "$":
            j = texte.find("$", i + 1)
            if j == -1:
                out.append(texte[i:])
                break
            out.append(convertir(texte[i + 1:j]))
            i = j + 1
        else:
            out.append(texte[i])
            i += 1
    return "".join(out)
