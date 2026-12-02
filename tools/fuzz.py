#!/usr/bin/env python3
import os
import random
import subprocess
import sys
import tempfile

KEYWORDS = [
    "echo", "watch", "state", "go", "stop", "on", "is", "where",
    "random", "to", "and", "or", "in", "not", "true", "false",
    "as", "define", "give", "global", "append", "remove", "at",
    "from", "each", "break", "load", "_"
]

SYMBOLS = list("=+-*/%():<>.,[]") + ["->", ">=", "<=", "==", "!="]

NAMES = ["x", "y", "z", "item", "list_a", "enter", "foo", "bar"]

NUMBERS = ["0", "1", "2", "10", "42", "-5", "3.14", "999999", "00", "1.2.3"]

STRINGS = [
    '""', '"hello"', '"world\\n"', '"tab\\t"', '"quote\\""',
    '"unterminated', "'single'", '"{x}"', '"\\x"'
]

WHITESPACE = [
    " ", "  ", "    ", "\t", "\n", "\n\n",
    "\n    ", "\n        ", " # comment\n"
]

SNIPPETS = KEYWORDS + SYMBOLS + NAMES + NUMBERS + STRINGS + WHITESPACE


def generate_program(rng, max_tokens=70):
    count = rng.randint(1, max_tokens)
    parts = []
    for _ in range(count):
        tok = rng.choice(SNIPPETS)
        # Randomly insert a space so keywords/names sometimes merge and sometimes separate
        if rng.random() < 0.4:
            parts.append(" ")
        parts.append(tok)
    return "".join(parts)


def main():
    seed = int.from_bytes(os.urandom(8), "big")
    if len(sys.argv) > 1:
        seed = int(sys.argv[1])

    print(f"Fuzzing Void with seed: {seed}")
    rng = random.Random(seed)

    os.makedirs("tools", exist_ok=True)
    failures = 0
    iterations = 3000

    for i in range(iterations):
        code = generate_program(rng)
        with tempfile.NamedTemporaryFile("w", suffix=".vd", delete=False, encoding="utf-8") as tmp:
            tmp.write(code)
            tmp_path = tmp.name

        failed = False
        reason = ""
        try:
            res = subprocess.run(
                [sys.executable, "void_walker.py", tmp_path],
                input="",
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=5
            )
            if "Traceback" in res.stdout:
                failed = True
                reason = "Traceback in output"
            elif res.returncode not in (0, 1, 2):
                failed = True
                reason = f"Unexpected exit code {res.returncode}"
        except subprocess.TimeoutExpired:
            failed = True
            reason = "Timed out (>5s)"
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        if failed:
            failures += 1
            fail_file = f"tools/fuzz_fail_{failures}.vd"
            with open(fail_file, "w", encoding="utf-8") as f:
                f.write(code)
            print(f"[FAIL #{failures}] Iter {i}: {reason} -> saved to {fail_file}")

    print(f"Finished {iterations} runs: {failures} failures.")


if __name__ == "__main__":
    main()
