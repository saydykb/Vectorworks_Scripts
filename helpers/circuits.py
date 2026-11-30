"""ConnectCAD circuit helpers."""
import re
import vs


CIRCUIT_RECORD = "Circuit"


def get_circuit_prefix(h):
    """Prefix of a circuit number (everything before the first '-'), or None."""
    circuit_number = vs.GetRField(h, CIRCUIT_RECORD, "Number")
    match = re.search(r"^[^-]+", circuit_number)
    return match.group() if match else None


def collect_circuit_prefixes():
    """Sorted list of every distinct circuit prefix in the drawing."""
    prefix_list = []

    def collect_prefix(h):
        prefix = get_circuit_prefix(h)
        if prefix and prefix not in prefix_list:
            prefix_list.append(prefix)

    vs.ForEachObject(collect_prefix, f"PON='{CIRCUIT_RECORD}'")
    prefix_list.sort()
    return prefix_list
