import os
import math
from void_common import void_error, type_name, need, file_error

class BUILTIN_FUNC:
    @staticmethod
    def builtin_size(args, node):
        val = args[0]
        line = node["line"]
        if isinstance(val, (list, str)):
            return len(val)
        elif isinstance(val, dict):
            return len(val)
        void_error(f"Cannot take the size of {type_name(val)}", line)

    @staticmethod
    def builtin_upper(args, node):
        need(args[0], "text", "upper", node["line"])
        return args[0].upper()

    @staticmethod
    def builtin_lower(args, node):
        need(args[0], "text", "lower", node["line"])
        return args[0].lower()

    @staticmethod
    def builtin_trim(args, node):
        need(args[0], "text", "trim", node["line"])
        return args[0].strip()

    @staticmethod
    def builtin_split(args, node):
        need(args[0], "text", "split", node["line"])
        need(args[1], "text", "split", node["line"])
        if args[1] == "":
            void_error("Cannot split on empty text", node["line"])
        return args[0].split(args[1])

    @staticmethod
    def builtin_join(args, node):
        need(args[0], "list", "join", node["line"])
        need(args[1], "text", "join", node["line"])
        for item in args[0]:
            if not isinstance(item, str):
                void_error("'join' needs a list of text", node["line"])
        return args[1].join(args[0])

    @staticmethod
    def builtin_replace(args, node):
        need(args[0], "text", "replace", node["line"])
        need(args[1], "text", "replace", node["line"])
        need(args[2], "text", "replace", node["line"])
        if args[1] == "":
            void_error("Cannot replace empty text", node["line"])
        return args[0].replace(args[1], args[2])

    @staticmethod
    def builtin_abs(args, node):
        need(args[0], "number", "abs", node["line"])
        return abs(args[0])

    @staticmethod
    def builtin_round(args, node):
        need(args[0], "number", "round", node["line"])
        return math.floor(args[0] + 0.5)

    @staticmethod
    def builtin_floor(args, node):
        need(args[0], "number", "floor", node["line"])
        return math.floor(args[0])

    @staticmethod
    def builtin_min(args, node):
        need(args[0], "number", "min", node["line"])
        need(args[1], "number", "min", node["line"])
        return min(args[0], args[1])

    @staticmethod
    def builtin_max(args, node):
        need(args[0], "number", "max", node["line"])
        need(args[1], "number", "max", node["line"])
        return max(args[0], args[1])

    @staticmethod
    def builtin_read_file(args, node):
        line = node["line"]
        need(args[0], "text", "read_file", line)
        path = args[0]
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except (OSError, UnicodeDecodeError) as e:
            file_error("read", path, e, line)

    @staticmethod
    def builtin_read_lines(args, node):
        line = node["line"]
        need(args[0], "text", "read_lines", line)
        path = args[0]
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read().splitlines()
        except (OSError, UnicodeDecodeError) as e:
            file_error("read", path, e, line)

    @staticmethod
    def builtin_write_file(args, node):
        line = node["line"]
        need(args[0], "text", "write_file", line)
        need(args[1], "text", "write_file", line)
        path = args[0]
        content = args[1]
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        except (OSError, UnicodeDecodeError) as e:
            file_error("write", path, e, line)
        return None

    @staticmethod
    def builtin_append_file(args, node):
        line = node["line"]
        need(args[0], "text", "append_file", line)
        need(args[1], "text", "append_file", line)
        path = args[0]
        content = args[1]
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(content)
        except (OSError, UnicodeDecodeError) as e:
            file_error("write", path, e, line)
        return None

    @staticmethod
    def builtin_file_exists(args, node):
        line = node["line"]
        need(args[0], "text", "file_exists", line)
        return os.path.exists(args[0])

    @staticmethod
    def builtin_keys(args, node):
        val = args[0]
        line = node["line"]
        if isinstance(val, dict):
            return list(val.keys())
        void_error(f"Cannot take keys of {type_name(val)}", line)

    @staticmethod
    def builtin_values(args, node):
        val = args[0]
        line = node["line"]
        if isinstance(val, dict):
            return list(val.values())
        void_error(f"Cannot take values of {type_name(val)}", line)

BUILTINS = {
    "size": (1, BUILTIN_FUNC.builtin_size),
    "upper": (1, BUILTIN_FUNC.builtin_upper),
    "lower": (1, BUILTIN_FUNC.builtin_lower),
    "trim": (1, BUILTIN_FUNC.builtin_trim),
    "split": (2, BUILTIN_FUNC.builtin_split),
    "join": (2, BUILTIN_FUNC.builtin_join),
    "replace": (3, BUILTIN_FUNC.builtin_replace),
    "abs": (1, BUILTIN_FUNC.builtin_abs),
    "round": (1, BUILTIN_FUNC.builtin_round),
    "floor": (1, BUILTIN_FUNC.builtin_floor),
    "min": (2, BUILTIN_FUNC.builtin_min),
    "max": (2, BUILTIN_FUNC.builtin_max),
    "read_file": (1, BUILTIN_FUNC.builtin_read_file),
    "read_lines": (1, BUILTIN_FUNC.builtin_read_lines),
    "write_file": (2, BUILTIN_FUNC.builtin_write_file),
    "append_file": (2, BUILTIN_FUNC.builtin_append_file),
    "file_exists": (1, BUILTIN_FUNC.builtin_file_exists),
    "keys": (1, BUILTIN_FUNC.builtin_keys),
    "values": (1, BUILTIN_FUNC.builtin_values),
}
