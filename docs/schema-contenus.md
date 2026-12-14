# Schéma des contenus pédagogiques (`app/content/`)

Tout le contenu éducatif est en **JSON** : on modifie le fichier, on *push*,
l'app se met à jour au prochain lancement — **sans réécrire aucune ligne de
Python**. Les fichiers sont validés en CI (`tests/test_content.py`).

---

## 1. Convention mathématique

- Formule **inline** dans un texte : délimiteurs `$…$` → `x^2 + 3x - 4 = 0`.
- Formule **bloc** : objet `{"type": "math", "latex": "..."}`.
- Notations conservées telles quelles du support : `\dfrac`, `3\dfrac{2}{5}`,
  `81{,}357`, `35\,961`, `\widehat{A}`, `\PPCM`, `\PGCD`, `A(3\,;\,2)`.
- Échapper correctement dans JSON : `\\dfrac` (anti‑slash doublé).

---

## 2. Chapitres — `content/chapitres/*.json`

```jsonc
{
  "id": "ch1-nombres",          // unique, stable
  "ordre": 1,
  "composante": "I",
  "titre": "Nombres",
  "resume": "…",                 // affiché sur la carte du chapitre
  "objectifs": ["…"],            // § Objectifs du support
  "prerequis": ["…"],
  "lecons": [
    {
      "id": "lecon-fractions",   // unique dans le chapitre
      "titre": "Les fractions",
      "blocs": [ /* voir §3 */ ]
    }
  ],
  "bilan": [ /* blocs « À retenir » du support */ ],
  "exercice_ids": ["ex-n1-1", "…"]   // références vers exercices.json
}
```

---

## 3. Blocs de contenu

| `type` | Champs | Rôle |
|---|---|---|
| `activite` | `titre`, `corps[]` | Activité de découverte (boîte orange) |
| `definition` | `titre`, `corps[]` | Boîte définition (bleue) |
| `propriete` | `titre`, `corps[]` | Boîte propriété (verte) |
| `methode` | `titre`, `corps[]` | Boîte méthode (orange) |
| `exemple` | `titre`, `corps[]` | Boîte exemple (violette) |
| `retenir` | `titre`, `corps[]` | Encadré « À retenir » (rouge) |
| `probleme` | `titre`, `corps[]` | Encadré problème |
| `paragraphe` | `texte` | Texte libre, `$math$` autorisé |
| `liste` | `items[]`, `enumere` (bool) | Puces ou numérotation |
| `math` | `latex`, `bloc` (bool) | Formule seule |
| `tableau` | `entetes[]`, `lignes[][]`, `legende?` | Tableau (critères, propriétés…) |
| `figure` | `ref` (id dans `figures/`), `legende?` | Figure dynamique |
| `note` | `texte` | Note pédagogique (correction d'une incohérence du support) |

Les boîtes (`definition`, `propriete`, …) contiennent un `titre` et un `corps`
qui est une **liste de blocs de niveau inférieur** (récursif : `paragraphe`,
`liste`, `math`, `tableau`, `figure`).

Dans les champs `texte` / `items[]` : `$…$` pour l'inline et `**gras**`
(converti en `<strong>`).

---

## 4. Figures — `content/figures/*.json`

```jsonc
{
  "id": "fig-cercle-rd",
  "largeur": 320, "hauteur": 220,        // repère logique
  "objets": [
    {"type": "cercle", "centre": [0,0], "rayon": 80, "couleur": "#005288"},
    {"type": "segment", "de": [0,0], "a": [80,0], "couleur": "#B41E1E",
     "fleches": "double", "etiquette": "r", "pos_etiquette": "bas"},
    {"type": "point", "at": [0,0], "nom": "O", "pos_nom": "bas-gauche"},
    {"type": "texte", "at": [40,-18], "texte": "r", "couleur": "#B41E1E"},
    {"type": "axe", "de": [-100,0], "a": [100,0], "fleche": true}
  ]
}
```

Types d'objets : `point`, `segment`, `demi_droite`, `droite`, `cercle`,
`arc`, `angle`, `polygone`, `texte`, `axe`, `rectangle`, `grille`.
Le composant `FigureView` gère le zoom et le mode sombre.

---

## 5. Exercices — `content/exercices.json`

```jsonc
{
  "exercices": [
    {
      "id": "ex-n1-1",
      "niveau": 1,                     // 1 = Je m'entraîne, 2 = Je consolide, 3 = Je réfléchis
      "niveau_libelle": "Je m'entraîne",
      "composantes": ["I"],
      "chapitres": ["ch1-nombres"],
      "enonce": [ /* blocs */ ],
      "corriges": [ /* blocs, détaillés */ ],
      "bareme": "1 point",             // proposition de notation (espace enseignant)
      "origine": "support-cours",      // support-cours | corige-application
      "tags": ["fractions", "conversion"]
    }
  ]
}
```

> Le support ne fournit **aucun corrigé** : les `corriges` ont été produits par
> l'équipe pédagogique à partir des méthodes du cours, et sont marqués
> `origine: "corige-application"`.

---

## 6. Quiz — `content/quiz.json`

```jsonc
{
  "quiz": [
    {
      "id": "quiz-ch1",                    // unique, lié au chapitre
      "titre": "Quiz — Chapitre 1 : Nombres",
      "chapitre": "ch1-nombres",           // doit exister dans chapitres/
      "description": "Entiers relatifs, puissances…",
      "questions": [
        {
          "q": "Calculer $(-7) + (+12)$.",   // énoncé (math $…$)
          "options": ["$-19$", "$+5$", "$-5$", "$+19$"],
          "reponse": 1,                       // index de la bonne option
          "explication": "Signes différents…"
        }
      ]
    }
  ]
}
```

> 6 quiz (un par chapitre) × 5 questions — **extensions pédagogiques**
> (le support n'en contient pas) : elles s'appuient uniquement sur les
> définitions et propriétés du cours. Même schéma que
> `site/data/quiz.json` (monorepo) : la notation se fait sur 20, le record
> et les points sont gérés par `services/quiz_service.py`.

---

## 7. Jeux — `content/jeux/*.json`

Paramètres et niveaux des jeux (défi de calcul mental, course aux fractions,
puzzle géométrique, bataille des nombres, jeu de symétrie, défi logique,
chasse aux erreurs, défis chronométrés) : difficulté, durées, seuils de
réussite, messages d'encouragement. La logique de jeu est dans
`screens/` + `services/` ; seuls les **paramètres et banques de questions**
sont éditables ici.

---

## 8. Validation

```bash
python3 tests/test_content.py    # schéma, unicité des ids, références croisées
```

Vérifie : JSON valides, ids uniques, blocs conformes, figures référencées
existantes, exercices référencés par les chapitres, LaTeX échappé
correctement, aucune formule sans délimiteur dans un champ `latex`.
