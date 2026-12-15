# Léonel MathX

Plateforme de mathématiques **Léonel MathX** — deux projets dans un même dépôt :

1. **MATH‑EduX6e** — application Android de mathématiques de 6e (Python/Kivy, APK compilé dans le cloud par GitHub Actions) — **§ A ci‑dessous** ;
2. le **site statique GitHub Pages** : cours, exercices corrigés, ressources et quiz interactifs, du collège à la terminale — **§ B ci‑dessous**.

> **Site en ligne : <https://leoneljs16.github.io/leonel-mathx/>**
> Dépôt : <https://github.com/leoneljs16/leonel-mathx>

---

# A. MATH‑EduX6e — Application Android 6e

> Signature : « Comprendre, raisonner, construire et réussir »
> **Aucun outil Android n'est installé en local** : développement avec OpenCode,
> compilation 100 % cloud (GitHub Actions + Buildozer), APK publié sur GitHub Releases.

## A.1. État d'avancement (phases)

| Phase | Contenu | État |
|---|---|---|
| 1 | Analyse du support, architecture, schéma de contenus, conversion des 6 chapitres + 23 exercices | ✅ fait |
| 2 | Identité visuelle, thème clair/sombre, navigation, accueil, chapitres/leçons, progression, objectifs, espaces + login enseignant | ✅ fait |
| 3 | Espace enseignant : banque d'exercices filtrable, préparation de séance + export PDF, calculatrice | ✅ fait |
| 4 | Espace élève complet : exercices auto-évalués, quiz notés sur 20, points et badges | ✅ fait |
| 5 | Moteur de rendu mathématique (KaTeX hors ligne) | ✅ fait |
| 6 | Atelier de géométrie dynamique | ✅ fait |
| 7 | Quiz chronométrés et 4 jeux interactifs | ✅ fait |
| 8 | Données SQLite et mode hors ligne | ✅ fait |
| 9 | Tests et optimisation (CI `tests.yml`, tailles d'écran, perf, polices) | ✅ fait |
| 10 | GitHub Actions debug/release et APK publié en Release | ✅ fait |

Documentation de référence :

- `docs/analyse-cours-6e.md` — analyse intégrale du support `T6/cours_6e.tex`
  (chapitres, leçons, figures, exercices, **incohérences relevées**).
- `docs/ARCHITECTURE.md` — architecture technique, moteur KaTeX, moteur
  géométrique, CI/CD, risques, roadmap.
- `docs/schema-contenus.md` — schéma JSON des contenus éditables.

## A.2. Contenus pédagogiques (modifiables sans recompiler)

Tout le contenu est en JSON dans `app/content/` :

```
app/content/
├── intro.json              ← objectifs et prérequis du cours
├── chapitres/              ← 6 chapitres (composantes I → VI), 22 leçons
│   ├── ch1-nombres.json
│   ├── ch2-operations.json
│   ├── ch3-algebre.json
│   ├── ch4-geometrie.json
│   ├── ch5-mesure.json
│   └── ch6-donnees.json
├── exercices.json          ← 23 exercices (3 niveaux) + corrigés détaillés
├── quiz.json               ← 6 quiz notés sur 20, 30 s par question
├── jeux/                   ← banques des jeux (calcul mental et bataille
│                             sont générés par l'application)
│   ├── fractions.json      ← 14 paires de fractions à comparer
│   └── suites.json         ← 14 suites à compléter
└── figures/*.json          ← 7 figures dynamiques (rendues nativement)
```

- Les formules sont écrites en **LaTeX** (`$…$` inline, blocs `math`) avec les
  notations exactes du support (`\dfrac`, `\widehat{A}`, `\PPCM`, `81{,}357`…).
- Les **corrigés** ne figuraient pas dans le support : ils ont été produits par
  l'équipe pédagogique et sont marqués `origine: "corige-application"`.
- Validation : `python3 tests/test_content.py` (ou `python3 tests/run_tests.py`).

## A.3. Interface et navigation (Phases 2 à 8)

```
main.py                     ← MathEduX6eApp : routeur + thème + préférences
assets/
└── www/                    ← KaTeX hors ligne : katex.min.js/.css + polices
app/
├── core/                   ← config, thème clair/sombre, routeur (historique)
├── components/             ← barre, cartes, logo, blocs pédagogiques, figures
│   ├── texte.py            ← markdown **gras** + math $…$ → markup Kivy
│   ├── math_label.py       ← formule $…$ → WebView KaTeX (repli lisible)
│   ├── bloc_view.py        ← paragraphes, listes, tableaux, boîtes colorées
│   ├── figure_view.py      ← rendu canvas des 7 figures JSON
│   └── geometrie_vue.py    ← plan de l'atelier : grille, gestes, export
├── geometry/               ← moteur géométrique : modèle + contraintes
│   ├── model.py            ← points, objets, contraintes, sérialisation
│   ├── contraintes.py      ← résolution par projections, lieux, mesures
│   ├── constructions.py    ← règle, compas, rapporteur, médiatrice…
│   └── outils.py           ← métadonnées de la barre d'outils, mesures
├── math_renderer/          ← moteur math : convertisseur natif (repli),
│                             génération HTML KaTeX, hôte WebView Android
├── screens/                ← accueil, chapitres/leçons, progression,
│                             objectifs, espaces (login local),
│                             banque + détail d'exercice, préparation de
│                             séance, calculatrice, m'exercer (auto-
│                             évaluation), quiz notés, atelier géométrie,
│                             mes figures, menu et partie de jeux
├── services/               ← contenu JSON, progression (badges), auth,
│                             séances (SQLite), export PDF (pur Python),
│                             calculatrice (priorités), quiz (records,
│                             chrono), jeux (génération, records),
│                             figures (sauvegardes SQLite)
├── database/               ← SQLite (progression, séances, figures,
│                             scores de jeu, activités, préf.)
└── content/                ← contenus pédagogiques éditables (JSON) :
                              6 chapitres, 23 exercices, 7 figures, 6 quiz,
                              banques de 2 jeux
```

- **Thème** bleu nuit / blanc : bouton `◐` sur l'accueil, mémorisé en base.
- **Navigation** : routeur avec historique (bouton `←`), écrans créés à la demande.
- **Espace enseignant** : mot de passe défini localement à la première
  utilisation (empreinte SHA-256, 100 % hors ligne) → menu à 7 outils.
- **Banque d'exercices** : 23 exercices filtrables par chapitre et niveau,
  consultation avec énoncé et corrigé affichable.
- **Préparation de séance** : sélection de leçons/exercices du chapitre,
  titre, notes, corrigés optionnels, enregistrement SQLite, **export PDF**
  (générateur pur Python Helvetica/WinAnsi — aucune dépendance ajoutée).
- **Calculatrice** : priorités (× et ÷ avant + et −), unaires (x², √, 1/x,
  %, ±), `Ans`, gestion d'erreur (division par 0, racine négative).
- **M'exercer** : les 23 exercices avec état (nouveau / tenté / réussi) et
  filtres ; l'auto-evaluation « J'ai réussi / Pas encore » alimente la
  progression — points du barème à la **première réussite uniquement**.
- **Quiz notés** : 6 quiz × 5 questions (un par chapitre), correction
  immédiate avec explication, note sur 20, record et points en base ;
  **30 s par question** affichées en chrono, auto-validation à 0 s
  (aucune note sur la question expirée).
- **Jeux** : 4 jeux jouables depuis la carte « Jeux » du menu élève —
  défi de calcul mental (généré, 15 s), bataille des nombres (12 s),
  course aux fractions et suites logiques (banques JSON) ; N manches,
  correction avec explication, **records en base** (aucun point de
  progression : les 64 points restent réservés aux exercices et quiz).
- **Atelier géométrie** : plan dynamique (grille à pas adaptatif, zoom au
  pince, déplacement de la vue) avec instruments — règle (segment/droite/
  demi-droite + mesure), compas (cercle), rapporteur (angle coté),
  milieu, **médiatrice, bissectrice, parallèle, perpendiculaire** (elles
  suivent les points après déplacement), gomme, annuler/rétablir par
  snapshots, **enregistrement des figures** (« Enregistrer » →
  « Mes figures » pour rouvrir ou supprimer) et export PNG. Cartes
  d'accès dans les menus élève et enseignant.
- **Figures sauvegardées** : chaque figure de l'atelier est stockée en
  SQLite (nom auto « Figure N », mise à jour par nom, compteur de
  points/objets et date sur la carte) — 100 % locale, aucune synchro.
- **Mode hors ligne** : aucune permission réseau, aucune URL externe ni
  import `socket`/`requests` dans le code (test automatisé), KaTeX et
  tous les contenus embarqués — un **parcours complet sous sockets
  bloqués** (leçons, exercices, quiz, jeux, atelier, figures) prouve le
  fonctionnement hors ligne.
- **Points & badges** : 34 points de barèmes + 30 points de quiz = 64
  points, 5 paliers de badges tous atteignables.
- **Rendu des formules** : **KaTeX embarqué hors ligne** (`assets/www/` :
  js + css + polices woff2, aucun CDN) via `MathLabel` — WebView sur
  Android, repli texte lisible ailleurs. Les **420 formules du support**
  sont validées par le rendu réel KaTeX (`node`) et la génération HTML ;
  le convertisseur natif de repli reste testé par
  `tests/test_math_native.py`.
- **Tests** : `python3 tests/run_tests.py` (contenus, spec, convertisseur,
  interface, Phases 3 à 10 — 134 tests, sans appareil Android).

## A.4. CI et compilation de l'APK (100 % cloud)

Deux workflows, tous déclenchés sans outil Android local :

**`.github/workflows/tests.yml`** (CI légère, Phase 9) — critère
**`tests.yml` vert** : à chaque *push*/*PR* touchant `main.py`, `app/`,
`tests/`, `buildozer.spec`, `requirements.txt` ou le workflow lui-même :

1. syntaxe Python de `main.py`, `app/` et `tests/` (`compileall`) ;
2. validation des **20 JSON de contenu** et des **workflows YAML** ;
3. suite complète sous `xvfb-run` (129 tests).

**`.github/workflows/build-android.yml`** (Phase 10, évolution du
*workflow éprouvé* `build-apk.yml`) — **jamais de « build réussi » sans
vérification réelle de l'APK** (présence, ABIs `arm64-v8a` +
`armeabi-v7a`, archive `unzip -t`, **signature** en mode release) :

1. **Debug automatique** : tout *push*/*PR* modifiant `main.py`, `app/`,
   `buildozer.spec`, `requirements.txt` ou `tests/` → job `checks`
   (syntaxe, spec, suite de tests) puis build **debug** → artefact
   `mathedux-debug` (30 jours).
2. **Release à la demande** : *Actions → Build Android APK → Run
   workflow* → choix `debug` / `release`.
3. **Release automatique** : publier une **GitHub Release** sur un tag
   `v*` → build **release** → l'APK `mathedux-release.apk` est **attaché
   à la Release** :

```bash
git tag v0.2.0 && git push --tags
gh release create v0.2.0 --target main --title "MATH-EduX6e v0.2.0"
# puis : Actions → Build Android APK (le job release s'y accroche)
# ou, sans gh : Releases → Draft a new release → tag v0.2.0 → Publish
```

**Signature release** : secret `ANDROID_KEYSTORE_B64` (keystore encodé
en base64) — *optionnel* : sans secret, un keystore de test est généré
sur la machine (Release de démonstration). L'APK n'est jamais publié
sans vérification (archive + ABIs + signature).

---


# B. Site GitHub Pages (statique)

Plateforme **100 % statique** publiée exclusivement sur **GitHub Pages** :
cours, exercices corrigés, ressources et quiz interactifs, du collège à la terminale.

- **Front-end uniquement** : HTML5, CSS3, Bootstrap 5, JavaScript.
- **Aucun back-end** : pas de Django, pas de PHP, pas de Node.js côté serveur, pas de PostgreSQL.
- **Contenus dans des fichiers JSON** : on modifie un fichier JSON, le site se met à jour au prochain *push*.
- **Formules avec MathJax** (chargé en différé depuis un CDN).
- **Quiz interactifs en JavaScript** avec correction immédiate, explications et score enregistré dans `localStorage`.
- **Interface responsive** (Bootstrap 5) et navigation fluide entre les rubriques.

## 1. Architecture du projet

```
.
├── README.md                 ← ce fichier
├── .github/
│   └── workflows/
│       ├── tests.yml         ← CI légère : syntaxe, JSON, workflows, suite de tests (Phase 9)
│       ├── deploy-pages.yml  ← publie le site sur GitHub Pages à chaque push sur main
│       └── build-android.yml ← build APK debug/release + attachement aux Releases (Phase 10)
├── site/                     ← LE SITE GITHUB PAGES (racine publiée)
│   ├── .nojekyll             ← désactive le traitement Jekyll de GitHub Pages
│   ├── index.html            ← accueil
│   ├── cours.html            ← cours par niveau / chapitre / leçon
│   ├── exercices.html        ← exercices filtrables + corrections
│   ├── ressources.html       ← catalogue de ressources filtrable
│   ├── quiz.html             ← quiz interactifs
│   ├── 404.html              ← page 404 personnalisée
│   ├── css/style.css         ← styles personnalisés (complément Bootstrap)
│   ├── js/
│   │   ├── app.js            ← noyau : navigation, fetch JSON, typeset MathJax
│   │   ├── accueil.js        ← statistiques et cartes de l'accueil
│   │   ├── cours.js          ← rendu des niveaux/chapitres/leçons
│   │   ├── exercices.js      ← filtres et affichage des corrections
│   │   ├── ressources.js     ← catalogue filtrable
│   │   └── quiz.js           ← moteur de quiz (questions, score, records)
│   ├── data/                 ← CONTENUS ÉDITABLES (voir §3)
│   │   ├── cours.json
│   │   ├── exercices.json
│   │   ├── ressources.json
│   │   └── quiz.json
│   └── vendor/               ← dépendances embarquées (aucune installation requise)
│       ├── bootstrap/        ← Bootstrap 5.3.3 CSS + JS bundle
│       └── bootstrap-icons/  ← polices d'icônes
└── tests/                    ← scripts de vérification (dont check_site.py)
```

Le dépôt GitHub est préparé pour le nom **`leonel-mathx`** (voir §5).

---

## 2. Fonctionnement

### 2.1 Pages et navigation

| Page            | Rôle                                                             |
| --------------- | ---------------------------------------------------------------- |
| `index.html`    | accueil : chiffres clés, cartes de niveaux, leçons à découvrir    |
| `cours.html`    | barre de niveaux + accordéon des chapitres + leçon affichée        |
| `exercices.html`| filtres niveau / chapitre / difficulté + correction affichable     |
| `ressources.html`| catalogue filtrable par type et niveau                           |
| `quiz.html`     | liste des quiz → déroulé question par question → score             |
| `404.html`      | page d'erreur fournie par GitHub Pages                            |

La navigation est commune à toutes les pages (barre Bootstrap fixe), les liens sont
**relatifs** : le site fonctionne aussi bien à la racine du domaine que sous
`https://<utilisateur>.github.io/<depot>/`.

Les paramètres d'URL permettent le lien direct (partage / historique) :

- `cours.html?niveau=3e&lecon=3e-second-degre`
- `exercices.html?niveau=2de`
- `quiz.html?id=quiz-3e`

### 2.2 Formules mathématiques (MathJax)

Chaque page charge MathJax **en différé** (`defer`) depuis `cdn.jsdelivr.net`, avec la
configuration :

```js
inlineMath:  [['$', '$'], ['\\(', '\\)']]
displayMath: [['\\[', '\\]']]
```

Le JavaScript appelle `MathJax.typesetPromise()` après chaque rendu dynamique
(leçon, correction, question de quiz). Si le CDN est lent ou indisponible, le site
reste utilisable : le texte source des formules s'affiche et les fonctions ne bloquent pas.

### 2.3 Quiz interactifs (`js/quiz.js`)

1. Liste des quiz (cartes, nombre de questions, record personnel).
2. Une question à la fois, 4 propositions, barre de progression.
3. Clic sur une réponse → bonne/mauvaise réponse mise en couleur + **explication** affichée.
4. Écran final : score / total, message d'encouragement, boutons *Recommencer* et *Retour*.
5. Le meilleur score est conservé dans `localStorage` (`lmx-quiz-scores`).

### 2.4 Optimisation pour connexions lentes

- Aucun framework complet : Bootstrap 5 est **embarqué localement** (`site/vendor`), pas de jQuery.
- JavaScript en `defer`, chargement asynchrone des JSON (`fetch` + cache mémoire).
- MathJax n'est chargé qu'en différé et seulement utile aux pages de contenu.
- Pas d'image lourde : icônes en police locale, zéro dépendance à un service externe hors MathJax.
- Contenus JSON compressés par GitHub Pages (gzip automatique).

---

## 3. Modifier le contenu (sans toucher au code)

Tout le contenu éducatif est dans `site/data/*.json` : on édite, on sauvegarde, on *push*.

### `site/data/cours.json`

```jsonc
{
  "niveaux": [
    {
      "id": "3e",              // utilisé dans les URLs : cours.html?niveau=3e
      "titre": "Troisième",
      "resume": "…",
      "chapitres": [
        {
          "id": "3e-nombres",  // doit être unique
          "titre": "Nombres et calculs",
          "lecons": [
            {
              "id": "3e-second-degre",   // URL : &lecon=3e-second-degre
              "titre": "Équations du second degré",
              "resume": "…",
              "contenu": [                // blocs de contenu, dans l'ordre
                { "p": "Texte libre (HTML autorisé : <strong>, …)" },
                { "math": "x = \\frac{-b \\pm \\sqrt{\\Delta}}{2a}" },
                { "liste": ["élément avec $math$ inline", "…"] }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

### `site/data/exercices.json`

```jsonc
{
  "exercices": [
    {
      "id": "ex-3e-nombres-1",
      "niveau": "3e",                 // doit exister dans cours.json
      "chapitre": "3e-nombres",       // doit exister dans cours.json
      "difficulte": "facile",         // facile | moyen | difficile
      "enonce": "Résoudre $x^2 - 5x + 6 = 0$.",
      "solution": [ { "p": "…" }, { "math": "…" } ]
    }
  ]
}
```

### `site/data/quiz.json`

```jsonc
{
  "quiz": [
    {
      "id": "quiz-3e",
      "titre": "Quiz 3e — Préparation au brevet",
      "niveau": "3e",
      "description": "…",
      "questions": [
        {
          "q": "Question avec $formule$",
          "options": ["$a$", "$b$", "$c$", "$d$"],  // 4 propositions
          "reponse": 1,                             // index de la bonne réponse (0-3)
          "explication": "Expliquée après réponse."
        }
      ]
    }
  ]
}
```

### `site/data/ressources.json`

Cartes du catalogue : `type` (`parcours`, `exercices`, `quiz`, `methode`), `niveau`,
`titre`, `description`, `url` (lien **interne** du site, ex. `cours.html?niveau=6e`).

> Après modification : valider le JSON avec `jq . site/data/cours.json` (ou un
> validateur JSON en ligne) puis lancer `python3 tests/check_site.py`.

---

## 4. Prévisualiser le site en local

Le site est 100 % statique : n'importe quel serveur de fichiers convient.

```bash
cd site
python3 -m http.server 8000
# puis ouvrir http://localhost:8000
```

Vérifications automatiques (liens, pages, JSON, formules, quiz) :

```bash
python3 tests/check_site.py     # structure, liens internes, cohérence JSON
node --check site/js/*.js       # syntaxe JavaScript
```

---

## 5. Publier sur GitHub Pages

### 5.1 Préparation du dépôt `leonel-mathx`

> Le dépôt **<https://github.com/leoneljs16/leonel-mathx>** existe déjà et le code y est
> poussé (`origin/main`). Les commandes ci-dessous servent à le recréer ou à cloner ailleurs.

```bash
# depuis la racine du projet
git init
git add .
git commit -m "feat: site GitHub Pages — cours, exercices, ressources et quiz"

# créer le dépôt GitHub (GitHub CLI requis et authentifié : gh auth login)
gh repo create leonel-mathx --public --source=. --remote=origin --push

# ou, sans GitHub CLI :
#   créer le dépôt leonel-mathx sur https://github.com/new
git remote add origin https://github.com/<votre-compte>/leonel-mathx.git
git push -u origin main
```

### 5.2 Activation de GitHub Pages

Le workflow **`Deploy site GitHub Pages`** (`.github/workflows/deploy-pages.yml`) se
déclenche à chaque *push* sur `main` :

1. vérifie la syntaxe JavaScript et l'intégrité des liens/JSON (`tests/check_site.py`) ;
2. emballe le dossier `site/` (`upload-pages-artifact`) ;
3. publie via `actions/deploy-pages`.

Il faut seulement, **une seule fois**, choisir la source de Pages :

> **Settings → Pages → Source : GitHub Actions**

L'URL publique est : **<https://leoneljs16.github.io/leonel-mathx/>**
(déjà configurée : `Settings → Pages → Source : GitHub Actions`)

> Aucun hébergement externe n'est utilisé : GitHub Pages est la seule solution de
> publication du projet.

---

## 6. Contraintes respectées

| # | Contrainte | Réponse |
|---|------------|---------|
| 1 | HTML5, CSS3, Bootstrap 5, JavaScript | `site/*.html`, `css/`, `vendor/bootstrap`, `js/` |
| 2 | Pas de Django/PHP/Node.js serveur/PostgreSQL | site statique pur, aucun back-end |
| 3 | Contenus en JSON | `site/data/{cours,exercices,ressources,quiz}.json` |
| 4 | MathJax | configuration + typeset après chaque rendu |
| 5 | Quiz interactifs en JavaScript | `site/js/quiz.js` |
| 6 | Interface responsive | Bootstrap 5 + media queries |
| 7 | Navigation fluide | barre commune, liens relatifs, URLs avec paramètres, retour en haut |
| 8 | Contenus faciles à modifier | tout le contenu dans `data/*.json` (§3) |
| 9 | Performances sur connexion lente | JS/CSS embarqués, `defer`, gzip, pas d'image lourde |
| 10 | Configuration GitHub Pages | `.github/workflows/deploy-pages.yml` + `site/.nojekyll` |

---

## 7. Tests

```bash
python3 tests/check_site.py   # liens, pages, JSON, cohérence des références
node --check site/js/app.js   # (et les autres fichiers js/)
```

`check_site.py` vérifie notamment :

- la présence de toutes les pages et de tous les assets référencés ;
- tous les liens internes (HTML et URL des ressources) ;
- la validité JSON et la cohérence `niveau` / `chapitre` / `lecon` entre les fichiers ;
- la structure des quiz (4 options, index de réponse valide, explication présente) ;
- la présence des blocs de formules MathJax.
