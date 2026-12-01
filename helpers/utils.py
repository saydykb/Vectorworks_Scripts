"""General utilities that are not tied to a particular object type."""
import os
import re
import vs


# Top of the scripts folder (the folder that holds main.py and helpers/)
SCRIPTS_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def output_path(filename):
    """Full path for a debug/output file written to the top of the scripts folder."""
    return os.path.join(SCRIPTS_ROOT, filename)


def dim(text):
    """Convert a dimension string like '2.5"' or '3/4"' to document units."""
    ok, value = vs.ValidNumStr(text)
    if not ok:
        raise ValueError(f"Could not read dimension {text!r}")
    return value


def value_sort_key(value):
    """
    Sort key for record values: numbers by value, text alphabetically
    (case-insensitive, with embedded numbers in numeric order, e.g. "Rack 2"
    before "Rack 10"), and blanks last.
    """
    text = value.strip()
    if text == "":
        return (2,)
    try:
        return (0, float(text))
    except ValueError:
        parts = re.split(r"(\d+)", text.lower())
        return (1, tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in parts))
