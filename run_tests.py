import os
import subprocess
import sys

tests = os.listdir("tests")
tests = sorted(tests)
test_no = 0
passed = 0
failed = 0
for test in tests:
    if test.endswith(".vd"):
        test = "tests/" + test
        test_no += 1
        command = [sys.executable, "void_walker.py", test]
        result = subprocess.run(command, capture_output=True, text=True)
        expected_path = test.replace("vd", "out")
        with open(expected_path) as f:
            expected = f.read()
            if result.stdout.strip() == expected.strip():
                print (f"{test} PASS!")
                passed += 1
            else:
                print (f"{test} FAIL!")
                failed += 1

print (f"{test_no} total tests, {passed} passed, {failed} failed")
