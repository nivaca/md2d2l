#!/usr/bin/env python3
"""Corre las pruebas de md2d2l en paralelo: cada archivo en un proceso propio,
tantos a la vez como procesadores haya, los más lentos primero."""
import concurrent.futures, os, pathlib, subprocess, sys

TESTS = pathlib.Path(__file__).resolve().parent.parent / "tests"
# test_build starts subprocesses, so it goes first
SLOW = ["test_build.py"]


def run(path):
    r = subprocess.run([sys.executable, "-m", "unittest", path.stem],
                       cwd=TESTS, capture_output=True, text=True)
    return path.name, r.returncode, r.stderr


def main():
    files = sorted(TESTS.glob("test_*.py"), key=lambda p: (p.name not in SLOW, p.name))
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 1) as ex:
        for name, code, err in ex.map(run, files):
            last = err.strip().splitlines()[-1] if err.strip() else ""
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name}: {last}")
            if code:
                bad += 1
                print(err)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
