"""Tests Phase 10 : workflow ``build-android.yml`` debug/release et
documentation des Releases.

Critere de fin : APK telechargeable depuis une Release — la config du
workflow (declencheurs, signature, verifications, upload) et sa
documentation sont testees (le build cloud lui-meme ne tourne pas ici).
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")
os.environ.setdefault(
    "MATHX_DATA_DIR", "/tmp/mathx-p10-tests"
)

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = os.path.join(RACINE, ".github", "workflows")


def _charger(nom):
    with open(os.path.join(WORKFLOWS, nom), encoding="utf-8") as flux:
        return yaml.safe_load(flux)


def _etapes(donnees, job):
    return [s.get("name", "") for s in donnees["jobs"][job]["steps"]]


def _run_des(donnees, job, nom_etape):
    for etape in donnees["jobs"][job]["steps"]:
        if etape.get("name") == nom_etape:
            return etape.get("run", "")
    raise AssertionError(f"etape introuvable: {nom_etape}")


def test_workflow_build_android_declencheurs():
    donnees = _charger("build-android.yml")
    declencheurs = donnees[True]
    assert set(declencheurs) == {
        "push", "pull_request", "workflow_dispatch", "release"
    }, declencheurs
    for chemin in ("push", "pull_request"):
        paths = declencheurs[chemin]["paths"]
        assert "main.py" in paths and "app/**" in paths, paths
        assert "buildozer.spec" in paths and "tests/**" in paths, paths
    mode = declencheurs["workflow_dispatch"]["inputs"]["mode"]
    assert mode["type"] == "choice"
    assert mode["options"] == ["debug", "release"], mode
    assert mode["default"] == "debug"
    assert declencheurs["release"]["types"] == ["published"]
    # permission d'ecriture pour gh release upload
    assert donnees["permissions"]["contents"] == "write"
    # le mode suit l'evenement / l'input / debug par defaut
    expr = donnees["env"]["MODE"]
    assert "release" in expr and "debug" in expr, expr


def test_workflow_build_android_etapes_cles():
    donnees = _charger("build-android.yml")
    assert donnees["name"] == "Build Android APK"
    assert list(donnees["jobs"]) == ["checks", "build"]
    assert donnees["jobs"]["build"]["needs"] == "checks"

    etapes = _etapes(donnees, "build")
    for attendu in (
        "Set up Java 17",
        "Installer Buildozer",
        "Corriger le choix des build-tools (bogue upstream)",
        "Corriger les bogues upstream de python-for-android",
        "Cache SDK / NDK Android",
        "Preparer la signature (mode release)",
        "Compiler l'APK (Buildozer + python-for-android)",
        "Renommer et verifier l'APK",
        "Verifier la signature (mode release)",
        "Telecharger l'APK (artifact)",
        "Attacher l'APK a la GitHub Release",
    ):
        assert attendu in etapes, attendu

    # buildozer versionne + build en fonction du mode
    assert 'buildozer==1.6.0' in _run_des(
        donnees, "build", "Installer Buildozer"
    )
    assert 'android "$MODE"' in _run_des(
        donnees, "build", "Compiler l'APK (Buildozer + python-for-android)"
    )

    # signature : secret optionnel, sinon keystore de test auto-genere
    signature = _run_des(donnees, "build", "Preparer la signature (mode release)")
    assert "ANDROID_KEYSTORE_B64" in signature
    assert "base64 -d" in signature
    assert "keytool -genkeypair" in signature
    assert "android.keystore = release.keystore" in signature
    assert "android.debug = 0" in signature

    # verification reelle de l'APK : archive + ABIs + signature release
    verif = _run_des(donnees, "build", "Renommer et verifier l'APK")
    assert "unzip -t" in verif
    assert "arm64-v8a" in verif and "armeabi-v7a" in verif
    assert "mathedux-${MODE}.apk" in verif
    signature_apk = _run_des(
        donnees, "build", "Verifier la signature (mode release)"
    )
    assert "apksigner" in signature_apk or "jarsigner" in signature_apk

    # artefact parametre par le mode, upload sur la Release uniquement
    artefact = next(
        s for s in donnees["jobs"]["build"]["steps"]
        if s.get("uses", "").startswith("actions/upload-artifact")
        and s.get("with", {}).get("name", "").startswith("mathedux")
    )
    assert artefact["with"]["name"] == "mathedux-${{ env.MODE }}"
    assert artefact["with"]["if-no-files-found"] == "error"
    # diagnostic : log du build depose en echec
    log_build = next(
        s for s in donnees["jobs"]["build"]["steps"]
        if s.get("name") == "Telecharger le log du build (echec)"
    )
    assert log_build["if"] == "failure()"
    compile_step = next(
        s for s in donnees["jobs"]["build"]["steps"]
        if s.get("name") == "Compiler l'APK (Buildozer + python-for-android)"
    )
    assert "::error" in compile_step["run"]
    assert "GITHUB_STEP_SUMMARY" in compile_step["run"]
    upload = next(
        s for s in donnees["jobs"]["build"]["steps"]
        if s.get("name") == "Attacher l'APK a la GitHub Release"
    )
    assert upload["if"] == "github.event_name == 'release'"
    assert "gh release upload" in upload["run"]


def test_documentation_release_et_workflow():
    with open(os.path.join(RACINE, "README.md"), encoding="utf-8") as flux:
        readme = flux.read()
    assert "build-android.yml" in readme
    assert "ANDROID_KEYSTORE_B64" in readme
    assert "mathedux-debug" in readme or "mathedux-release" in readme
    assert "Release" in readme

    with open(
        os.path.join(RACINE, "docs", "ARCHITECTURE.md"), encoding="utf-8"
    ) as flux:
        archi = flux.read()
    assert "build-android.yml" in archi
    assert "ANDROID_KEYSTORE_B64" in archi
    assert "gh release" in archi


def test_spec_exclut_artefacts_et_keystore():
    with open(
        os.path.join(RACINE, "buildozer.spec"), encoding="utf-8"
    ) as flux:
        spec = flux.read()
    exclude = [
        ligne for ligne in spec.splitlines()
        if ligne.startswith("source.exclude_files")
    ][0]
    for nom in (
        "mathedux-debug.apk", "mathedux-release.apk", "release.keystore",
    ):
        assert nom in exclude, (nom, exclude)
    # le keystore ne doit jamais etre embarque dans le package
    assert "release.keystore" in spec.split("source.exclude_files")[1]


def test_versions_stables_pour_release():
    """version / version.code coherentes (bump manuel avant un tag v*)."""
    import configparser

    cfg = configparser.ConfigParser()
    cfg.read(os.path.join(RACINE, "buildozer.spec"))
    version = cfg.get("app", "version")
    code = cfg.getint("app", "version.code")
    assert version.count(".") == 2, version
    assert all(p.isdigit() for p in version.split(".")), version
    assert code >= 1 and isinstance(code, int)
    # le README doit documenter la meme version que le spec
    with open(os.path.join(RACINE, "README.md"), encoding="utf-8") as flux:
        readme = flux.read()
    assert f"v{version}" in readme or version in readme, version


def test_dependances_de_tests_installables():
    """Les modules importes par la suite (yaml) doivent figurer dans
    requirements.txt — sinon le job « checks » de build-android casse
    la ou tests.yml (pip install explicite) reussit (bug Phase 10)."""
    with open(os.path.join(RACINE, "requirements.txt"), encoding="utf-8") as flux:
        requis = [
            ligne.strip().split("==")[0].split(">=")[0].split("[")[0]
            for ligne in flux
            if ligne.strip() and not ligne.startswith("#")
        ]
    for module in ("kivy", "pyyaml"):
        assert module in requis, (module, requis)
    # coherence : les tests qui l'importent existent bien
    for testeur in ("test_phase9.py", "test_phase10.py"):
        with open(
            os.path.join(RACINE, "tests", testeur), encoding="utf-8"
        ) as flux:
            assert "import yaml" in flux.read(), testeur
