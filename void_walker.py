#!/usr/bin/env python3
from platform import node
import random
import os, errno
import math
import sys
sys.path.insert(0, os.getcwd())
from void_lexer import void_error, run_lexer, set_error_file, get_error_file
from void_parser import parse
from void_common import type_name, need, is_number
from BUILTINS import BUILTIN_FUNC, BUILTINS
#===== Void walker =====
VERSION = "1.0.0"

USAGE = """Usage: void [options] <file.vd>

Options:
  -h, --help     Show this help message and exit
  -V, --version  Show version number and exit"""

memory = {}
functions = {}
current_scope = memory
current_globals = []
call_depth = 0
MAX_CALL_DEPTH = 100
subscriptions = {}
waiting_names = []
pending_enters = []
running_reactions = False
stop_requested = False
current_subject = None
loaded_files = set()
main_dir = ""

def show(value):                         
    if isinstance(value, bool):              
        return "true" if value else "false"                                   
    
    if isinstance(value, float):             
        return format(value, ".15g")
        
    if isinstance(value, list):
        items = []
        for item in value:
            items.append(show(item))
        return f"[{', '.join(items)}]"

    if isinstance(value, dict):
        entries = ", ".join(
            f"{key_text(k)}: {key_text(v) if isinstance(v, str) else show(v)}"
            for k, v in value.items()
        )
        return "{" + entries + "}"

    return str(value)                    

def void_equal(a, b):
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(void_equal(x, y) for x, y in zip(a, b))
    elif isinstance(a, int) and isinstance(b, int):
        if type_name(a) == type_name(b):
            if a == b:
                return True
            else:
                return False
    elif isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(void_equal(a[k], b[k]) for k in a)
    return type_name(a) == type_name(b) and a == b


def evaluate_math(node):
    op = node["operator"]
    left = evaluate(node["left"])
    right = evaluate(node["right"])

    if op == "==":
        return void_equal(left, right)
    if op == "!=":
        return not void_equal(left, right)

    if op == "+":
        if is_number(left) and is_number(right):
            return left + right
        if isinstance(left, str) and isinstance(right, str):
            return left + right
        void_error(f"Cannot use '+' on {type_name(left)} and {type_name(right)}", node["line"])

    if op in ("<", ">", "<=", ">="):
        numbers = is_number(left) and is_number(right)
        texts = isinstance(left, str) and isinstance(right, str)
        if not (numbers or texts):
            void_error(f"Cannot compare {type_name(left)} and {type_name(right)} with '{op}'", node["line"])
        if op == "<":  return left < right
        if op == ">":  return left > right
        if op == "<=": return left <= right
        return left >= right

    # - * / %
    if not (is_number(left) and is_number(right)):
        void_error(f"Cannot use '{op}' on {type_name(left)} and {type_name(right)}", node["line"])
    if op == "-": return left - right
    if op == "*": return left * right
    if op == "/":
        if right == 0:
            void_error("Division by zero is not allowed in Void", node["line"])
        return left / right
    if op == "%":
        if right == 0:
            void_error("Modulo by zero is not allowed in Void", node["line"])
        return left % right
    void_error(f"Unknown operator '{op}'", node["line"])


def text_to_number(text):
    text = text.strip()
    negative = False
    if text.startswith("-"):
        negative = True
        text = text[1:]
    if text.startswith(".") or text.endswith("."):
        return None
    if "." in text and text.replace(".", "", 1).isdigit() and text.isascii():
        val = float(text)
    elif text.isdigit() and text.isascii():
        val = int(text)
    else:
        return None

    if negative:
        val = -val
    return val

def is_whole(value):
    if not is_number(value):
        return False
    elif isinstance(value, int):
        return True
    else:
        return value.is_integer()

def call_function(node):
    global current_scope, call_depth, current_globals, running_reactions
    name = node["name"]
    line = node["line"]
    if name in BUILTINS:
        expected_count, python_function = BUILTINS[name]
        args = [evaluate(arg) for arg in node["args"]]
        if len(args) != expected_count:
            void_error(f"{name} needs {expected_count} argument", node["line"])
        return python_function(args, node)

    if name not in functions:
        void_error(f"Unknown function '{name}'", node["line"])
    func = functions[name]
    lenarg = len(node["args"])
    lenpar = len(func["params"])
    if lenarg != lenpar:
        void_error(f"Function '{name}' needs {lenpar} arguments but got {lenarg}", node["line"])
    call_depth += 1
    if call_depth > MAX_CALL_DEPTH:
        void_error("Function calls are nested too deeply", node["line"])
    owns_drain = call_depth == 1 and not running_reactions
    if owns_drain:
        running_reactions = True
    values = []
    for item in node["args"]:
        values.append(evaluate(item))
    values = [copy_value(v) for v in values]
    kitchen = dict(zip(func["params"], values))
    old_scope = current_scope
    old_globals = current_globals
    current_scope = kitchen
    current_globals = func["globals"]
    result = None
    old_file = get_error_file()
    set_error_file(func.get("file"))
    for statement in func["body"]:
        outcome = run_statement(statement)
        if isinstance(outcome, dict) and "gave" in outcome:
            result = outcome["gave"]
            break
    current_scope = old_scope
    current_globals = old_globals
    call_depth = call_depth - 1
    if owns_drain:
        drain_queue()
    set_error_file(old_file)
    return result

def copy_value(v):
    if isinstance(v, list):
        return [copy_value(item) for item in v]
    elif isinstance(v, dict):
        return {k: copy_value(v) for k, v in v.items()}
    return v

def run_index_assign(node):
    line = node["line"]
    target = node["target"]
    index = []
    while target["type"] == "IndexNode":
        index.append(target["index"])
        target = target["target"]
    root_name = target["Value"]
    index.reverse()
    root = read_variable(root_name, line)
    current = root

    # Walk all intermediate indices
    for i in range(len(index) - 1):
        idx = evaluate(index[i])
        if isinstance(current, list):
            if not is_whole(idx):
                void_error("A list index must be a whole number", line)
            idx = int(idx)
            if idx < 0 or idx >= len(current):
                void_error(f"Index {idx} is out of range for a list of size {len(current)}", line)
            current = current[idx]
        elif isinstance(current, dict):
            if isinstance(idx, str):
                key = idx
            elif is_whole(idx):
                key = int(idx)
            else:
                void_error("Dictionary keys must be text or whole numbers", line)

            if key not in current:
                void_error(f"Key {key_text(key)} not found", line)
            current = current[key]
        else:
            void_error("Cannot assign into a number", line)

    # Handle the final index assignment
    last_idx = evaluate(index[-1])
    val = copy_value(evaluate(node["value"]))

    if isinstance(current, list):
        if not is_whole(last_idx):
            void_error("A list index must be a whole number", line)
        last_idx = int(last_idx)
        if last_idx < 0 or last_idx >= len(current):
            void_error(f"Index {last_idx} is out of range for a list of size {len(current)}", line)
        current[last_idx] = val
    elif isinstance(current, dict):
        if isinstance(last_idx, str):
            key = last_idx
        elif is_whole(last_idx):
            key = int(last_idx)
        else:
            void_error("Dictionary keys must be text or whole numbers", line)
        current[key] = val
    else:
        void_error("Cannot assign into a number", line)

    assign(root_name, root)

def read_variable(name, line):
    if name in current_globals:
        if name not in memory:
            void_error(f"Undefined global variable '{name}' found", line)
        return memory[name]
    else:
        if name not in current_scope:
            void_error(f"Undefined variable '{name}' found", line)
        return current_scope[name]

def key_text(key):
    if isinstance(key, str):
        return '"' + key + '"'
    return str(key)

def evaluate(node):
    global current_scope
    kind = node["type"]

    if kind == "NUMBER":
        if "." in node["Value"]:
            return float(node["Value"])
        return int(node["Value"])
    if kind == "BOOL":
        return node["Value"]
    if kind == "NAME":
        name = node["Value"]
        return read_variable(name, node["line"])
    if kind == "TemplateNode":
        output = ""
        for part in node["parts"]:
            if isinstance(part, dict):
                output += show(evaluate(part))
            else:
                output += part
        return output
    if kind == "MathNode":
        return evaluate_math(node)
    if kind == "NegNode":
        value = evaluate(node["operand"])
        if not is_number(value):
            void_error(f"Cannot use '-' on {type_name(value)}", node["line"])
        return -value
    if kind == "NotNode":
        value = evaluate(node["operand"])
        if not isinstance(value, bool):
            void_error(f"'not' needs a true/false value, got {type_name(value)}", node["line"])
        return not value
    if kind == "LogicNode":
        op = node["operator"]
        left = evaluate(node["left"])
        if not isinstance(left, bool):
            void_error(f"'{op}' needs true/false values, got {type_name(left)}", node["line"])
        if op == "and" and left is False:
            return False
        if op == "or" and left is True:
            return True
        right = evaluate(node["right"])
        if not isinstance(right, bool):
            void_error(f"'{op}' needs true/false values, got {type_name(right)}", node["line"])
        return right

    if kind == "CastNode":
        value = evaluate(node["value"])
        target = node["target"]
        if target == "text":
            return show(value)
        if target == "num" and is_number(value):
            return value
        if target == "num" and isinstance(value, str):
            val = text_to_number(value)
            if val is None:
                void_error(f"Expected a number, but got '{show(value)}'", node["line"])
            return val
        if target == "bool":
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                value = value.strip().lower()
                if value == "true":
                    return True
                if value == "false":
                    return False
                else:
                    void_error(f"Cannot turn '{value}' into a bool", node["line"])
            if is_number(value):
                if value == 1:
                    return True
                if value == 0:
                    return False
                else:
                    void_error(f"Cannot turn '{value}' into a bool", node["line"])
            if isinstance(value, list):
                void_error("Cannot turn a list into a bool", node["line"])
        else:
            void_error(f"Can't convert '{show(value)}' to a number", node["line"])

    if kind == "TypeTest":
        value = evaluate(node["value"])
        target = node["target"]
        answer = False
        if target == "num":
            if is_number(value):
                answer = True
            if isinstance(value, str):
                answer = text_to_number(value) is not None
        elif target == "text":
            answer = isinstance(value, str)
        elif target == "bool":
            answer = isinstance(value, bool)
        elif target == "list":
            answer = isinstance(value, list)
        if node["negated"]:
            return not answer
        return answer

    if kind == "RandomNode":
        low = evaluate(node["low"])
        high = evaluate(node["high"])
        if not is_whole(low) or not is_whole(high):
            void_error("'random' needs whole numbers", node["line"])
            low = int(low)
            high = int(high)
        if low > high:
            void_error("'random' needs the low end to be no bigger than the high end", node["line"])
        return random.randint(low, high)

    if kind == "InTest":
        left = evaluate(node["left"])
        right = evaluate(node["right"])
        if isinstance(right, list):
            answer = any(void_equal(left, item) for item in right)
        elif isinstance(right, str):
            if isinstance(left, str):
                answer = (left != "" and left in right)
            else:
                answer = False
        elif isinstance(right, dict):
            if is_whole(left):
                left = int(left)
            if not isinstance(left, str) or isinstance(left, int):
                answer = False
            else:
                answer = left in right
        else:
            op_name = "not in" if node["negated"] else "in"
            void_error(f"Cannot use '{op_name}' on {type_name(left)} and {type_name(right)}", node["line"])
        if node["negated"]:
            return not answer
        return answer

    if kind == "SUBJECT":
        return current_subject

    if kind == "CallNode":
        result = call_function(node)
        name = node["name"]
        line = node["line"]
        if result is None:
            void_error(f"Function '{name}' did not give a value", line)
            return None
        return result

    if kind == "ListNode":
        items = node["items"]
        return [evaluate(item) for item in items]

    if kind == "IndexNode":
        line = node["line"]
        target = evaluate(node["target"])
        index = evaluate(node["index"])
        if isinstance(target, (list, str)):
            idx = evaluate(node["index"])
            if not is_whole(idx):
                void_error("A list index must be a whole number", line)
            idx = int(idx)
            if idx < 0 or idx >= len(target):
                void_error(f"Index {idx} is out of range for a list of size {len(target)}", line)
            return target[idx]
        elif isinstance(target, dict):
            key = index
            if isinstance(key, str):
                key = key
            elif is_whole(key):
                key = int(key)
            else:
                void_error("Dictionary keys must be text or whole numbers", line)
            if key not in target:
                void_error(f"Key {key_text(key)} not found", line)
            return target[key]
        else:
            void_error(f"Cannot index a {type_name(target)}", line)

    if kind == "DictNode":
        line = node["line"]
        entries = node["entries"]
        result = {}
        for key_node, value_node in entries:
            key = evaluate(key_node)
            if isinstance(key, str):
                key = key
            elif is_whole(key):
                key = int(key)
            else:
                void_error("Dictionary keys must be text or whole numbers", node["line"])
            if key in result:
                void_error(f"Duplicate key '{key}' in dictionary", line)
            result[key] = evaluate(value_node)
        return result

    void_error(f"Internal error: unknown node type '{kind}'")

def expand_loads(tree, file_path, stack=None, loaded_files=None, main_dir=None, current_label=None):
    abs_file = os.path.abspath(file_path)
    if main_dir is None:
        main_dir = os.path.dirname(abs_file)
    if stack is None:
        stack = [abs_file]
    if loaded_files is None:
        loaded_files = {abs_file}

    result = []

    for node in tree:
        if node["type"] != "LoadStatement":
            node["file"] = current_label
            result.append(node)
        else:
            raw_path = node["path"]
            line_num = node.get("line")

            # Make sure errors for this load statement point to the file containing the load
            set_error_file(current_label)

            full = os.path.normpath(os.path.join(os.path.dirname(abs_file), raw_path))
            label = os.path.relpath(full, main_dir)

            # Circular load check
            if full in stack:
                void_error(f"Circular load of '{label}'", line_num)

            # Already loaded check
            if full in loaded_files:
                continue

            loaded_files.add(full)

            # Read file
            try:
                with open(full, encoding="utf-8") as f:
                    source = f.read()
            except FileNotFoundError:
                void_error(f"Cannot load '{raw_path}': file not found", line_num)
            except IsADirectoryError:
                void_error(f"Cannot load '{raw_path}': is a directory", line_num)
            except PermissionError:
                void_error(f"Cannot load '{raw_path}': permission denied", line_num)
            except OSError as e:
                void_error(f"Cannot load '{raw_path}': {e}", line_num)
            except UnicodeDecodeError:
                void_error(f"Cannot load '{raw_path}': is not valid UTF-8 text", line_num)

            # Parse loaded file (syntax errors inside it should show `label`)
            old_file = get_error_file()
            set_error_file(label)
            token_list = run_lexer(source)
            subtree = parse(token_list)
            set_error_file(old_file)

            expanded = expand_loads(subtree, full, stack + [full], loaded_files, main_dir, current_label=label)
            result.extend(expanded)

    set_error_file(None)
    return result

def check_rule(node, case, in_state):
    if case["pattern_type"] == "on" and case["pattern"] == "enter":
        if case["is_test"] != None:
            void_error("'on.enter' cannot have an 'is' test", case["line"])
        if not in_state:
            void_error("'on.enter' rules can only be used inside a state", case["line"])
        return
    if node["target"] == "input":
        if case["pattern_type"] != "on":
            void_error("'watch input' only supports 'on' rules, like: on.line -> ...", case["line"])
        if case["pattern"] != "line":
            void_error(f"Unknown input event '{case['pattern']}'. 'watch input' supports: on.line", case["line"])
    elif case["pattern_type"] == "on":
        void_error(f"'on' rules only work inside 'watch input' for now, not 'watch {node['target']}'", case["line"])
    

def check_go(node, case):
    for action in case["actions"]:
        if action["type"] == "GoStatement":
            if node["states"] == []:
                void_error("'go' statements can only be used inside a watch block with states", case["line"])
            if action["target"] not in [state["name"] for state in node["states"]]:
                void_error(f"Unknown state '{action['target']}' in 'go' statement", case["line"])
    
def check_watch_block(node):
    for case in node["cases"]:
        check_go(node, case)
        check_rule(node, case, in_state=False)
    for state in node["states"]:
        for case in state["cases"]:
            check_go(node, case)
            check_rule(node, case, in_state=True)

def register_watch_block(node):
    target = node["target"]
    if target not in subscriptions:
        subscriptions[target] = []
    subscriptions[target].append(node)
    if node["states"] != []:
        node["states"][0]["active"] = True
    

def guard_passes(case):
    if case["guard"] is None:
        return True
    result = evaluate(case["guard"])
    if not isinstance(result, bool):
        void_error(f"A 'where' condition must be true or false, but this gave {type_name(result)}", case["line"])
    return result

def switch_state(watch_block, name):
    for state in watch_block["states"]:
        if state["name"] == name:
            state["active"] = True
            pending_enters.append((watch_block, state))
        else:
            state["active"] = False

def run_action(action, watch_block):
    global stop_requested
    if action["type"] == "EchoStatement":
        print(show(evaluate(action["value"])))
    elif action["type"] == "AssignStatement":
        assign(action["name"], evaluate(action["value"]))
    elif action["type"] == "GoStatement":
        switch_state(watch_block, action["target"])
    elif action["type"] == "StopStatement":
        stop_requested = True
    elif action["type"] == "GiveStatement":
        return {"gave": evaluate(action["value"])}
    elif action["type"] == "CallNode":
        call_function(action)
    elif action["type"] == "IndexAssign":
        run_index_assign(action)
    elif action["type"] == "AppendStatement":
        run_append_statement(action)
    elif action["type"] == "RemoveStatement":
        run_remove_statement(action)
    elif action["type"] == "EachStatement":
        return run_each(action)
    elif action["type"] == "WatchBlock":
        run_watch_cases(watch_block, action)
        check_watch_block(node)
        register_watch_block(node)
    elif action["type"] == "BreakStatement":
        return {"broke": True}

    else:
        void_error(f'Unknown action type! Expected "echo" or "=", but this gave {action["type"]}')

def enter_state(watch_block, state):
    for case in state["cases"]:
        if case["pattern_type"] == "on" and case["pattern"] == "enter":
            if not guard_passes(case):
                continue
            return run_actions(case["actions"], watch_block)

def run_actions(actions, watch_block):
    for action in actions:
        val = run_action(action, watch_block)
        if val is not None:
            return val
        if stop_requested:
            break

def run_append_statement(node):
    line = node["line"]
    name = node["name"]
    the_list = read_variable(name, line)
    if isinstance(the_list, dict):
        void_error("Cannot append to dictionary")
    if not isinstance(the_list, list):
        void_error(f"Cannot append to a number", line)
    value = evaluate(node["value"])
    the_list.append(copy_value(value))
    assign(name, the_list)

def run_remove_statement(node):
    line = node["line"]
    name = node["name"]
    the_list = read_variable(name, line)
    if isinstance(the_list, list):
        index = evaluate(node["index"])
        if not is_whole(index):
            void_error(f"A list index must be a whole number", line)
        index = int(index)
        if index < 0 or index >= len(the_list):
            void_error(f"Index {index} is out of range for a list of size {len(the_list)}", line)
        the_list.pop(index)
        assign(name, the_list)
    elif isinstance(the_list, dict):
        index = evaluate(node["index"])
        if isinstance(index, str):
            index = index
        elif is_whole(index):
            index = int(index)
        if index not in the_list:
            void_error(f"Key '{index}' not found", line)
        the_list.pop(index)
        assign(name, the_list)
    else:
        void_error(f"Cannot remove from a number", line)

def pattern_matches(case, current_val):
    global current_subject
    if isinstance(case["pattern"], str):
        if case["pattern"] == show(current_val):
            return True
        else:
            return False
    else:
        current_subject = current_val
        return evaluate(case["pattern"])

def run_watch_cases(watch_block, current_val):
    # First matching rule wins. The guard is only checked once the pattern matched.
    for case in active_cases(watch_block):
        if not pattern_matches(case, current_val) or not case["pattern_type"] == "is":
            continue
        if not guard_passes(case):
            continue
        return run_actions(case["actions"], watch_block)

def all_cases(watch_block):
    # Returns a list of all cases in the watch block, including those inside states
    cases = watch_block["cases"][:]
    for state in watch_block["states"]:
        cases.extend(state["cases"])
    return cases

def active_cases(watch_block):
    # Returns a list of all cases in the watch block that are currently active, including those inside states
    cases = watch_block["cases"][:]
    for state in watch_block["states"]:
        if state.get("active", False):
            cases.extend(state["cases"])
    return cases
    
def trigger_reactions(target_name):
    for watch_block in subscriptions.get(target_name, []):
        run_watch_cases(watch_block, memory.get(target_name, ""))


def drain_queue():
    global running_reactions
    counter = 0
    while waiting_names != [] or pending_enters != []:
        counter += 1
        if waiting_names != []:
            name = waiting_names.pop(0)
            trigger_reactions(name)
        elif pending_enters != []:
            ent = pending_enters.pop(0)
            enter_state(ent[0], ent[1])
        if counter > 1000:
            void_error("Reaction loop limit exceeded!")
    running_reactions = False


def update_memory(name, value):
    global running_reactions
    memory[name] = value
    if running_reactions:
        if name not in waiting_names:
            waiting_names.append(name)
        return

    else:
        running_reactions = True
        trigger_reactions(name)
        drain_queue()

def subject_test_passes(case, value):
    global current_subject
    if case["is_test"] == None:
        return True
    else:
        current_subject = value
        return evaluate(case["is_test"])

def start_reactive_loop():
    global running_reactions
    # Only enter reactive mode if the program contains a 'watch input'
    if "input" not in subscriptions:
        return
    if stop_requested:
        return

    while True:
        try:
            line = input()
        except EOFError:
            break
        except KeyboardInterrupt:
            print("\nShutting down Void.")
            break

        update_memory("line", line)
        running_reactions = True
        for watch_block in subscriptions["input"]:
            for case in active_cases(watch_block):
                if case["pattern_type"] == "on" and case["pattern"] == "line" and subject_test_passes(case, line) and guard_passes(case):
                    run_actions(case["actions"], watch_block)
                    break
        drain_queue()
        if stop_requested:
            break

def assign(name, value):
    value = copy_value(value)
    if name in current_globals:
        update_memory(name, value)
        return
    if current_scope is memory:
        update_memory(name, value)
    else:
        current_scope[name] = value

def run_each(node):
    line = node["line"]
    var = node["var"]
    body = node["body"]
    if node["list"]["type"] == "RangeNode":
        start_val = evaluate(node["list"]["start"])
        end_val = evaluate(node["list"]["end"])
        if not is_whole(start_val) or not is_whole(end_val):
            void_error("Range bounds must be whole numbers", line)
        start_int = int(start_val)
        end_int = int(end_val)
        if start_int <= end_int:
            items = range(start_int, end_int + 1)
        elif start_int > end_int: 
            items = range(start_int, end_int - 1, - 1)
    else:
        ls = evaluate(node["list"])
        if isinstance(ls, dict):
            items = list(ls.keys())
        elif isinstance(ls, (list, str)):
            items = list(ls) if isinstance(ls, list) else ls
        else:
            void_error(f"Cannot loop over {type_name(ls)}", line)
            items = list(ls) if isinstance(ls, list) else ls
    for item in items:
        if stop_requested:
            break
        assign(var, item)
        for stmt in body:
            if stop_requested:
                break
            result = run_statement(stmt)
            if isinstance(result, dict) and "gave" in result:
                return result
            if isinstance(result, dict) and "broke" in result:
                return None

def run_statement(node):
    kind = node["type"]
    if kind == "AssignStatement":
        assign(node["name"], evaluate(node["value"]))
    elif kind == "EchoStatement":
        print(show(evaluate(node["value"])))
    elif kind == "GiveStatement":
        value = evaluate(node["value"])
        return {"gave": value}
    elif kind == "WatchBlock":
        target = node["target"]
        value = read_variable(target, node["line"])
        result = run_watch_cases(node, value)
        return result
    elif kind == "GlobalDecl":
        lazy = kind
    elif node["type"] == "IndexAssign":
        run_index_assign(node)
    elif node["type"] == "AppendStatement":
        run_append_statement(node)
    elif node["type"] == "RemoveStatement":
        run_remove_statement(node)
    elif node["type"] == "EachStatement":
        return run_each(node)
    elif node["type"] == "BreakStatement":
        return {"broke": True}

    else:
        if kind == "CallNode":
            call_function(node)
        else:
            evaluate(node)
        
def run(tree):
    global running_reactions
    for func in tree:
        if func["type"] == "FunctionDef":
            func_name = func["name"]
            if func["name"] in BUILTINS:
                void_error(f"'{func_name}' is a built-in function", func["line"])
            name = func["name"]
            if func["name"] in functions:
                set_error_file(func.get("file"))
                void_error(f"Function {name} is already defined", func["line"])
            else:
                functions[name] = func
    for node in tree:
        kind = node["type"]
        if kind == "WatchBlock":
            set_error_file(node.get("file"))
            check_watch_block(node)
            register_watch_block(node)
            #enter the first state
            if node["states"] != []:
                running_reactions = True
                enter_state(node, node["states"][0])
                drain_queue()
                # React right away if the watched variable already has a value
            if node["target"] != "input" and node["target"] in memory:
                running_reactions = True
                run_watch_cases(node, memory[node["target"]])
                drain_queue()
        elif kind == "AssignStatement":
            set_error_file(node.get("file"))
            value = copy_value(evaluate(node["value"]))
            update_memory(node["name"], value)
        elif kind == "EchoStatement":
            set_error_file(node.get("file"))
            print(show(evaluate(node["value"])))
        elif kind == "FunctionDef":
            set_error_file(node.get("file"))
            pass
        elif node["type"] == "IndexAssign":
            set_error_file(node.get("file"))
            run_index_assign(node)
        elif node["type"] == "AppendStatement":
            set_error_file(node.get("file"))
            run_append_statement(node)
        elif node["type"] == "RemoveStatement":
            set_error_file(node.get("file"))
            run_remove_statement(node)
        elif node["type"] == "EachStatement":
            set_error_file(node.get("file"))
            run_each(node)

        else:
            if kind == "CallNode":
                set_error_file(node.get("file"))
                call_function(node)
            else:
                evaluate(node)
    set_error_file(None)
    start_reactive_loop()

#===== Void main =====
def run_pipeline(args):
    global main_dir

    if not args:
        print(USAGE, file=sys.stderr)
        sys.exit(2)

    if args[0] in ("-h", "--help"):
        print(USAGE, file=sys.stdout)
        sys.exit(0)

    if args[0] in ("-V", "--version"):
        print(f"Void {VERSION}", file=sys.stdout)
        sys.exit(0)

    for arg in args:
        if arg.startswith("-"):
            print(f"Unknown option '{arg}' (try --help)", file=sys.stderr)
            sys.exit(2)

    if len(args) > 1:
        print("Error: Too many files specified (expected 1)", file=sys.stderr)
        sys.exit(2)

    path = args[0]

    if not os.path.exists(path):
        void_error(f"Cannot find the file '{path}'")
    if os.path.isdir(path):
        void_error(f"'{path}' is a directory, not a file")

    try:
        with open(path, "r", encoding="utf-8") as source_file:
            source = source_file.read()
    except PermissionError:
        void_error(f"Permission denied reading '{path}'")
    except UnicodeDecodeError:
        void_error(f"File '{path}' is not valid UTF-8 text")
    except OSError as e:
        void_error(f"Cannot read '{path}': {e.strerror}")

    main_dir = os.path.dirname(os.path.abspath(path))
    token_list = run_lexer(source)
    syntax_tree = parse(token_list)
    syntax_tree = expand_loads(syntax_tree, path)
    run(syntax_tree)


def main():
    try:
        run_pipeline(sys.argv[1:])
    except SystemExit:
        raise
    except RecursionError:
        print("[VOID ERROR]: Program is nested too deeply", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
        sys.exit(0)
    except Exception as e:
        print(f"[VOID ERROR]: Internal error ({type(e).__name__}). This is a bug in Void", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
