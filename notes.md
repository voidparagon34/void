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
