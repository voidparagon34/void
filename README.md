![tests](https://github.com/voidparagon34/void/actions/workflows/tests.yml/badge.svg)
<p align="center">
  <img src="editors/vscode-void/icons/v-logo-512.png" alt="Void Logo" width="280">
</p>

<h1 align="center">Void</h1>

<p align="center">
  A small, reactive, state-driven programming language.<br>
  <strong>v1.1.0</strong>
</p>

## What Void Is (and Isn't Yet)

• Void is a small state-driven programming language with reactivity at its core. Though written in python, void has no `if/else` control or `while` loops.
  Programs in void watch variables, controls flow and actons using `is` and react to mutation in variables, events and state changes (state, on.enter, on.line, go).
• Void v1.0 is strictly a tree-walking interpreter written in Python, with a C compiler planned for v2.0 and bootstrap planned for v3.0+.

## Why Void?

• Modern technology is divided across numerous programming languages, frameworks, platforms and development environments. Hardware, software, artificial intelligence, automation and emerging technologies often require different tools and specialised systems to communicate and operate together.

• Void was conceived with a different vision: a unified programming language capable of becoming a common foundation for the technologies we build.

• Rather than treating every technological domain as an isolated environment, Void aims to provide a consistent programming model through which systems can observe, respond, communicate and evolve together.

• At its core, Void is reactive and state-driven. Programs watch variables, respond to events, evaluate conditions and transition between states. Instead of relying on conventional "if/else" branching and "while" loops, Void approaches control flow through reactions to changes and events.

• This philosophy extends beyond ordinary software development.

• Void's long-term vision is to become a foundation for:

- Artificial Intelligence: systems that respond dynamically to events, changing information and evolving conditions.

- Reactive Systems: software and automation that adapt their behaviour as their environment or internal state changes.

- Hardware and Embedded Systems: a consistent programming model for devices, components and interconnected hardware.

- Cross-Platform Development: reducing the fragmentation between technologies through a shared language and execution model.

- Brain–Computer Interfaces and Neural Technology: future systems that interpret neural signals and translate them into interactions with external devices.

- Emerging Technologies: new forms of computing and interaction that may not yet have established programming conventions.

• The ultimate ambition is not simply to create another programming language. It is to reduce the boundaries between technological domains and provide a common foundation upon which they can interact.

• One language. One reactive foundation. An interconnected technological ecosystem.

• Void is still in its early stages. Version 1.0 is a Python-based tree-walking interpreter. Future development aims to introduce native compilation through C in v2.0, followed by bootstrapping in v3.0 and beyond.

• These are long-term goals, not existing v1.0 capabilities. The project will evolve towards this vision incrementally.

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

## Contributing to Void

Void is an evolving open-source project, and contributions from developers, researchers and enthusiasts are welcome.

Whether you're interested in improving the interpreter, refining the language design, expanding its documentation, creating examples or exploring new applications, your contributions can help shape the future of Void.

- Ways to Contribute

Contributions may include:

- Bug Reports: Identify unexpected behaviour, interpreter errors or inconsistencies between the documentation and implementation.

- Language Design: Suggest improvements to Void's syntax, semantics, features and overall architecture.

- Interpreter Development: Improve the lexer, parser, interpreter, runtime or other components.

- Documentation: Correct errors, clarify explanations and expand the language reference.

- Examples and Projects: Create useful Void programs that demonstrate its capabilities.

- Editor Support: Improve syntax highlighting, file icons, indentation and development tools.

- Testing: Add test cases, identify edge cases and help improve reliability.

• How to Contribute

1. Explore the repository and familiarise yourself with the language reference.

2. Check existing issues to see whether your proposed contribution has already been discussed.

3. For bugs, suggestions or significant language changes, open a GitHub Issue to explain your proposal before beginning substantial work.

4. For code or documentation contributions, fork the repository and create a separate branch for your changes.

5. Make your changes and run the existing test suite.

6. Submit a Pull Request describing what you changed, why you changed it and any relevant tests.

• All contributions are subject to review before being incorporated into the project.

- Before Proposing Major Changes

• Void has an evolving design philosophy centred on reactive, state-driven programming.

• Proposals involving new syntax, language semantics, control flow or major architectural changes should explain their intended behaviour and how they fit into Void's existing design.

• Please discuss significant changes before implementing them. This helps maintain consistency and avoids unnecessary work.

- A Note to Contributors

Void is an ambitious project, and its development will take time.

You don't need to contribute something enormous to make a difference. A useful bug report, a well-written example, a documentation correction or a thoughtful design discussion can all help move the project forward.

Thank you for taking an interest in Void and helping shape what it can become.

## License

• MIT License — see [LICENSE](LICENSE)
