"""Tests du convertisseur LaTeX -> unicode (app.math_renderer.native)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.math_renderer.native import convertir, texte_de_bloc_texte

# (latex attendu) -> rendu unicode attendu
CAS = [
    (r"\dfrac{3}{4}+\dfrac{5}{6}", "3/4+5/6"),
    (r"A=\{1,2,3,4,5\}", "A={1,2,3,4,5}"),
    (r"x^2+3x-4=0", "x²+3x-4=0"),
    (r"AB=AC", "AB=AC"),
    (r"3\dfrac{2}{5}", "3 2/5"),
    (r"81{,}357", "81,357"),
    (r"35\,961", "35 961"),
    (r"\PPCM(a,b)\times\PGCD(a,b)=a\times b",
     "PPCM(a,b)×PGCD(a,b)=a×b"),
    (r"\widehat{A}=55°", "Â=55°"),
    (r"d=2r", "d=2r"),
    (r"C=2\pi r", "C=2πr"),
    (r"y=ax", "y=ax"),
    (r"(AC)\perp(BD)", "(AC)⊥(BD)"),
    (r"A(3\,;\,2)", "A(3 ; 2)"),
    (r"550{,}3 = \dfrac{5\,503}{10}", "550,3 = 5 503/10"),
    (r"\dfrac{b \times h}{2}", "(b×h)/2"),
    (r"3\dfrac{2}{5} = 3 + \dfrac{2}{5}", "3 2/5 = 3 + 2/5"),
    (r"\text{Moyenne} = \dfrac{\text{somme des valeurs}}"
     r"{\text{effectif total}}",
     "Moyenne = (somme des valeurs)/(effectif total)"),
    (r"A_{\triangle}", "A△"),
    (r"\dfrac{n+1}{2}", "(n+1)/2"),
    (r"259\,200\,000", "259 200 000"),
    (r"\boxed{2{,}653}", "2,653"),
    (r"783 \div 1\,000", "783÷1 000"),
    (r"\dfrac{247}{1\,000}", "247/1 000"),
    (r"4\dfrac{3}{7} = \dfrac{31}{7}", "4 3/7 = 31/7"),
    (r"\widehat{H} = 360° - (100° + 85° + 130°)",
     "Ĥ = 360° - (100° + 85° + 130°)"),
    (r"A = 12 \times 7{,}5 = 90 \text{ cm}^2",
     "A = 12×7,5 = 90 cm²"),
    (r"1 \text{ unité} = 10 \text{ dixièmes} = 100 \text{ centièmes}"
     r" = 1\,000 \text{ millièmes}",
     "1 unité = 10 dixièmes = 100 centièmes = 1 000 millièmes"),
    (r"\dfrac{6}{2} = 3,\quad \dfrac{15}{5} = 3", "6/2 = 3, 15/5 = 3"),
    (r"23\,928", "23 928"),
    (r"\sqrt{2}", "√2"),
    (r"y = 3x", "y = 3x"),
    (r"\dfrac{91}{8} = 11{,}375", "91/8 = 11,375"),
    (r"\text{Médiane} = \dfrac{11 + 12}{2} = 11{,}5",
     "Médiane = (11 + 12)/2 = 11,5"),
    (r"27 = \dfrac{27}{1} = 27{,}00", "27 = 27/1 = 27,00"),
]


def test_convertir_cas_connus():
    echecs = []
    for latex, attendu in CAS:
        obtenu = convertir(latex)
        if obtenu != attendu:
            echecs.append(f"{latex!r}: attendu {attendu!r}, obtenu {obtenu!r}")
    assert not echecs, "\n".join(echecs)


def test_texte_bloc_inline():
    entree = "La somme $1+2$ vaut $3$ et $2^3$ vaut $8$."
    assert texte_de_bloc_texte(entree) == "La somme 1+2 vaut 3 et 2³ vaut 8."


def test_texte_bloc_sans_dollars():
    assert texte_de_bloc_texte("Texte simple.") == "Texte simple."


def test_convertir_ne_laisse_pas_de_latex():
    for latex, _ in CAS:
        sortie = convertir(latex)
        assert "\\dfrac" not in sortie, latex
        assert "\\times" not in sortie, latex
        assert "{,}" not in sortie, latex
        assert "$" not in sortie, latex


def test_convertir_dollars_non_ouverts():
    # Un $ orphelin ne doit pas planter
    assert isinstance(texte_de_bloc_texte("Prix : 5$ en tout"), str)


def _run_all():
    failures = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:
                failures.append(name)
                print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
