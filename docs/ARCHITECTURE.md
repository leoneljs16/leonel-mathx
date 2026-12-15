# Architecture technique — MATH‑EduX6e (Léonel MathX)

Application Android de mathématiques 6e, marque **Léonel MathX**,
signature « Comprendre, raisonner, construire et réussir ».

Contrainte fondamentale : **aucun outil Android installé en local**.
Développement avec OpenCode, stockage GitHub, compilation 100 % cloud
(GitHub Actions + Buildozer), livraison via GitHub Releases.

---

## 1. Pile technologique

| Couche | Choix | Justification |
|---|---|---|
| Langage | Python 3.11+ | Écosystème du projet, tests faciles |
| UI | Kivy 2.3.1 | Déjà compilé avec succès dans ce dépôt (workflow `build-android.yml`) |
| Packaging Android | Buildozer 1.6.0 + python‑for‑android | Standard Kivy, éprouvé par le CI existant |
| Rendu math | **KaTeX embarqué** (assets locaux) + `android.webkit.WebView` | Rendu hors ligne, rapide, qualité typographique |
| Données locales | `sqlite3` (stdlib) | Progression, quiz, constructions, signets |
| Contenus pédagogiques | **JSON éditables** dans `app/content/` | Modifier un cours = modifier un JSON, sans toucher au code |
| CI/CD | GitHub Actions (ubuntu‑24.04) | Compilation cloud, artifacts + Releases |

Dépendances Python limitées à `kivy` (+ `pyjnius` fourni par p4a pour le WebView) :
l'app doit rester fluide sur smartphones d'entrée/gamme.

---

## 2. Arborescence cible

```
.
├── main.py                     ← point d'entrée (import de app)
├── buildozer.spec              ← config Android (title = MATH-EduX6e)
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── core/                   ← thème, constantes, navigation, utilitaires
│   │   ├── theme.py            (bleu nuit #0D1B2A, bleu électrique #1B6DE0, orange #FF8C1A, blanc)
│   │   ├── router.py           (gestion des écrans / piles de navigation)
│   │   └── config.py           (versions, clés SQLite, chemins)
│   ├── screens/                ← un écran = un fichier KV + classe
│   │   ├── accueil.py          (logo, Espace Enseignant / Élève, progression, chapitres, activités récentes)
│   │   ├── espace_enseignant.py / espace_eleve.py
│   │   ├── chapitres.py  lecon.py  exercices.py  quiz.py  jeux.py
│   │   ├── progression.py  atelier_geo.py  outils.py
│   ├── components/             ← briques réutilisables
│   │   ├── math_label.py       (formule inline/bloc → WebView KaTeX)
│   │   ├── figure_view.py      (rendu des figures JSON)
│   │   ├── carte.py, en_tete.py, barre_niveau.py, modale.py…
│   ├── models/                 ← dataclasses : Chapitre, Lecon, Exercice, Quiz…
│   ├── services/               ← logique métier
│   │   ├── content_service.py  (chargement/validité des JSON)
│   │   ├── progression_service.py, quiz_service.py, export_service.py (PDF)
│   ├── database/               ← SQLite : schéma, migrations, accès
│   ├── geometry/               ← moteur géométrique vectoriel
│   │   ├── model.py            (points, segments, cercles, contraintes)
│   │   ├── contraintes.py      (perpendiculaire, parallèle, médiatrice, milieu…)
│   │   ├── constructions.py    (bissectrice, médiatrice, triangle 3 côtés…)
│   │   └── outils.py           (règle, compas, rapporteur — interactions)
│   ├── math_renderer/          ← conversion LaTeX → HTML KaTeX + gestion delimiters
│   └── content/                ← CONTENUS ÉDITABLES (sans recompiler l'app)
│       ├── chapitres/*.json
│       ├── exercices.json
│       ├── quiz/*.json
│       ├── jeux/*.json
│       └── figures/*.json
├── assets/
│   ├── www/                    ← katex.min.js, katex.min.css, polices (hors ligne)
│   ├── fonts/ icons/ images/ themes/
├── .github/workflows/
│   ├── tests.yml               ← tests à chaque push/PR
│   └── build-android.yml       ← build APK debug + release, publication Releases
├── tests/                      ← tests unitaires (pytest-like maison, déjà en place)
├── docs/                       ← analyse, architecture, schémas, guides
└── README.md
```

Le dossier `site/` (GitHub Pages existant) est conservé : monorepo, workflows séparés.

---

## 3. Moteur mathématique (exigence prioritaire)

### 3.1 Choix : KaTeX hors ligne dans un WebView

- `assets/www/` embarque `katex.min.js`, `katex.min.css` et les polices
  (woff2) → **aucun CDN, fonctionne 100 % hors ligne**.
- Composant `MathLabel` (Kivy) :
  1. détecte les délimiteurs `$…$` (inline) et `$$…$$` / blocs dédiés ;
  2. génère un fragment HTML autonome (`katex.renderToString`) ;
  3. sur Android, affiche via `android.webkit.WebView` (fond transparent,
     taille calculée) ; sur desktop/tests, repli sur un libellé texte
     « lisible » (LaTeX dépouillé) pour que les tests tournent sans Android ;
  4. hauteur mesurée puis intégrée au `ScrollView` Kivy.
- Le **contenu d'une leçon** est rendu bloc par bloc : les paragraphes avec
  formules inline passent par `MathLabel`, les formules de bloc par un
  `MathLabel` en mode display.
- Zoom : la fenêtre WebView est ajoutée avec `FLAG_NOT_TOUCHABLE` (les
  touches traversent jusqu'au `ScrollView` Kivy) ; le zoom tactile est donc
  désactivé, les formules étant dimensionnées en CSS px proportionnels à la
  largeur du widget (viewport recalé à chaque largeur).

**Implémenté (Phase 5)** : `app/math_renderer/katex_html.py` (segments,
échappement, documents autonomes + cache), `app/math_renderer/webview_android.py`
(hôte `WindowManager`/`evaluateJavascript`, repli par exceptions),
`app/components/math_label.py` (`MathLabel` + `etiquette`). Branchement :
`bloc_view` (paragraphes, listes, cellules, blocs `math`) et écran quiz.
Validations : les **420 formules uniques du support** sont rendues par le
vrai KaTeX (`node`) sans erreur, chaque formule génère son document HTML,
et aucun repli n'affiche de LaTeX brut — `tests/test_phase5.py`.

### 3.2 Cas d'usage couverts (tests de non‑régression)

`\dfrac{3}{4}+\dfrac{5}{6}`, `A=\{1,2,3,4,5\}`, `x^2+3x-4=0`, `AB=AC`,
`3\dfrac{2}{5}`, `81{,}357`, `35\,961`, `\PPCM(a,b)\times\PGCD(a,b)=a\times b`,
`\widehat{A}=55°`, `d=2r`, `C=2\pi r`, `y=ax`, `(AC)\perp(BD)`, `A(3\,;\,2)`.

### 3.3 Risques et parades

| Risque | Parade |
|---|---|
| WebView indisponible / plantage | Repli texte lisible + journalisation ; jamais de code LaTeX brut « tel quel » affiché comme s'il était rendu |
| Formule inline au milieu d'un paragraphe | découpage du texte en segments texte/formule, disposition verticale alignée |
| Hauteur WebView mal calculée | rendu puis mesure `evaluateJavascript` → `document.body.scrollHeight`, avec marge |
| Polices lourdes | polices KaTeX woff2 seules (20 fichiers, ≈ 300 Ko — woff/ttf exclus) embarquées |
| Performance sur appareil modeste | cache des fragments HTML, WebView unique réutilisé par écran si nécessaire |

---

## 4. Géométrie dynamique

Moteur **vectoriel maison** dans `app/geometry/` (pas de dépendance externe) :

- **Modèle** : `Point` (x, y, étiquette), `Figure` = liste d'objets
  (segment, demi‑droite, droite, cercle, arc, angle, polygone) + liste de
  **contraintes**.
- **Contraintes** : distance fixe, milieu, perpendiculaire, parallèle,
  point sur segment/cercle, médiatrice, bissectrice. Résolution par
  itérations de projection (assez pour les constructions de 6e, stable et
  rapide).
- **Rendu** : canvas Kivy (traits, arcs, cotations, angles), grille
  activable, zoom/déplacement (gestes), sélection/drag des points libres.
- **Instruments** : règle graduée (affichage de la longueur pendant le
  tracé), compas (cercle de centre/rayon donnés), rapporteur (mesure
  d'angle), crayon, gomme.
- **Constructions** : parallèle, perpendiculaire, médiatrice, bissectrice,
  triangle à 3 côtés (étapes guidées façon méthode du cours §4.6),
  cercle (O, r), mesures dynamiques.
- **Historique** : pile annuler/rétablir (snapshot JSON du modèle),
  export PNG (`Widget.export_to_png`) et sauvegarde SQLite.

Les constructions sont **géométriquement cohérentes** : déplacer un point
libre recalcule les objets contraints, on ne « redessine pas » à la main.

**Implémenté (Phase 6)** :

- `app/geometry/model.py` — `Point`, objets (`Segment`, `Droite`,
  `DemiDroite`, `Cercle`, `Angle`, `Polygone`, `LigneConstruite`),
  contraintes (`milieu`, `sur_droite`, `sur_cercle`, `equidistant`),
  sérialisation JSON (`to_dict`/`from_dict`) pour l'historique.
- `app/geometry/contraintes.py` — résolution par projections itératives
  (40 passes), lieux et mesures (`elements_ligne`, `mesure_angle`).
- `app/geometry/constructions.py` — règle (segment/droite/demi-droite),
  compas (cercle), rapporteur (angle), milieu contraint, médiatrice,
  bissectrice, parallèle, perpendiculaire — toutes **dynamiques**.
- `app/geometry/outils.py` — métadonnées de la barre (libellés, guides,
  points requis), dispatch de construction, mesures vivantes pendant
  l'apercu (virgule décimale française).
- `app/components/geometrie_vue.py` — canvas (grille à pas adaptatif +
  axes, objets, points libres/dépendants, arc du rapporteur coté,
  aperçu pointillé), repère monde ↔ écran, hit-testing (points/objets),
  gestes : drag de point, pan, pinceau (zoom), tout le texte rendu dans
  le canvas (`CoreLabel`) pour un export PNG complet.
- `app/screens/atelier_geo.py` — barre de 22 boutons réels (13 outils +
  Grille/Zoom/Annuler/Rétablir/Effacer/Enregistrer/Figures/Export PNG),
  machine à états des
  taps (2 ou 3 points, points auxiliaires créés au besoin), historique
  par snapshots (60 max), statut-guide et mesures en direct.
- Tests : `tests/test_phase6.py` (20 tests) — critère **médiatrice /
  bissectrice / parallèle fonctionnelles** vérifié après déplacement.

Reportés : crayon, triangle à 3 côtés à étapes guidées, cotation sur le
canvas (les mesures sont affichées dans le statut). La sauvegarde
SQLite des figures est livrée en Phase 8 (§11).

---

## 5. Données et mode hors ligne

- Tout est embarqué dans l'APK : cours, exercices, quiz, jeux, KaTeX.
- SQLite (`mathedux6e.db`) pour : progression, résultats de quiz,
  scores de jeux, figures de l'atelier, séances, historique,
  points/badges, préférences (thème, rôle).
- Aucune fonctionnalité essentielle n'exige Internet : aucune permission
  réseau dans `buildozer.spec`, aucune URL externe ni import réseau dans
  le code (vérifié par test, §11). La synchro (futures mises à jour de
  contenus) sera l'unique usage réseau.
- Rôles : **Élève** (par défaut) et **Enseignant** (séparés) ;
  authentification enseignant locale (code PIN configuré au premier
  usage, hashé dans SQLite) — pas de compte externe, cohérent avec le
  100 % hors ligne. (Point à valider : voir §8.)

---

## 6. GitHub Actions

### 6.1 `tests.yml`
Push/PR → syntaxe Python, tests unitaires (navigation, contenu JSON,
moteur math, base SQLite, moteur géométrique), validation des JSON de
contenu et des workflows.

**Implémenté (Phase 9)** : `.github/workflows/tests.yml`, déclencheurs
`push`/`pull_request` (chemins `main.py`, `app/**`, `tests/**`,
`buildozer.spec`, `requirements.txt`, le workflow) + `workflow_dispatch`,
`concurrency` annulant les runs obsolètes. Étapes : `compileall` sur
`main.py app tests`, validation des 20 JSON de contenu et de tous les
workflows YAML (`yaml.safe_load`, `jobs` non vides), puis
`xvfb-run -a python tests/run_tests.py` (job `checks` de `build-android.yml`
reste le gate du build long).

### 6.2 `build-android.yml` (évolution du `build-apk.yml` existant)
Le workflow actuel est **éprouvé** (patchs buildozer/p4a, cache SDK/NDK,
vérification des ABIs) : on le généralise plutôt que de le réécrire.

- Déclencheurs : `push` (fichiers de l'app), `workflow_dispatch`
  (**mode debug**), `release published` / tag `v*` (**mode release**).
- Étapes : checks → Java 17 → Python 3.11 → deps système → Buildozer →
  patchs connus → cache SDK/NDK → `buildozer android debug` ou `release`
  → vérification présence/ABIs/validité de l'APK → **artifact**.
- Mode release : signature `zipalign`/`apksigner` avec keystore généré
  depuis un secret GitHub (`ANDROID_KEYSTORE_B64`) si présent, sinon APK
  non signé documenté comme tel ; création automatique de la **GitHub
  Release** avec l'APK en pièce jointe.
- Jamais de « build réussi » sans vérification réelle de l'APK produit.

**Implémenté (Phase 10)** : `.github/workflows/build-android.yml`
(renommé depuis `build-apk.yml`, pipeline de build éprouvé inchangé) :

- **Déclencheurs** : `push`/`pull_request` (chemins applicatifs) →
  mode **debug** ; `workflow_dispatch` avec `inputs.mode`
  (choice `debug`/`release`, défaut `debug`) ; `release: types:
  [published]` → mode **release** (un push de tag `v*` seul ne
  déclenche pas un build de 3 h : la Release publiée est le
  déclencheur, cf. §6.3).
- `env.MODE` : expression GitHub `release → release`, sinon
  `inputs.mode`, sinon `debug`. Permissions `contents: write` pour
  `gh release upload`.
- **Signature** (release seulement) : keystore fourni par le secret
  `ANDROID_KEYSTORE_B64` (base64) ; sinon `keytool -genkeypair` de
  test sur la machine (Release de démonstration, avertie dans les
  logs) ; patch du spec à la volée (`android.keystore*`,
  `android.debug = 0`).
- **Vérifications avant publication** : présence de l'APK, `unzip -t`,
  ABIs `arm64-v8a` + `armeabi-v7a`, puis `apksigner verify` (repli
  `jarsigner`) en release — artefact `mathedux-$MODE` (l'ancien nom
  `TestKivy.apk` a été généralisé), et sur `release: published`,
  `gh release upload <tag> mathedux-release.apk --clobber`.
- `source.exclude_files` du spec interdit l'embarquement des APK et
  du keystore dans le package.

### 6.3 Déclenchement documenté (README)
- Manuel : *Actions → Build Android APK → Run workflow* (choix debug/release).
- Automatique : tag `git tag v0.2.0 && git push --tags` → publication de
  la Release (`gh release create v0.2.0 --target main` ou l'onglet
  *Releases* de GitHub) → le workflow `release: published` build le
  release et **attache l'APK à la Release**.

**Implémenté (Phase 10)** : procédure réelle dans le README §A.4
(artefact debug, Release + APK attaché, secret de signature).

---

## 7. Risques majeurs (synthèse)

| # | Risque | Sévérité | Atténuation |
|---|---|---|---|
| 1 | Rendu KaTeX dans WebView Kivy (hauteur, intégration scroll) | **Haute** | Prototype dès la Phase 5, tests sur APK réel, repli texte |
| 2 | Compilation Android longue/fragile en CI | Haute | Réutiliser le workflow déjà vert ; cache ; patchs versionnés |
| 3 | Géométrie dynamique sous‑estimée | Haute | Moteur minimal d'abord (tracer/mesurer/drag), contraintes ensuite |
| 4 | Poids de l'APK (KaTeX + polices + contenus) | Moyenne | Polices minimales, JSON compressés, pas d'images lourdes |
| 5 | Perf sur appareil modeste | Moyenne | Pas de 3D, canvas simples, cache, tests de chargement |
| 6 | Dérive du contenu par rapport au support | Moyenne | JSON validés en CI + `docs/analyse-cours-6e.md` comme référence |
| 7 | Corrigés d'exercices non fournis par le support | Basse | Corrigés rédiger par l'équipe, marqués `origine: corige-application` |

---

## 8. Décisions à valider (par défaut retenus)

1. **Auth enseignant** : code PIN local (hors ligne) — *défaut*.
2. **Nom de paquete Android** : `org.leonelmathx.mathedux6e` — *défaut*.
3. **Monorepo** : l'app vit dans le même dépôt que le site GitHub Pages — *défaut*.
4. **Quiz et jeux** : extensions pédagogiques identifiées comme telles (le support n'en contient pas).

---

## 9. Roadmap (phases de développement)

| Phase | Contenu | Critère de fin |
|---|---|---|
| **1** Analyse & architecture | Ce document, `analyse-cours-6e.md`, schéma de contenu, squelette du dépôt, conversion du chapitre 1 | Docs commités, JSON chapitre 1 validé |
| **2** Identité visuelle & interface principale | Thème, router, écran d'accueil, navigation rôles | Accueil + navigation réels, tests verts |
| **3** Espace enseignant | Cours, banque d'exercices, préparation de séance, export PDF, outils (calculatrice…) | Séance générée + PDF exporté |
| **4** Espace élève | Leçons, exercices avec correction pédagogique, progression | Exercice complet corrigé de bout en bout |
| **5** Moteur mathématique | KaTeX hors ligne, `MathLabel`, tests de formules | Toutes les formules du support rendues |
| **6** Géométrie dynamique | Atelier : instruments, contraintes, constructions, export | Médiatrice/bissectrice/parallèle fonctionnelles |
| **7** Jeux & quiz | Quiz chronométrés, 4+ jeux interactifs, scores | Quiz + 4 jeux jouables |
| **8** Données & hors ligne | SQLite complet, badges, sauvegardes, offline check | Test hors ligne concluant |
| **9** Tests & optimisation | Suite de tests élargie, perf, polices, tailles d'écran | `tests.yml` vert, APK testé |
| **10** CI & APK | `build-android.yml` debug/release, Releases, documentation | APK téléchargeable depuis une Release |

Chaque phase se termine par : code fonctionnel, tests, mise à jour du README,
commit clair. **Aucun bouton fictif, aucune page vide.**

---

## 10. Jeux et quiz chronométrés (Phase 7)

**Implémenté** :

- **Quiz chronométrés** — `content/quiz.json` porte un champ `chrono`
  (secondes, 30 s sur les 6 quiz) exposé par `quiz_service.chrono()`.
  `QuizJeuScreen` affiche l'horloge, la décrémente chaque seconde et
  **auto-valide à 0 s** : choix forcé à `-1` (la bonne réponse s'affiche
  avec l'explication, aucune note sur la question expirée, message
  « Temps écoulé ! »). L'horloge se désinscrit toute seule si l'on
  quitte l'écran (garde `manager.current`).

- **4 jeux jouables** — carte « 🎲 Jeux » dans le menu élève (7 accès) :
  - `calcul_mental` — généré (opérateurs `+ − × ÷`, distracteurs
    plausibles, 4 propositions, 15 s) ;
  - `bataille` — deux nombres à comparer, 12 s, format français ;
  - `fractions` — banque JSON, deux `$\dfrac{…}{…}$` à comparer,
    côtés tirés au sort ;
  - `suites` — banque JSON, 4 propositions mélangées, explication.
  Chaque partie : N manches, entête `manche · score · chrono`,
  correction avec explication, écran de fin (score, record, Recommencer /
  Retour aux jeux).

- `app/services/jeux_service.py` — génération des questions (tirage sans
  répétition dans la partie grâce à `exclusion`, reset en fin de
  banque), formatage français (virgule décimale), `enregistrer_score`
  → table `jeux_scores` + activité journalisée. **Aucun point de
  progression** : les 64 points du barème restent réservés aux
  exercices et quiz.

- `content_service.jeux()/jeu()` — lecture de `content/jeux/*.json`
  (un fichier par jeu, même cache que les autres contenus).

- `app/screens/jeux.py` — `JeuxListScreen` (4 cartes avec record) et
  `JeuScreen` ; `OptionJeu` gère les états bon/mauvais/neutre et
  affiche soit un texte nu, soit une formule KaTeX centrée en enfant.

- Tests : `tests/test_phase7.py` (18 tests) — critère **quiz + 4 jeux
  jouables** : contenus, générations, chronos (décroissance, expiration,
  désinscription), parties complètes des 4 jeux, records/activités,
  navigation (menu élève, retour).

---

## 11. Données SQLite et mode hors ligne (Phase 8)

**Implémenté** :

- **Sauvegardes des figures** (report Phase 6) —
  `app/services/figures_service.py` sur la table `constructions`
  (nom, JSON du `Figure.to_dict()`, timestamp) : `enregistrer` en
  **upsert par nom** (une entrée par figure, mise à jour), `nom_suivant`
  (« Figure 1 », « Figure 2 »… le numéro libéré est repris),
  `lister`/`charger`/`supprimer`, `compte`, refus des figures vides ;
  chaque opération est journalisée en `activites`.

- **Barre d'atelier** — deux boutons réels en plus (22 au total) :
  « Enregistrer » (nom auto, re-enregistre la figure courante) et
  « Figures » → `FiguresScreen`. `effacer` repart d'une figure neuve
  (plus de nom de sauvegarde courant).

- **`app/screens/figures.py`** — liste des sauvegardes (carte : nom,
  compteur points/objets, date `date_fr`) ; toucher une carte rouvre la
  figure dans l'atelier (`entrer(figure_nom=…)` restaure le modèle et
  remet l'historique à zéro), bouton « Supprimer » par rangée, état vide
  explicite (« Aucune figure enregistrée… »).

- **Mode hors ligne prouvé** — `tests/test_phase8.py` (7 tests) :
  - `test_code_sans_dependance_reseau` : AST de tous les `.py` de
    `app/` — aucun import `socket`/`requests`/`urllib.request`/…
    et aucune URL `http(s)://` ;
  - `test_ressources_katex_sans_reseau` : KaTeX local (js/css/polices)
    génère ses documents sous sockets bloqués, sans CDN ;
  - `test_parcours_complet_hors_ligne` : **parcours complet avec
    `socket.connect`/`create_connection`/`getaddrinfo` neutralisés** —
    menus, leçon, exercice auto-évalué, quiz complet, jeu complet,
    atelier (construction + export PNG + enregistrement), figures,
    banque, séance, calculatrice, progression ;
  - `test_persistance_locale_sous_blocage` : écritures SQLite (préférence,
    figure, activité) relues après réouverture de la connexion, toujours
    sous sockets bloqués.

- Tests : `tests/test_phase8.py` (7 tests) — critère **test hors ligne
  concluant** + cycle complet des sauvegardes (insert, mise à jour,
  chargement, suppression, état vide de l'écran).

---

## 12. Tests élargis et optimisation (Phase 9)

**Implémenté** :

- **`tests.yml` vert** (critère de phase) — voir §6.1 : CI légère
  dédiée, sans build Android, sur les chemins applicatifs.

- **Suite élargie** — `tests/test_phase9.py` (7 tests, **129 au total**) :
  - `test_sources_compilent` : `compile()` sur tous les `.py` de
    `main.py`, `app/` et `tests/` (syntaxe globale, hors CI) ;
  - `test_json_contenu_valides` : les **20 JSON** de `app/content/`
    se chargent et leurs décomptes tiennent (6 chapitres, 6 quiz,
    4 jeux, 7 figures, banque et intro non vides) ;
  - `test_workflows_yaml_valides` : tous les `.github/workflows/*.yml`
    se parsent, ont des `jobs` non vides, des noms uniques, et
    **`tests.yml` existe** ;
  - `test_petites_et_grandes_fenetres` : les **18 écrans** sont
    construits et `do_layout` + `ScrollView.update_from_scroll`
    calculés en **320×568** puis **1280×800** — aucune taille NaN ou
    négative, boutons/cartes avec dimensions finies, ScrollView
    principal exploitable, atelier avec vue ≥ `dp(300)` et barre
    d'outils horizontale à `dp(50)`, chronos arrêtés en fin de parcours ;
  - `test_perf_constructions_et_jeux` : budgets de non-régression
    (< 5 s) pour 200 médiatrices avec déplacement/solveur et
    100 générations de jeux ;
  - `test_perf_repli_toutes_formules` : toutes les formules `$…$`
    des contenus (≥ 300) passées par le repli natif en < 5 s ;
  - `test_polices_katex_coherentes` : les **20 références** du CSS
    KaTeX et les **20 fichiers woff2** de `assets/www/fonts/` coïncident
    exactement (ni fichier orphelin, ni référence cassée) et aucune
    police externe n'est référencée par le code.

- **Budgets larges volontaires** : ces mesures détectent les
  régressions (boucle exponentielle, refonte coûteuse), pas un bench
  de performance fine.

- Tests : `python3 tests/run_tests.py` → **129 tests** ; smoke local
  `timeout 15 python3 main.py` (exit 124, sans traceback).

---

## 13. CI debug/release et APK en Release (Phase 10)

**Implémenté** :

- **`build-android.yml`** (renommé `build-apk.yml`) — voir §6.2 :
  debug au push/PR, `workflow_dispatch` avec choix `debug`/`release`,
  release à la publication d'une GitHub Release, signature via secret
  `ANDROID_KEYSTORE_B64` (ou keystore de test averti), vérifications
  archive + ABIs + signature, artefact `mathedux-$MODE`, APK attaché
  à la Release par `gh release upload`.

- **Noms d'artefact généralisés** : `mathedux-debug.apk` /
  `mathedux-release.apk` (l'ancien `TestKivy.apk` n'existe plus ; le
  spec les exclut du package, avec `release.keystore`).

- **Tests** : `tests/test_phase10.py` (6 tests, **135 au total**) :
  - `test_workflow_build_android_declencheurs` : les 4 déclencheurs,
    chemins applicatifs, `inputs.mode` (choice, défaut `debug`),
    permissions `contents: write`, expression `MODE` ;
  - `test_workflow_build_android_etapes_cles` : `needs: checks`,
    Java 17, buildozer 1.6.0, les deux patchs upstream, cache SDK/NDK,
    étapes de signature (secret ou `keytool`), build `android "$MODE"`,
    vérifications (`unzip -t`, ABIs, `apksigner`/`jarsigner`),
    artefact paramétré et upload conditionné à l'événement `release` ;
  - `test_documentation_release_et_workflow` : README et
    ARCHITECTURE documentent workflow, secret et Release ;
  - `test_spec_exclut_artefacts_et_keystore` : le spec exclut les APK
    et le keystore du package ;
  - `test_versions_stables_pour_release` : `version`/`version.code`
    valides et version documentée dans le README (bump manuel avant un
    tag `v*`) ;
  - `test_dependances_de_tests_installables` : `requirements.txt`
    contient `kivy` **et `pyyaml`** (importé par les tests phase9/10) —
    corrigé après un échec réel du job `checks` en CI
    (`ModuleNotFoundError: yaml`, invisible localement et dans
    `tests.yml`, qui installe pyyaml explicitement).

- **Procédure de Release** (README §A.4) :
  `git tag v0.2.0 && git push --tags` puis `gh release create v0.2.0
  --target main` (ou l'onglet *Releases*) → le workflow build le
  release et attache l'APK ; l'utilisateur le télécharge depuis la
  Release.

- **Diagnostic CI** : le step des tests de `build-android.yml` écrit un
  résumé des `FAIL` + dernières lignes dans le *step summary* et une
  annotation unique (`::error::`, quota 10/step respecté), et dépose
  `/tmp/tests.log` en artefact en cas d'échec.

- Tests : `python3 tests/run_tests.py` → **135 tests** ; smoke local
  `timeout 15 python3 main.py` (exit 124, sans traceback).

---

## 14. Corrections d'interface Android (Phase 11)

**Contexte** : premier retour sur téléphone réel — texte parasite
« Hello World, SDLActivity », cartes du tableau de bord au texte
wrapé en colonne, icônes absentes (glyphes hors Roboto système).

**Implémenté** :

- **Texte parasite retiré** : le `main.xml` du bootstrap `_sdl_common`
  de python-for-android contenait le `TextView` « Hello World,
  SDLActivity » du template — visible au démarrage sur l'appareil. Le
  step de patch de `build-android.yml` réécrit ce layout (LinearLayout
  vide, fond `#0D1B2A`) avant le build ;
  `test_workflow_nettoie_main_xml` verrouille le comportement.

- **Cause racine du « texte vertical »** : `Carte` est un `Button`,
  qui n'est **pas un Layout** — son enfant `BoxLayout` restait à la
  taille par défaut 100 px, ne laissant que 14 px au sous-texte → un
  caractère par ligne. Fix : `size: root.size` / `pos: root.pos` sur
  l'enfant (`app/components/carte.py`).

- **Police d'icônes embarquée** : les polices système Android
  (Roboto) ne couvrent pas les pictogrammes de l'UI
  (← ★ ● ◐ ✎ △ ▤ ◎ ▸ ✓ ✕ ⌫ …). `fonts/DejaVuSans.ttf` est embarqué
  dans l'APK (`source.include_exts` contient déjà `ttf`) et appliqué
  par la règle globale `<Label>: font_name` de
  `app/components/police.py` (les kwargs du code restent prioritaires).
  Glyphes introuvables même dans DejaVu remplacés :
  `🎲`→`◆`, `⏱`→`◷`, `▸`→`›`.

- **Cartes lisibles sur téléphone** : la grille de l'accueil passe à
  **1 colonne sous `dp(400)`** de large (360 px : titres, descriptions
  et icônes sur pleine largeur), 2 colonnes au-delà.

- **Tests** — `tests/test_phase11.py` (6 tests, **141 au total**) :
  police embarquée + règle active, cmap DejaVu/Roboto couvrant tous
  les caractères non-ASCII des sources `app/`, cartes de l'accueil et
  des deux espaces visibles en 360×800 (pleine largeur, contenu qui
  tient dans la carte), aucun texte en colonne sur 9 écrans à 360,
  workflow qui nettoie `main.xml` ;
  `test_petites_et_grandes_fenetres` (phase 9) élargie à **5
  tailles** (320×568, 360×800, 412×915, 720×1280, 1280×800).

- Tests : `python3 tests/run_tests.py` → **141 tests** ; smoke local
  `timeout 15 python3 main.py` (exit 124, sans traceback).
