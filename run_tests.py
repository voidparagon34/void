import os
import subprocess
import sys

tests = os.listdir("tests")
tests = sorted(tests)
for test in tests:
    if test.endswith(".vd"):
        test = "tests/" + test
        command = [sys.executable, "void_walker.py", test]
        result = subprocess.run(command, capture_output=True, text=True)
        expected_path = test.replace("vd", "out")
        with open(expected_path) as f:
            expected = f.read()
            if result.stdout.strip() == expected.strip():
                print (f"{test} PASS!")
            else:
                print (f"{test} FAIL!")

