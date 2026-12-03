# Void Language Support for VS Code

Syntax highlighting, bracket/quote auto-closing, comment toggling, and `.vd` file icons for the [Void programming language](https://github.com).

## Features

- **Syntax highlighting** for Void keywords (`watch`, `state`, `on`, `is`, `where`, `go`, `define`, `give`, `each`), built-in functions, numbers, `//` line comments, and `#(...)` string interpolation.
- **Automatic `.vd` file detection** with custom file icons.
- **Smart editing**: `Ctrl+/` comment toggling, auto-closing quotes and brackets, and automatic indentation after `:` and `->`.

## Example

```void
watch input:
    state greet:
        on.enter -> echo "What is your name?"
        on.line ->
            echo "Hello, #(line)!"
            stop
```

## Requirements

To run `.vd` files, install the Void interpreter from the [Void repository](https://github.com):

```bash
git clone https://github.com.git
cd void
pip install -e . --no-build-isolation
```

## License

MIT License — see [LICENSE](LICENSE).