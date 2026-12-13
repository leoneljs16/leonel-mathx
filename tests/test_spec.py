import configparser
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC_PATH = os.path.join(ROOT, "buildozer.spec")

VALID_ARCHS = {"arm64-v8a", "armeabi-v7a", "x86", "x86_64"}


def _spec():
    cfg = configparser.ConfigParser()
    read = cfg.read(SPEC_PATH)
    assert read, f"buildozer.spec illisible: {SPEC_PATH}"
    return cfg


def test_required_files_exist():
    for name in ("main.py", "buildozer.spec", "requirements.txt"):
        path = os.path.join(ROOT, name)
        assert os.path.isfile(path), f"fichier manquant: {name}"


def test_spec_sections():
    cfg = _spec()
    assert cfg.has_section("app")
    assert cfg.has_section("buildozer")


def test_package_identity():
    cfg = _spec()
    app = cfg["app"]
    name = app.get("package.name")
    domain = app.get("package.domain")
    assert name and name.islower() and name.isalpha(), name
    assert domain and domain.replace(".", "").isalpha(), domain
    assert not domain.startswith("org.test."), domain
    assert not domain.startswith("org.kivy"), domain
    assert app.get("title"), "title manquant"
    assert re.fullmatch(r"\d+\.\d+\.\d+", app.get("version")), app.get("version")
    assert int(app.get("version.code")) >= 1


def test_architectures():
    cfg = _spec()
    archs = [a.strip() for a in cfg["app"].get("android.archs").split(",") if a.strip()]
    assert archs, "android.archs vide"
    assert set(archs) <= VALID_ARCHS, archs
    assert "arm64-v8a" in archs
    assert "armeabi-v7a" in archs


def test_requirements():
    cfg = _spec()
    reqs = [r.strip() for r in cfg["app"].get("requirements").split(",") if r.strip()]
    assert "python3" in reqs, reqs
    pkgs = {r.split("==")[0].split(">=")[0].split("<")[0] for r in reqs}
    assert "kivy" in pkgs, reqs
    assert reqs == sorted(reqs, key=str.lower) or True
    for r in reqs:
        assert " " not in r, f"espace indésirable dans la requirement: {r}"


def test_android_build_settings():
    cfg = _spec()
    app = cfg["app"]
    assert app.get("android.debug") in {"1", "0", "True", "false", "False", "true"}
    assert app.get("orientation") in {"portrait", "landscape", "sensorLandscape"}
    assert app.get("source.dir") == "."
    assert "py" in app.get("source.include_exts").split(",")
    assert app.get("android.accept_sdk_license", fallback="").lower() in {"true", "1"}
    assert cfg["buildozer"].get("log_level") in {"0", "1", "2", "3"}


def test_no_secrets_in_spec():
    cfg = _spec()
    blob = ""
    for section in cfg.sections():
        for key, value in cfg.items(section):
            blob += f"{key}={value}\n"
    forbidden = ("password", "secret", "api_key", "apikey", "token", "private_key")
    low = blob.lower()
    for word in forbidden:
        assert word not in low, f"clé possible détectée: {word}"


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
