from void_lexer import void_error

def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def file_error(action, path, err, line):
    if isinstance(err, FileNotFoundError) or getattr(err, "errno", None) == errno.ENOENT:
        reason = "file not found"
    elif isinstance(err, IsADirectoryError) or getattr(err, "errno", None) == errno.EISDIR:
        reason = "is a directory"
    elif isinstance(err, PermissionError) or getattr(err, "errno", None) == errno.EACCES:
        reason = "permission denied"
    elif isinstance(err, UnicodeDecodeError):
        reason = str(err)
    else:
        reason = err.strerror if getattr(err, "strerror", None) else str(err)
    void_error(f"Cannot {action} '{path}': {reason}", line)

def type_name(value):
    if isinstance(value, bool):
        return "true/false"
    if is_number(value):
        return "number"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dictionary"
    return "text"

def need(value, kind, name, line):
    actual = type_name(value)
    if actual != kind:
        void_error(f"'{name}' needs {kind}, got {actual}", line)
