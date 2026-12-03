<p align="center">
  <img src="editors/vscode-void/icons/v-logo-512.png" alt="Void Logo" width="280">
</p>

<h1 align="center">Void</h1>

<p align="center">
  A small, reactive, state-driven programming language.<br>
  <strong>v1.0.0</strong>
</p>

## What Void Is (and Isn't Yet)

• Void is a small state-driven programming language with reactivity at its core. Though written in python, void has no `if/else` control or `while` loops.
  Programs in void watch variables, controls flow and actons using `is` and react to mutation in variables, events and state changes (state, on.enter, on.line, go).
• Void v1.0 is strictly a tree-walking interpreter written in Python, with a C compiler planned for v2.0 and bootstrap planned for v3.0+.

## Requirements

• Python 3.8+ (Tested on Python 3.11 and 3.14).

• Zero third-party runtime dependencies (only setuptools if installing the void CLI command).

## Installation & Run Commands

### Requirements

- Python 3.8 or newer
- setuptools for package installation
- No third-party runtime dependencies

### Install the CLI

Clone the repository and install the package once:

```bash
git clone https://github.com/voidparagon34/void.git
cd void
python3 -m pip install -e . --no-build-isolation
```

The editable install provides the `void` command. A normal wheel installation also packages all required interpreter modules.

### Run programs

```bash
void examples/calculator.vd
void --help
void --version
python3 run_tests.py -v
```

Run an example directly without installing the CLI:

```bash
./void_walker.py examples/calculator.vd
# or
python3 void_walker.py examples/calculator.vd
```

`void_walker.py` must be run from an environment where the repository's Python modules are available.

## Tutorial: 'Calculator.vd'

• Below is a small calculator written in void. See [examples/calculator.vd](examples/calculator.vd) for the full calculator file.
```text
add = "+"
sub = "-"
mul = "*"
div = "/"

watch input:
    state first:
        on.enter -> echo "Please enter the first number"
        on.line where line is num ->
            num1 = line as num
            go op
        on.line ->
            echo "Please enter a number!"
            go first
    state op:
        on.enter -> echo "Please enter the operator"
        on.line is add or sub or mul or div ->
            op = line
            go second
        on.line ->
            echo "Please enter an operator!"
            go op
    state second:
        on.enter -> echo "Please enter the second number"
        on.line where line is num and op is add ->
            line = line as num
            echo "The answer is #(num1 + line)"
            stop
        on.line where line is num and op is sub ->
            line = line as num
            echo "The answer is #(num1 - line)"
            stop
        on.line where line is num and op is mul ->
            line = line as num
            echo "The answer is #(num1 * line)"
            stop
        on.line where line is num and op is div ->
            line = line as num
            echo "The answer is #(num1 / line)"
            stop
```

## Examples Folder

• See [tests](tests) for small tested examples of void programs.

• See [examples/starship.vd](examples/starship.vd) for a void terminal game.


## Documentation & Editor Support

- See [docs/LANGUAGE.md](docs/LANGUAGE.md) for the complete language reference.

- Install the **Void (.vd) - Reactive Scripting** extension from the VS Code Extensions view or install the packaged VSIX offline:
  `code --install-extension editors/vscode-void/void-reactive-lang-1.0.0.vsix`

  The VSIX provides syntax highlighting, `.vd` file icons, language configuration, and auto-indentation.


## License

• MIT License — see [LICENSE](LICENSE)
