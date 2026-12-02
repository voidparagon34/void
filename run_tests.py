#!/usr/bin/env python3
import os
import subprocess
import sys

VALID_EXTS = {".vd", ".in", ".out", ".code"}


def expected_exit_code(expected_text, code_path):
    if os.path.exists(code_path):
        with open(code_path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    non_empty_lines = [line for line in expected_text.splitlines() if line.strip() != ""]
    if non_empty_lines and non_empty_lines[-1].startswith("[VOID ERROR]"):
        return 1
    return 0


def main():
    verbose = "-v" in sys.argv
    bless = "--bless" in sys.argv

    entries = sorted(os.listdir("tests"))
    test_no = 0
    passed = 0
    failed = 0

    for entry in entries:
        full_path = os.path.join("tests", entry)
        if os.path.isdir(full_path):
            continue

        _, ext = os.path.splitext(entry)
        if ext not in VALID_EXTS:
            print(f"Warning: unexpected file in tests/: {entry}", file=sys.stderr)
            continue

        if ext != ".vd":
            continue

        test = full_path
        test_no += 1
        expected_path = test[:-3] + ".out"
        input_path = test[:-3] + ".in"
        code_path = test[:-3] + ".code"

        if os.path.exists(input_path):
            with open(input_path, "r", encoding="utf-8") as f:
                typed = f.read()
        else:
            typed = ""

        if not os.path.exists(expected_path) and not bless:
            print(f"{expected_path} is missing!")
            failed += 1
            continue

        expected = ""
        if os.path.exists(expected_path):
            with open(expected_path, "r", encoding="utf-8") as f:
                expected = f.read()

        exp_code = expected_exit_code(expected, code_path)

        command = [sys.executable, "void_walker.py", test]
        try:
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                input=typed,
                timeout=10
            )
        except subprocess.TimeoutExpired:
            print(f"{test} FAIL! (timed out after 10s)")
            failed += 1
            continue

        if "Traceback" in result.stdout:
            print(f"{test} FAIL! (Traceback in output)")
            print(result.stdout)
            failed += 1
            continue

        if result.stdout == expected and result.returncode == exp_code:
            passed += 1
            if verbose:
                print(f"{test} PASS")
        else:
            if bless:
                with open(expected_path, "w", encoding="utf-8") as f:
                    f.write(result.stdout)
                print(f"{test} BLESSED")
                passed += 1
            else:
                print(f"{test} FAIL!")
                if result.returncode != exp_code:
                    print(f"Expected exit code {exp_code}, got {result.returncode}")
                if result.stdout != expected:
                    print(f"Expected:\n{repr(expected)}")
                    print("-----")
                    print(f"Got:\n{repr(result.stdout)}")
                failed += 1

    print(f"{test_no} total tests, {passed} passed, {failed} failed")
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
