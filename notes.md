Non-number input at a number prompt stops the program.
is rules only take plain values.
No in or not in.
Division prints 2.0 instead of 2

15th October
calculator survives bad input
"is num" works

v0.7
---
included the stop action
is num guard works
built a simple guessing game. 

v0.8 additions
floating point digits/decimals
functions
loops
indented action, like in a case of several rules/guard leading to the same action with only the #(variable) deffering.
indented watch blocks?


FUNCTIONS FROM STATES?
Coming back. A function call remembers where it was called from and returns there. go just leaves. This needs a call stack.
Inputs. A function takes parameters. go carries nothing with it. Everything lives in global variables.
A result. A function hands a value back to whatever called it.
Private variables. A function’s variables disappear when it finishes. Void has one shared memory for everything.

v0.8 done-test: a guessing game with a random secret, and a calculator that accepts 1.5.
v0.8 items: comments, decimals, runtime errors with line numbers, the test runner fixes, and random as a built-in.
v0.9: in and not in, is with operators, and the shared-action question.
v0.10: functions, after a one-page design.
v1: a precise definition, such as the five programs it must be able to write.

v0.8
---
Decimals:
The literal rule: digits on both sides of the dot.
Floats inside, ints stay ints, and one num type to users.
The display rule: up to 15 significant digits, with trailing zeros dropped.
"1.5" is num true, "1." is num false.
Postponed: as float, is float, and integer division.
random built in

v0.9
---

Added in, not in rules
added more flexible is logic rules
added is rules for on.line events
optimized void, decreasing runtime from 3.32s to 2.88
parse_define header checks without tests yet: missing name, missing (, trailing comma, missing indent, no parameters.

A variable written several times before its watchers run triggers them once, and they see the final value. Reactions run in first-in, first-out order. A name is removed from the queue before its reactions run, so a reaction can queue itself again."

v1
*Implementation plans*
1. Lists
2. text operations
3. Files
4. modules
5. Public face

Each number done means the implementation works, and the program runs perfectly

