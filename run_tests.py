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
        expected_path = test.replace(".vd", ".out")
        input_path = test.replace(".vd", ".in")
        if os.path.exists(input_path):
            with open(input_path) as f:
                typed = f.read()
        else:
            typed = ""
        if not os.path.exists(expected_path):
            print (f"{expected_path} is missing!")
            failed += 1
            continue
        with open(expected_path) as f:
            expected = f.read()
        command = [sys.executable, "void_walker.py", test]
        result = subprocess.run(command, capture_output=True, text=True, input=typed)
        if result.stderr.strip() != "":
            print (f"{test} FAIL!")
            print (f"Error: {result.stderr.strip()}")
            failed += 1
            continue
        if result.stdout.strip() == expected.strip():
            print (f"{test} PASS!")
            passed += 1
        else:
            print (f"{test} FAIL!")
            print (f"Expected: {expected.strip()}")
            print ("-----")
            print (f"Got: {result.stdout.strip()}")
            failed += 1

print (f"{test_no} total tests, {passed} passed, {failed} failed")
