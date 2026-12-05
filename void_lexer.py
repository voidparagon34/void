#===== Void lexer =====
import sys
import os

_error_file = None

def set_error_file(label):
    global _error_file
    _error_file = label

def get_error_file():
    return _error_file

def void_error(message, line=None):
    if line is not None:
        if _error_file != None:
            suffix = f" ({_error_file}, line {line})"
        else:
            suffix = f" (line {line})"
    else:
        suffix = ""

    print(f"[VOID ERROR]: {message}{suffix}", file=sys.stderr)
    sys.exit(1)

KEYWORDS = {
    "echo": "[KEYWORD echo]",
    "watch": "[KEYWORD watch]",
    "state": "[KEYWORD state]",
    "go": "[KEYWORD go]",
    "stop": "[KEYWORD stop]",
    "on": "[KEYWORD on]",
    "is": "[KEYWORD is]",
    "where": "[KEYWORD where]",
    "random": "[KEYWORD random]",
    "to": "[KEYWORD to]",
    "and": "[KEYWORD and]",
    "or": "[KEYWORD or]",
    "in": "[KEYWORD in]",
    "not": "[KEYWORD not]",
    "true": "[KEYWORD true]",
    "false": "[KEYWORD false]",
    "as": "[KEYWORD as]",
    "define": "[KEYWORD define]",
    "give": "[KEYWORD give]",
    "global": "[KEYWORD global]",
    "append": "[KEYWORD append]",
    "remove": "[KEYWORD remove]",
    "at": "[KEYWORD at]",
    "from": "[KEYWORD from]",
    "each": "[KEYWORD each]",
    "break": "[KEYWORD break]",
    "load": "[KEYWORD load]"
}

DIGITS = "0123456789"
LETTERS_AND_DIGITS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
SINGLE_SYMBOLS = "=+-*/%():<>.,[]{}"
DOUBLE_SYMBOLS = ["->", ">=", "<=", "==", "!="]


def classify_token(word, tokens, line):
    if word == "":
        return
    if word in KEYWORDS:
        tokens.append(KEYWORDS[word])
    elif word[0] in DIGITS:
        if not word.replace(".", "", 1).isdigit():
            void_error(f"Invalid number '{word}' (names cannot start with a digit)", line)
        tokens.append(f"[NUMBER {word}]")
    else:
        tokens.append(f"[NAME {word}]")


def run_lexer(source_text, first_line=1):
    word = ""
    tokens = []
    in_string = False
    line_counter = first_line
    space_counter = 0
    start_of_line = True
    idx = 0

    while idx < len(source_text):
        i = source_text[idx]

        # 0. Ignore carriage returns (Windows line endings)
        if i == "\r":
            idx += 1
            continue

        # 1. Newline Handling
        if i == "\n":
            if in_string:
                void_error("Unterminated string (a string cannot continue on the next line)", line_counter)
            classify_token(word, tokens, line_counter)
            word = ""
            tokens.append("[LINE_BREAK]")
            line_counter += 1
            start_of_line = True
            space_counter = 0
            idx += 1
            continue

        # 1.5. Comment Handling
        two = source_text[idx:idx + 2]
        if two == "//":
            if in_string == False:
                while idx < len(source_text) and source_text[idx] != "\n":
                    idx += 1
                continue

        # 2. Indentation Handling
        if start_of_line:
            if i == " ":
                space_counter += 1
                idx += 1
                continue
            if i == "\t":
                void_error("Tabs are not allowed, indent with spaces", line_counter)
            if space_counter > 0:
                tokens.append(f"[INDENT {space_counter}]")
                space_counter = 0
            start_of_line = False

        # 3. String Literal Handling
        if in_string:
            if i == "\\":
                if idx + 1 >= len(source_text) or source_text[idx + 1] == "\n":
                    void_error("Unterminated string", line_counter)
                nxt = source_text[idx + 1]
                if nxt == "n":
                    word = word + "\n"
                elif nxt == '"':
                    word = word + '"'
                elif nxt == "\\":
                    word = word + "\\"
                else:
                    void_error(f"Unknown escape '\\{nxt}' in string", line_counter)
                idx += 2
                continue
            if i == '"':
                tokens.append(f"[STRING {word}]")
                word = ""
                in_string = False
            else:
                word = word + i
            idx += 1
            continue

        # 4. Symbol & Keyword Handling
        if i == '"':
            classify_token(word, tokens, line_counter)
            word = ""
            in_string = True
            idx += 1
            continue

        if i == " ":
            classify_token(word, tokens, line_counter)
            word = ""
            idx += 1
            continue

        two = source_text[idx:idx + 2]
        if two in DOUBLE_SYMBOLS:
            classify_token(word, tokens, line_counter)
            word = ""
            tokens.append(f"[SYMBOL {two}]")
            idx += 2
            continue

        if i == "." and word.isdigit() and (idx + 1 < len(source_text) and source_text[idx + 1] in DIGITS):
            word = word + i
            idx += 1
            continue

        if i in SINGLE_SYMBOLS:
            classify_token(word, tokens, line_counter)
            word = ""
            tokens.append(f"[SYMBOL {i}]")
            idx += 1
            continue

        if i in LETTERS_AND_DIGITS:
            word = word + i
            idx += 1
            continue

        if i == "!":
            void_error("Illegal character '!' (did you mean '!='?)", line_counter)
        void_error(f"Illegal character '{i}'", line_counter)

    if in_string:
        void_error("Unterminated string", line_counter)

    classify_token(word, tokens, line_counter)
    return tokens


