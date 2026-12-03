# Void language reference (v1.0)

Void is a small *reactive* language. There is no `if` and no `while`. A program
**watches** values and reacts when they change. This page describes what the
interpreter does. If this page and the interpreter disagree, that is a bug in one
of them: please report it.

## 1. Running a program

- Install the `void` command once from the repository root:
pip install -e

- Then run Void from anywhere:
void (program.vd)                     run a program
void --help                           usage
void --version                        version

- Or run directly without installing:
python void_walker.py (program.vd)

| Exit code | Meaning |
|---|---|
| 0 | the program finished normally |
| 1 | a Void error (shown as `[VOID ERROR]: ...`) |
| 2 | bad command line, or an internal error in Void itself |

A program runs from top to bottom. If it contains a `watch input:` block it then
keeps reading typed lines until the input ends (Ctrl+D) or the program runs `stop`.

## 2. Source text

- Files end in `.vd`, are UTF-8 text, and use **spaces** for indentation (a tab is an error).
- A comment starts with `//` and runs to the end of the line. Inside a string, `//` is just text.
- Names use letters, digits and `_`, may not start with a digit, and are case-sensitive.
- A block (after `:` or after `->` at the end of a line) is indented deeper than its parent,
  and every line of one block uses the same indentation.

### Reserved words

These cannot be used as variable names:

`echo watch on is where and or not true false as state go stop random to in define give global append remove at from each break load`

`input` is also reserved as a variable name. `change`, `use`, `if`, `else`, `while`, `for` are **not** part of Void.

## 3. Values

| Type | Examples | Notes |
|---|---|---|
| number | `42`, `-7`, `1.5` | decimals need digits on both sides (`.5` and `5.` are errors) |
| text | `"hello"` | one line, in double quotes |
| true/false | `true`, `false` | |
| list | `[1, "a", [2]]` | items can be any value, including lists |

**Text escapes:** `\n` (new line), `\"` (a quote), `\\` (a backslash). Any other `\x` is an error.
**Interpolation:** `"Total: #(a + b)"` puts the value of an expression into text.

**How values print** (`echo`, `#(...)`):
- whole numbers as they are; decimals with up to 15 significant digits and no trailing zeros
  (`6 / 3` prints `2`, `0.1 + 0.2` prints `0.3`)
- `true` and `false` in lower case
- lists as `[1, "a", [2]]`, with text in quotes

Numbers are stored as binary floating point when they have a decimal part, so
`0.1 + 0.2 == 0.3` is `false`.

## 4. Expressions

From tightest to loosest binding:

| Level | Forms |
|---|---|
| 1 | calls `f(x)`, indexing `x[i]`, parentheses |
| 2 | `x as num`, `x as text` | `x as bool`
| 3 | unary `-x`, `random A to B` |
| 4 | `*  /  %` |
| 5 | `+  -` |
| 6 | `<  >  <=  >=  ==  !=  in  not in  is num  is not num` |
| 7 | `not` |
| 8 | `and` |
| 9 | `or` |

- `+` adds numbers or joins two texts. Mixing types is an error. `<`, `>`, `<=`, `>=` compare two numbers or two texts.
- `/` and `%` by zero are errors.
- `==` and `!=` never mix types: `1 == "1"` is `false`. Lists compare item by item.
- `and`, `or`, `not` need true/false values. `and` and `or` stop early when the answer is known.
- `a in b`: for texts, is `a` inside `b` (an empty `a` is `false`); for a list, is `a` one of its items.
- `x as num` converts text such as `" -12 "` or `"1.5"` to a number, and fails on anything else.
  `x as text` turns any value into text.
  `x as bool` turns values into bool.
- `x is num` is `true` when `x` is a number, or text that `as num` would accept.
  `x is bool` is `true` when `x` is a boolean, and `false` when it is not.
- `random A to B` gives a whole number from `A` to `B`, both included. `A` and `B` are sums, must be whole numbers, and `A` must not exceed `B`.

## 5. Statements

```
name = expression              assign
echo expression                print a line
items[2] = expression          change a list item (nested: grid[0][1] = 5)
append expression to items     add to the end of a list
remove at 1 from items         remove the item at a position (the first item is position 0)
each item in items:            repeat for every item of a list or character of a text
    echo item
each num in 1 to 10:           repeat for every item in the given range of 1 to 10, including both numbers
    echo item
break                          leave the innermost each loop
```

A bad list position is an error: `Index 5 is out of range for a list of size 1`. A list is **copied**
when stored in a variable or passed to a function, so `b = a` never shares one list between two names.

## 6. Reactions: `watch`

```
watch score:
    is >= 10 -> echo "Level up!"
```

A `watch name:` block holds **rules**. It reacts **immediately** to the variable's current value (if it has
one) and then **each time the variable is assigned**. The first rule that matches wins.

### Rule tests

| Form | Meaning |
|---|---|
| `is 5`, `is not 5` `is "x"`, `is other` | equal to a value (a bare name means that variable's value) |
| `is >= 18`, `is < other`, `is != 3` | a comparison with the watched value |
| `is in "abc"`, `is not in list` | membership |
| `is >= 13 and <= 19`, `is "y" or "Y"` | tests combined; every part is about the watched value |

`where condition` adds a condition about anything: `is "buy" where gold >= price ->`.

### Actions

After `->` come one or more actions. For several, end the line at `->` and indent each action
on its own line. Actions: `echo`, assignment, `append`, `remove`, a function call, `go`, `stop`, `give` (in functions only), `break` (in loops only).

`go`, `stop`, `give` and `break` **end their rule**: an action after one of them is an error at load time.

### When reactions run

- Assigning inside a reaction does not run watchers on the spot. Reactions run **one at a time, first in first out**,
  after the current rule finishes.
- Writing the same variable several times before its watchers run triggers them **once**, with the final value.
- A rule may change its own variable: `is > 0 ->` with `n = n - 1` counts down. After **1000** reaction steps in one go, Void stops with `Reaction loop limit exceeded!`.

## 7. Input and states

```
watch input:
    state ask:
        on.enter -> echo "Your name?"
        on.line ->
            name = line
            go greet
    state greet:
        on.enter -> echo "Hello, #(name)!"
```

- `watch input:` reads typed lines. The event is `on.line`, and the line is in the variable `line` (always text).
  An **empty line is an ordinary line**. Input ends at end of file or when `stop` runs.
- `on.line is "y" or "Y" ->` is the same `is` test syntax as above, about the typed line. `on.line ->` with no test matches every line.
- A `watch` block holds **either** plain rules **or** states, not both. The **first state** starts active, and only the active state's rules are checked.
- `go name` makes another state active (it may be the state you are already in). `on.enter` rules run when a state becomes active:
  the first state at program start, and after `go`, once the pending reactions have run. `on.enter` is only valid inside a state and takes no `is` test.
- `stop` ends the program at once: the rest of the rule and any waiting reactions do not run.

## 8. Functions

```
define sign(n):
    watch n:
        is < 0 -> give -1
        is 0 -> give 0
        is > 0 -> give 1

echo sign(-5)
```

- A function is defined at the left edge, and may be defined anywhere in the file (all definitions are registered before the program runs). Definitions cannot be nested, and a name can be defined once.
- Inside, **only** the parameters, the function's own variables, and the globals named by `global` exist.
  `global a, b` must come first in the body; it lets the function **read and write** those globals. A parameter cannot also be a global.
- `give value` returns a value and ends the function. A call used as a **value** must give one (`Function 'f' did not give a value`); a call used as a **statement** may give nothing.
- A `watch` inside a function runs **once**, like a switch, on the variable's current value. States, `on` rules and `go` are not allowed there.
- If a function writes a watched global, the watchers run after the **outermost** function call returns.
- Calls may nest up to **100** deep (`Function calls are nested too deeply`). The number of arguments must match.

## 9. Built-in functions

Always available; they cannot be redefined.

| Call | Gives |
|---|---|
| `size(x)` | the number of items in a list or characters in a text |
| `upper(t)`, `lower(t)`, `trim(t)` | the text in upper case, lower case, or without surrounding spaces |
| `split(t, sep)` | a list of texts (`sep` may not be empty) |
| `join(list, sep)` | one text; every item must be text |
| `replace(t, old, new)` | the text with every `old` replaced (`old` may not be empty) |
| `abs(n)`, `floor(n)`, `round(n)` | absolute value; rounded down; rounded to the nearest whole number (halves go up) |
| `min(a, b)`, `max(a, b)` | the smaller / larger number |
| `read_file(path)`, `read_lines(path)` | the whole file as text / as a list of lines |
| `write_file(path, text)`, `append_file(path, text)` | nothing (a statement) |
| `file_exists(path)` | `true` or `false` |

File errors are Void errors such as `Cannot read 'x.txt': file not found`.

## 10. Modules: `load`

`load "lib/util.vd"` runs another file at that point, as if its text were there. Its functions and variables join the program (there are no namespaces in v1).
The path is **relative to the file that contains the `load`**, must be plain text, and `load` may only appear at the top level. A file is loaded once; files that load each other are an error.
Errors inside a loaded file name it: `(lib/util.vd, line 3)`.

## 11. Errors

Every error looks like `[VOID ERROR]: message (line N)`. Void never ends with a Python traceback; an unexpected failure is reported as `Internal error` with exit code 2.

## 12. Design rules and known limits

- No `if`/`else`: branching is done with `watch` rules, `where`, and states.
- Interpreter only in v1. Compiling to C is planned for v2.
- Not in v1: selective loading (`from "file" load name`), namespaces, integer division (`//` is a comment), `as float`/`is float`,
  `watch` on anything but variables and `input` (timers, files, network), reading `change`-style write permissions (a function writes any global it names with `global`).
- A mistake inside a rule of a loaded file that only triggers much later may show the main file's name.
