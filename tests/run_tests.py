import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _run(module):
    sys.path.insert(0, HERE)
    code = runpy.run_path(os.path.join(HERE, module), run_name="__not_main__")
    failures = []
    for name in sorted(code):
        if name.startswith("test_") and callable(code[name]):
            try:
                code[name]()
                print(f"PASS {module}:{name}")
            except Exception as exc:
                failures.append(name)
                print(f"FAIL {module}:{name}: {type(exc).__name__}: {exc}")
    sys.path.pop(0)
    return failures


def main():
    failures = []
    failures += _run("test_content.py")
    failures += _run("test_spec.py")
    failures += _run("test_math_native.py")
    failures += _run("test_app.py")
    failures += _run("test_phase3.py")
    failures += _run("test_phase4.py")
    failures += _run("test_phase5.py")
    failures += _run("test_phase6.py")
    failures += _run("test_phase7.py")
    failures += _run("test_phase8.py")
    failures += _run("test_phase9.py")
    failures += _run("test_phase10.py")
    failures += _run("test_phase11.py")
    print(f"\nTOTAL FAILURES: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
