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
        print (test)
        print (result.stdout)
        print (result.returncode)

