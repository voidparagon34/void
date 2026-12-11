import token

from void_lexer import KEYWORDS, run_lexer, void_error

#===== Void Parser =====
tokens = []
pos = 0
in_function = False
tree = []
interp_line = None   # line number of the string we are inside while parsing a #( ) hole
ENDERS = {"GoStatement": "go", "StopStatement": "stop", "GiveStatement": "give", "BreakStatement": "break"}
loop_depth = 0
COMPARISON_OPS = ["[SYMBOL >]", "[SYMBOL <]", "[SYMBOL >=]", "[SYMBOL <=]",
                  "[SYMBOL ==]", "[SYMBOL !=]"]
RESERVED_NAMES = ["input", "_"]


def peek(offset=0):
    index = pos + offset
    if index < len(tokens):
        return tokens[index]
    return "[END]"

def describe(token):
    if token == "[END]":
        return "the end of the file"
    if token == "[LINE_BREAK]":
        return "the end of the line"
    if token.startswith("[INDENT"):
        return "indentation"
    if token.startswith("[KEYWORD "):
        return f"keyword '{token[9:-1]}'"
    if token.startswith("[SYMBOL "):
        return f"'{token[8:-1]}'"
    if token.startswith("[STRING "):
        return "a string"
    if token.startswith("[NUMBER "):
        return f"number {token[8:-1]}"
    if token.startswith("[NAME "):
        return f"name '{token[6:-1]}'"
    return token


def current_line():
    if interp_line is not None:
        return interp_line
    return tokens[:pos].count("[LINE_BREAK]") + 1


def parse_error(message):
    if interp_line is not None:
        message += " (inside '#( )' in a string)"
    void_error(message, current_line())


def get_value(token):
    if token.startswith("[STRING"): return token[8:-1]
    if token.startswith("[NUMBER"): return token[8:-1]
    if token.startswith("[SYMBOL"): return token[8:-1]
    if token.startswith("[NAME"):   return token[6:-1]
    return token


def parse_code_as_node(expr_text):
    global tokens, pos, interp_line

    saved_tokens = tokens
    saved_pos = pos
    saved_interp = interp_line
    line = current_line()

    interp_line = line
    tokens = run_lexer(expr_text.strip(), line)
    pos = 0
    if len(tokens) == 0:
        parse_error("Empty '#( )' in a string")
    node = parse_expression()
    if pos < len(tokens):
        parse_error(f"Unexpected {describe(peek())}")

    tokens = saved_tokens
    pos = saved_pos
    interp_line = saved_interp
    return node


def end_of_statement():
    token = peek()
    if token != "[LINE_BREAK]" and token != "[END]":
        parse_error(f"Unexpected {describe(token)} after a complete statement")


def parse(token_list):
    global tokens, pos, tree
    tokens = token_list
    pos = 0
    tree = []
    while pos < len(tokens):
        token = tokens[pos]
        if token == "[LINE_BREAK]":
            pos += 1
        elif token.startswith("[INDENT"):
            parse_error("Unexpected indentation (only the rules inside a watch block are indented)")
        else:
            tree.append(parse_statement())
    return tree

def parse_load():
    global pos, in_function
    if in_function or loop_depth > 0:
        parse_error("'load' can only be used at the top level")
    line = current_line()
    pos += 1
    if not peek().startswith("[STRING "):
        parse_error("Expected a text path after 'load'")
    path = get_value(peek())
    if "#(" in path:
        parse_error("The path after 'load' must be plain text")
    else:
        pos += 1
        end_of_statement()
        return {"type": "LoadStatement", "path": path, "line": line}

def parse_define():
    global pos, loop_depth
    global in_function
    line = current_line()
    pos += 1
    if not peek().startswith("[NAME "):
        parse_error(f"Expected a function name after 'define', found {describe(peek())}")
    name = get_value(peek())
    pos += 1
    if not peek() == "[SYMBOL (]":
        parse_error(f"Missing parenthesis opening after function {name}")
    pos += 1
    parameters = []
    if not peek() == "[SYMBOL )]":
        while True:
            if peek().startswith("[NAME "):
                if not get_value(peek()) in parameters:
                    parameters.append(get_value(peek()))
                    pos += 1
                else:
                    parse_error(f"Parameter {get_value(peek())} has been used twice")
            else:
                parse_error("Only names are allowed within definition parenthesis")
            if peek() == "[SYMBOL ,]":
                pos += 1
                if peek() == "[SYMBOL )]":
                    parse_error("Expected a function parameter after comma")
            else:
                break
    if not peek() == "[SYMBOL )]":
        parse_error("Missing parenthesis closing after function parameters")
    pos += 1
    if not peek() == "[SYMBOL :]":
        parse_error("Missing colon after function parameters")
    pos += 1
    if not peek() == "[LINE_BREAK]":
        parse_error("Missing line break after function definition")
    pos += 1
    while peek() == "[LINE_BREAK]":
        pos += 1
    if not peek().startswith("[INDENT"):
        parse_error("Expected an indent under the function definition")
    indent = int(peek()[8:-1])
    body = []
    in_function = True
    saved_loop_depth = loop_depth
    loop_depth = 0
    seen_other = False
    global_names = []
    while True:
        if int(peek()[8:-1]) != indent:
            parse_error("Inconsistent indentation under the function definition")
        pos += 1
        if peek() == KEYWORDS["define"]:
            parse_error("Functions cannot be defined inside functions")
        elif peek() == KEYWORDS["state"]:
            parse_error("States are not allowed inside a function")
        elif peek() == KEYWORDS["go"]:
            parse_error("'go' is not allowed inside a function")
        body.append(parse_statement())
        statement = body[-1]
        if statement["type"] == "GlobalDecl":
            if seen_other:
                parse_error("'global' must come first in a function")
            global_names.extend(statement["names"])
        else:
            seen_other = True
        j = pos
        while j < len(tokens) and tokens[j] == "[LINE_BREAK]":
            j += 1
        if j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) == indent:
            pos = j
            check_unreachable(body[-1])
        elif j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) > indent:
            pos = j
            parse_error("Inconsistent indentation under the function definition")
        else:
            break
    in_function = False
    loop_depth = saved_loop_depth
    return {"type": "FunctionDef", "name": name, "params": parameters, "body": body, "globals": global_names, "line": line}

def parse_global():
    global pos
    line = current_line()
    pos += 1
    names = []
    while True:
        if not peek().startswith("[NAME "):
            parse_error("Expected a name after 'global'")
        name = get_value(peek())
        names.append(name)
        pos += 1
        if peek() == "[SYMBOL ,]":
            pos += 1
            if get_value(peek()) in names:
                parse_error(f"Global variable {get_value(peek())} has been declared twice")
        else:
            break
    end_of_statement()
    return {"type": "GlobalDecl", "names": names, "line": line}


def parse_statement():
    global pos, loop_depth
    token = peek()

    # name = value
    if peek(1) == "[SYMBOL =]":
        if token.startswith("[KEYWORD "):
            parse_error(f"'{token[9:-1]}' is a reserved keyword and cannot be used as a variable name")
        if not token.startswith("[NAME "):
            parse_error(f"Cannot assign to {describe(token)}, expected a variable name")
        name = get_value(token)
        if name in RESERVED_NAMES:
            parse_error(f"'{name}' is reserved and cannot be used as a variable name")
        pos += 2
        value = parse_expression()
        end_of_statement()
        return {"type": "AssignStatement", "name": name, "value": value}

    if token == KEYWORDS["echo"]:
        pos += 1
        value = parse_expression()
        end_of_statement()
        return {"type": "EchoStatement", "value": value}

    if token == KEYWORDS["give"]:
        line = current_line()
        pos += 1
        value = parse_expression()
        end_of_statement()
        if in_function == False:
            parse_error("'give' can only be used inside a function")
        return {"type": "GiveStatement", "value": value, "line": line}

    if token == KEYWORDS["global"] and in_function == False:
        parse_error("'global' can only be used inside a function")
    else:
        if token == KEYWORDS["global"]:
            return parse_global()
        
    if token == KEYWORDS["watch"]:
        return parse_watch_block()

    if token == KEYWORDS["define"]:
        return parse_define()

    if token == KEYWORDS["append"]:
        return parse_append_statement()
    
    if token == KEYWORDS["remove"]:
        return parse_remove_statement()

    if token == KEYWORDS["load"]:
        return parse_load()

    if token == KEYWORDS["each"]:
        line = current_line()
        pos += 1
        if not peek().startswith("[NAME "):
            parse_error("Expected a name after 'each'")
        name = get_value(peek())
        pos += 1
        if peek() != KEYWORDS["in"]:
            parse_error("Expected 'in' after name")
        pos += 1
        expr = parse_expression()
        if peek() == KEYWORDS["to"]:
            pos += 1
            end_expr = parse_expression()
            expr = {"type": "RangeNode", "start": expr, "end": end_expr, "line": line}
        if peek() != "[SYMBOL :]":
            parse_error("Missing colon after each loop")
        pos += 1
        if peek() != "[LINE_BREAK]":
            parse_error("Missing line break after each loop")
        pos += 1
        while peek() == "[LINE_BREAK]":
            pos += 1
        if not peek().startswith("[INDENT"):
            parse_error("Expected an indent under the each loop")
        indent = int(peek()[8:-1])
        body = []
        loop_depth += 1
        while True:
            if int(peek()[8:-1]) != indent:
                parse_error("Inconsistent indentation under the each loop")
            pos += 1
            if peek() == KEYWORDS["define"]:
                parse_error("Functions cannot be defined inside each loops")
            elif peek() == KEYWORDS["state"]:
                parse_error("States are not allowed inside an each loop")
            elif peek() == KEYWORDS["go"]:
                parse_action()
            body.append(parse_statement())
            j = pos
            while j < len(tokens) and tokens[j] == "[LINE_BREAK]":
                j += 1
            if j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) == indent:
                pos = j
                check_unreachable(body[-1])
            elif j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) > indent:
                pos = j
                parse_error("Inconsistent indentation under the each loop")
            else:
                break
        loop_depth -= 1
        return {"type": "EachStatement", "var": name, "list": expr, "body": body, "line": line}

    if token == KEYWORDS["break"]:
        line = current_line()
        pos += 1
        end_of_statement()
        if loop_depth == 0:
            parse_error("'break' can only be used inside a loop")
        return {"type": "BreakStatement", "line": line}

    value = parse_expression()
    if peek() == "[SYMBOL =]" and value["type"] == "IndexNode":
        line = current_line()
        pos += 1
        right = parse_expression()
        curr = value
        while curr["type"] == "IndexNode":
            curr = curr["target"]
        if curr["type"] != "NAME":
            parse_error("Can only assign into a list variable", line)
        end_of_statement()
        return {"type": "IndexAssign", "target": value, "value": right, "line": line}

    end_of_statement()
    return value

def parse_watch_block():
    global pos
    line = current_line()
    pos += 1  # skip 'watch'

    target_token = peek()
    if not target_token.startswith("[NAME "):
        parse_error(f"Expected a name after 'watch', found {describe(target_token)}")
    target = get_value(target_token)
    pos += 1

    if peek() != "[SYMBOL :]":
        parse_error(f"Expected ':' after 'watch {target}', found {describe(peek())}")
    pos += 1

    if peek() != "[LINE_BREAK]":
        parse_error(f"Expected a new line after 'watch {target}:', found {describe(peek())}")
    while peek() == "[LINE_BREAK]":
        pos += 1

    if not peek().startswith("[INDENT"):
        parse_error(f"Expected indented rules under 'watch {target}:'")
    indent = int(peek()[8:-1])

    cases = []
    states = []
    while True:
        if int(peek()[8:-1]) != indent:
            parse_error("Inconsistent indentation inside the watch block")
        pos += 1
        if peek() == KEYWORDS["state"]:
            if cases != []:
                parse_error("A watch block can either hold plain rules or state blocks, but not both")
            if get_value(peek(1)) in [state["name"] for state in states]:
                parse_error(f"State name '{get_value(peek(1))}' is already defined in this watch block")
            states.append(parse_state(indent))
        else:
            if states != []:
                parse_error("A watch block can either hold plain rules or state blocks, but not both")
            cases.append(parse_case(indent))

        # skip blank lines, then continue only if another indented rule at this level follows
        j = pos
        while j < len(tokens) and tokens[j] == "[LINE_BREAK]":
            j += 1
        pos = j
        if not peek().startswith("[INDENT") or int(peek()[8:-1]) < indent:
            break

    return {"type": "WatchBlock", "target": target, "cases": cases, "states": states, "line": line}


def parse_pattern():
    global pos
    token = peek()
    if token.startswith("[STRING ") or token.startswith("[NUMBER ") or token.startswith("[NAME "):
        value = get_value(token)
    elif token == KEYWORDS["true"] or token == KEYWORDS["false"]:
        value = token[9:-1]
    else:
        parse_error(f"Expected a value after 'is', found {describe(token)}")
    pos += 1
    return value


def parse_event_name():
    global pos
    if peek() == "[SYMBOL .]":
        pos += 1
    if not peek().startswith("[NAME "):
        parse_error(f"Expected an event name after 'on', found {describe(peek())}")
    parts = [get_value(peek())]
    pos += 1
    while peek() == "[SYMBOL .]":
        pos += 1
        if not peek().startswith("[NAME "):
            parse_error(f"Expected a name after '.', found {describe(peek())}")
        parts.append(get_value(peek()))
        pos += 1
    return ".".join(parts)

def parse_append_statement():
    global pos
    line = current_line()
    pos += 1
    value = parse_expression()
    if peek() != KEYWORDS["to"]:
        parse_error(f"Expected 'to' after 'append {describe(value)}', found {describe(peek())}")
    pos += 1
    if not peek().startswith("[NAME "):
        parse_error(f"Expected a list name after 'to', found {describe(peek())}")
    name = get_value(peek())
    pos += 1
    end_of_statement()
    return {"type": "AppendStatement", "value": value, "name": name, "line": line}

def parse_remove_statement():
    global pos
    line = current_line()
    pos += 1
    if peek() != KEYWORDS["at"]:
        parse_error(f"Expected 'at' after 'remove', found {describe(peek())}")
    pos += 1
    index = parse_expression()
    if peek() != KEYWORDS["from"]:
        parse_error(f"Expected 'from' after the index, found {describe(peek())}")
    pos += 1
    if not peek().startswith("[NAME "):
        parse_error(f"Expected a list name after 'from', found {describe(peek())}")
    name = get_value(peek())
    pos += 1
    end_of_statement()
    return {"type": "RemoveStatement", "index": index, "name": name, "line": line}

def parse_action(multiline=False):
    global pos
    if peek() == KEYWORDS["go"]:
        pos += 1
        if not peek().startswith("[NAME "):
            parse_error(f"Expected a state name after 'go', found {describe(peek())}")
        name = get_value(peek())
        pos += 1
        end_of_statement()
        return {"type": "GoStatement", "target": name}
    if peek() == KEYWORDS["stop"]:
        pos += 1
        end_of_statement()
        return {"type": "StopStatement"}
    if peek() == KEYWORDS["give"]:
        return parse_statement()
    if peek() == KEYWORDS["echo"] or (peek().startswith("[NAME ") and peek(1) == "[SYMBOL =]"):
        return parse_statement()
    if peek() == KEYWORDS["append"]:
        return parse_append_statement()
    if peek() == KEYWORDS["remove"]:
        return parse_remove_statement()
    if peek().startswith("[NAME ") and peek(1) == "[SYMBOL (]":
        return parse_expression()
    if peek().startswith("[NAME ") and peek(1) == "[SYMBOL []":
        return parse_statement()
    if peek() == KEYWORDS["each"] or peek() == KEYWORDS["watch"]:
        if not multiline:
            parse_error("'each' and 'watch' after '->' must be on an indented newline")
        if multiline:
            if peek() == KEYWORDS["each"]:
                return parse_statement()
            if peek() == KEYWORDS["watch"]:
                return parse_watch_block()
    if peek() == KEYWORDS["break"]:
        return parse_statement()

    parse_error(f"Only 'echo', 'watch', 'stop', 'go', 'break', 'give', 'echo', assignment and function calls can follow '->' for now, found {describe(peek())}")

def parse_state(block_indent):
    global pos
    line = current_line()
    cases = []
    pos += 1
    if not peek().startswith("[NAME "):
        parse_error(f"Expected a name after 'state', found {describe(peek())}")
    name = get_value(peek())
    pos += 1
    if peek() != "[SYMBOL :]":
        parse_error(f"Expected ':' after 'state {name}', found {describe(peek())}")
    pos += 1
    if peek() != "[LINE_BREAK]":
        parse_error(f"Expected a line break after 'state {name}:', found {describe(peek())}")
    while peek() == "[LINE_BREAK]":
        pos += 1
    if not peek().startswith("[INDENT"):
        parse_error(f"Expected indented rules under 'state {name}:'")
    indent = int(peek()[8:-1])
    if indent <= block_indent:
        parse_error(f"Expected indented rules under 'state {name}:'")
    while True:
        if int(peek()[8:-1]) != indent:
            parse_error("Inconsistent indentation inside the state block")
        pos += 1
        cases.append(parse_case(indent))
        j = pos
        while j < len(tokens) and tokens[j] == "[LINE_BREAK]":
            j += 1
        if j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) == indent:
            pos = j
        elif j < len(tokens) and tokens[j].startswith("[INDENT") and int(tokens[j][8:-1]) > indent:
            pos = j
            parse_error("Inconsistent indentation inside the state block")
        else:
            break
    return {"type": "State", "name": name, "cases": cases, "line": line}

def parse_is_test():
    global pos
    line = current_line()
    if peek() == KEYWORDS["in"]:
        pos += 1
        right = parse_sum()
        negated = False
        return {"type": "InTest", "left": {"type": "SUBJECT", "line": line}, "right": right, "negated": negated, "line": line}
    elif peek() == KEYWORDS["not"] and peek(1) == KEYWORDS["in"]:
        pos += 2
        right = parse_sum()
        negated = True
        return {"type": "InTest", "left": {"type": "SUBJECT", "line": line}, "right": right, "negated": negated, "line": line}
    elif peek() in COMPARISON_OPS:
        value = get_value(peek())
        pos += 1
        right = parse_sum()
        return {"type": "MathNode", "left": {"type": "SUBJECT", "line": line}, "operator": value, "right": right, "line": line}
    elif peek() == "[NAME _]":
        pos += 1
        return {"type": "BOOL", "Value": True}
    else:
        right = parse_sum()
        return {"type": "MathNode", "left": {"type": "SUBJECT", "line": line}, "operator": "==", "right": right, "line": line}

def parse_is_and():
    global pos
    left = parse_is_test()
    while peek() == KEYWORDS["and"]:
        line = current_line()
        pos += 1
        right = parse_is_test()
        left = {"type": "LogicNode", "left": left, "operator": "and", "right": right, "line": line}
    return left

def parse_is_or():
    global pos
    left = parse_is_and()
    while peek() == KEYWORDS["or"]:
        line = current_line()
        pos += 1
        right = parse_is_and()
        left = {"type": "LogicNode", "left": left, "operator": "or", "right": right, "line": line}
    return left

def check_unreachable(previous):
    kind = previous["type"] 
    if kind in ENDERS:
        parse_error(f"Unreachable action after '{ENDERS[kind]}'")

def parse_case(rule_indent):
    global pos
    line = current_line()
    token = peek()
    guard = None
    is_test = None

    if token == KEYWORDS["is"]:
        pattern_type = "is"
        pos += 1
        pattern = parse_is_or()
    elif token == KEYWORDS["on"]:
        pattern_type = "on"
        pos += 1
        pattern = parse_event_name()
        if peek() == KEYWORDS["is"]:
            pos += 1
            is_test = parse_is_or()
    else:
        parse_error(f"Expected 'is' or 'on' at the start of a rule, found {describe(token)}")

    if peek() == KEYWORDS["where"]:
        pos += 1
        guard = parse_expression()

    if peek() != "[SYMBOL ->]":
        parse_error(f"Expected '->' in the rule, found {describe(peek())}")
    pos += 1
    actions = []
    multiline = False

    while peek() == "[LINE_BREAK]":
        multiline = True
        pos += 1

    if multiline:
        if peek().startswith("[INDENT") and int(peek()[8:-1]) > rule_indent:
            action_indent = int(peek()[8:-1])
            while True:
                pos += 1
                actions.append(parse_action(True))
                j = pos
                while j < len(tokens) and tokens[j] == "[LINE_BREAK]":
                    j += 1
                if j < len(tokens) and tokens[j].startswith("[INDENT"):
                    ind = int(tokens[j][8:-1])
                    if ind == action_indent:
                        pos = j
                        check_unreachable(actions[-1])
                    elif ind > rule_indent:
                        pos = j
                        parse_error("Inconsistent indentation in rule actions!")
                    else:
                        break
                else:
                    break
        else:
            parse_error("Actions must be indented under '->'")
    else:
        action = parse_action()
        actions.append(action)

    return {"type": "Case", "pattern_type": pattern_type, "pattern": pattern,
            "guard": guard, "actions": actions, "line": line, "is_test": is_test}


def dissect_string(text):
    parts = []
    buf = ""
    i = 0
    while i < len(text):
        if text[i:i + 2] == "#(":
            if buf != "":
                parts.append(buf)
                buf = ""
            i += 2
            depth = 1
            expr_text = ""
            while i < len(text):
                if text[i] == "(":
                    depth += 1
                elif text[i] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                expr_text += text[i]
                i += 1
            if depth != 0:
                parse_error("Unclosed interpolation hole '#('")
            i += 1
            parts.append(parse_code_as_node(expr_text))
        else:
            buf += text[i]
            i += 1

    if buf != "":
        parts.append(buf)
    return parts


# Precedence, loosest to tightest:
#   or  <  and  <  not  <  comparisons  <  + -  <  * / %  <  unary -  <  values
def parse_expression():
    return parse_or()


def parse_or():
    global pos
    left = parse_and()
    while peek() == KEYWORDS["or"]:
        line = current_line()
        pos += 1
        right = parse_and()
        left = {"type": "LogicNode", "left": left, "operator": "or", "right": right, "line": line}
    return left


def parse_and():
    global pos
    left = parse_not()
    while peek() == KEYWORDS["and"]:
        line = current_line()
        pos += 1
        right = parse_not()
        left = {"type": "LogicNode", "left": left, "operator": "and", "right": right, "line": line}
    return left


def parse_not():
    global pos
    if peek() == KEYWORDS["not"]:
        line = current_line()
        pos += 1
        return {"type": "NotNode", "operand": parse_not(), "line": line}
    return parse_comparison()


def parse_comparison():
    global pos
    left = parse_sum()
    if peek() == KEYWORDS["is"]:
        line = current_line()
        pos += 1
        negated = False
        if peek() == KEYWORDS["not"]:
            negated = True
            pos += 1
        if peek() in ["[NAME num]", "[NAME num]", "[NAME text]", "[NAME bool]", "[NAME list]", "[NAME string]"] and peek(1) not in ["[SYMBOL (]", "[SYMBOL []"]:
            target = get_value(peek())
            if target == "string":
                target = "text"
            pos += 1
            return {"type": "TypeTest", "value": left, "target": target, "negated": negated, "line": line}
        else:
            right = parse_sum()
            op = "!=" if negated is True else "=="
            return {"type": "MathNode", "left": left, "operator": op, "right": right, "line": line}
            #parse_error(f"Expected a type name after 'is', found {describe(peek())}")
    line = current_line()
    negated = False
    if peek() == KEYWORDS["in"]:
        pos += 1
        right = parse_sum()
        return {"type": "InTest", "left": left, "right": right, "negated": negated, "line": line}
    elif peek() == KEYWORDS["not"] and peek(1) == KEYWORDS["in"]:
        negated = True
        pos += 2
        right = parse_sum()
        return {"type": "InTest", "left": left, "right": right, "negated": negated, "line": line}
    while peek() in COMPARISON_OPS:
        op = get_value(peek())
        line = current_line()
        pos += 1
        right = parse_sum()
        left = {"type": "MathNode", "left": left, "operator": op, "right": right, "line": line}
    return left


def parse_sum():
    global pos
    left = parse_term()
    while peek() == "[SYMBOL +]" or peek() == "[SYMBOL -]":
        op = get_value(peek())
        line = current_line()
        pos += 1
        right = parse_term()
        left = {"type": "MathNode", "left": left, "operator": op, "right": right, "line": line}
    return left


def parse_term():
    global pos
    left = parse_unary()
    while peek() in ["[SYMBOL *]", "[SYMBOL /]", "[SYMBOL %]"]:
        op = get_value(peek())
        line = current_line()
        pos += 1
        right = parse_unary()
        left = {"type": "MathNode", "left": left, "operator": op, "right": right, "line": line}
    return left

def parse_unary():
    global pos
    if peek() == "[SYMBOL -]":
        line = current_line()
        pos += 1
        return {"type": "NegNode", "operand": parse_unary(), "line": line}
    if peek() == KEYWORDS["random"]:
        return parse_random()
    return parse_cast()

def parse_random():
    global pos
    line = current_line()
    pos += 1
    low = parse_sum()
    if peek() == KEYWORDS["to"]:
        pos += 1
        high = parse_sum()
    else:
        parse_error(f"Expected 'to' after the low end of 'random', found {describe(peek())}") 
        pos += 1
    return {"type": "RandomNode", "low": low, "high": high, "line": line}

def parse_cast():
    global pos
    val = parse_factor()
    line = current_line()
    while peek() == KEYWORDS["as"]:
        pos += 1
        if peek() == ("[NAME num]") or peek() == ("[NAME text]") or peek() == ("[NAME bool]"):
            target = get_value(peek())
            pos += 1
            val = {"type": "CastNode", "value": val, "target": target, "line": line}
        else:
            parse_error(f"Expected 'num', 'text' or 'bool' after 'as' but found {describe(peek())}")
    return val


def parse_primary():
    global pos
    token = peek()

    if token.startswith("[NUMBER "):
        pos += 1
        return {"type": "NUMBER", "Value": get_value(token)}

    if token.startswith("[NAME "):
        if peek(1) == "[SYMBOL (]":
            line = current_line()
            name = get_value(peek())
            pos += 2
            args = []
            if peek() != "[SYMBOL )]":
                while True:
                    args.append(parse_expression())
                    if peek() == "[SYMBOL ,]":
                        pos += 1
                        if peek() == "[SYMBOL )]":
                            parse_error("Expected an argument after comma")
                    else:
                        break
            if peek() != "[SYMBOL )]":
                parse_error(f"Missing closing parenthesis after the arguments to {name}")
            pos += 1
            return {"type": "CallNode", "name": name, "args": args, "line": line}
        line = current_line()
        pos += 1
        return {"type": "NAME", "Value": get_value(token), "line": line}

    if token == KEYWORDS["true"]:
        pos += 1
        return {"type": "BOOL", "Value": True}

    if token == KEYWORDS["false"]:
        pos += 1
        return {"type": "BOOL", "Value": False}

    if token == "[SYMBOL (]":
        pos += 1
        node = parse_expression()
        if peek() != "[SYMBOL )]":
            parse_error("Missing closing parenthesis ')'")
        pos += 1
        return node

    if token.startswith("[STRING "):
        parts = dissect_string(get_value(token))
        pos += 1
        return {"type": "TemplateNode", "parts": parts}

    if token == "[SYMBOL {]":
        line = current_line()
        pos += 1
        entries = []
        if peek() != "[SYMBOL }]":
            while True:
                key = parse_expression()
                if peek() != "[SYMBOL :]":
                    parse_error("Missing column ':' after dictionary key")
                pos += 1
                if peek() == "[SYMBOL ,]":
                    parse_error("Expected a value after the colon")
                if peek() == "[SYMBOL }]":
                    parse_error("Expected a value after the colon")
                value = parse_expression()
                entries.append([key, value])
                if peek() == "[SYMBOL ,]":
                    pos += 1
                    if peek() == "[SYMBOL }]":
                        parse_error("Expected a key after the comma")
                else:
                    break
        if peek() != "[SYMBOL }]":
            parse_error("Missing closing curly bracket '}'")
        pos += 1
        return {"type": "DictNode", "entries": entries, "line": line}

    if token == "[SYMBOL []":
        line = current_line()
        pos += 1
        items = []
        if peek() != "[SYMBOL ]]":
            while True:
                items.append(parse_expression())
                if peek() == "[SYMBOL ,]":
                    pos += 1
                    if peek() == "[SYMBOL ]]":
                        parse_error("Expected a value after the comma")
                else:
                    break
        if peek() != "[SYMBOL ]]":
            parse_error("Missing closing bracket ']'")
        pos += 1
        return {"type": "ListNode", "items": items, "line": line}

    parse_error(f"Expected a value, found {describe(token)}")

def parse_factor():
    global pos
    node = parse_primary()
    while peek() == "[SYMBOL []":
        line = current_line()
        pos += 1
        index = parse_expression()
        if peek() != "[SYMBOL ]]":
            parse_error("Missing closing bracket ']'")
        pos += 1
        node = {"type": "IndexNode", "target": node, "index": index, "line": line}
    return node
