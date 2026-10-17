import os

tests = os.listdir("tests")
sorted(tests)

for test in tests:
    if test.endswith(".vd"):
        print (test)

