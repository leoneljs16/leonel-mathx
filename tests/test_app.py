import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_WINDOW", "sdl2")

import kivy
from kivy.lang import Builder

from main import TestKivyApp, TestKivyRoot, KV


def _root():
    Builder.load_string(KV)
    return TestKivyRoot()


def test_kv_parses():
    root = _root()
    assert isinstance(root, TestKivyRoot), type(root)
    assert root.counter == 0


def test_increment_and_reset():
    root = TestKivyRoot()
    assert root.counter == 0
    root.increment()
    root.increment()
    root.increment()
    assert root.counter == 3, root.counter
    root.reset()
    assert root.counter == 0, root.counter


def test_widgets_and_texts():
    root = _root()
    labels = [w for w in root.children if w.__class__.__name__ == "Label"]
    texts = [w.text for w in labels]
    assert "Mon premier APK" in texts, texts
    assert "Développé avec Python et Kivy" in texts, texts

    buttons = [w for w in root.children if w.__class__.__name__ == "Button"]
    btexts = [w.text for w in buttons]
    assert "Cliquer ici" in btexts, btexts
    assert "Réinitialiser" in btexts, btexts


def test_button_bindings():
    root = _root()
    buttons = {w.text: w for w in root.children if w.__class__.__name__ == "Button"}
    buttons["Cliquer ici"].dispatch("on_release")
    buttons["Cliquer ici"].dispatch("on_release")
    assert root.counter == 2, root.counter
    buttons["Réinitialiser"].dispatch("on_release")
    assert root.counter == 0, root.counter


def test_app_meta():
    app = TestKivyApp()
    assert app.title == "Test Kivy"
    assert app.build() is not None


def test_kv_string_count():
    assert "root.counter" in KV
    assert KV.count("root.increment()") == 1
    assert KV.count("root.reset()") == 1


def _run_all():
    failures = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:
                failures.append((name, exc))
                print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(_run_all())
