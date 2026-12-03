"""
Debug tool: write the full structure of the selected objects to
inspect_output.txt at the top of the scripts folder.

For every selected object (and everything nested inside it) it lists:
    - object type, class, name and location
    - its plug-in (parametric) record with every field and value
    - any other records attached, with every field and value
    - the objects inside it (groups, plug-in objects) and, for symbol
      instances, the contents of the symbol definition

Use it to see where ConnectCAD keeps things like sockets on equipment items.
"""
import json
import vs

from scripts.helpers.utils import output_path


OUTPUT_FILE = output_path("inspect_output.txt")
MAX_DEPTH = 6
MAX_VALUE_LEN = 120

TYPE_NAMES = {
    2: 'Line', 3: 'Rectangle', 4: 'Oval', 5: 'Polygon', 6: 'Arc', 10: 'Text',
    11: 'Group', 15: 'Symbol', 16: 'Symbol definition', 21: 'Polyline',
    24: '3D Polygon', 68: 'Record', 86: 'Plug-in object', 89: 'Viewport',
}

SELECTED = "(SEL=TRUE)"


def short(value):
    value = str(value).replace("\r", "\\r").replace("\n", "\\n")
    return value if len(value) <= MAX_VALUE_LEN else value[:MAX_VALUE_LEN] + "..."


def format_value(value, indent):
    """JSON values are pretty-printed in full; anything else is shortened."""
    text = str(value).strip()
    if text[:1] in ("{", "["):
        try:
            pretty = json.dumps(json.loads(text), indent=2)
            return "\n" + "\n".join(f"{indent}        {line}" for line in pretty.splitlines())
        except ValueError:
            pass
    return short(value)


def record_lines(h, rec_handle, indent):
    rec_name = vs.GetName(rec_handle)
    lines = []
    for i in range(1, vs.NumFields(rec_handle) + 1):
        fld = vs.GetFldName(rec_handle, i)
        lines.append(f"{indent}    {fld} = {format_value(vs.GetRField(h, rec_name, fld), indent)}")
    return lines


def describe(h, depth, out, seen_symbols):
    indent = "    " * depth
    t = vs.GetTypeN(h)
    header = f"{indent}- {TYPE_NAMES.get(t, 'Type')} ({t})"
    name = vs.GetName(h)
    if name:
        header += f" name='{name}'"
    header += f" class='{vs.GetClass(h)}'"

    param = vs.GetParametricRecord(h)
    if param:
        header += f" PON='{vs.GetName(param)}'"
    if t in (15, 86):
        x, y = vs.GetSymLoc(h)
        header += f" loc=({x:.4f}, {y:.4f})"
    try:
        (x1, y1), (x2, y2) = vs.GetBBox(h)
        header += f" bbox=({x1:.4f}, {y1:.4f})-({x2:.4f}, {y2:.4f})"
    except Exception:
        pass
    if t == 15:
        header += f" symbol='{vs.GetSymName(h)}'"
    out.append(header)

    if param:
        out.append(f"{indent}  [plug-in record '{vs.GetName(param)}']")
        out.extend(record_lines(h, param, indent))
    for i in range(1, vs.NumRecords(h) + 1):
        rec = vs.GetRecord(h, i)
        if param and vs.GetName(rec) == vs.GetName(param):
            continue  # same as the plug-in record listed above
        out.append(f"{indent}  [record '{vs.GetName(rec)}']")
        out.extend(record_lines(h, rec, indent))

    if depth >= MAX_DEPTH:
        out.append(f"{indent}  (max depth reached)")
        return

    # Contents: groups and plug-in objects via FInGroup, symbols via their definition
    first = None
    if t in (11, 86):
        first = vs.FInGroup(h)
    elif t == 15:
        sym_name = vs.GetSymName(h)
        if sym_name in seen_symbols:
            out.append(f"{indent}  (symbol '{sym_name}' contents listed above)")
        else:
            seen_symbols.add(sym_name)
            out.append(f"{indent}  [symbol definition '{sym_name}' contents]")
            first = vs.FInSymDef(vs.GetObject(sym_name))

    child = first
    while child:
        describe(child, depth + 1, out, seen_symbols)
        child = vs.NextObj(child)


def main():
    selected = []
    vs.ForEachObject(selected.append, SELECTED)
    if not selected:
        vs.AlrtDialog("Select the object(s) to inspect first.")
        return

    out = [f"Inspected {len(selected)} selected object(s)", ""]
    seen_symbols = set()
    for h in selected:
        describe(h, 0, out, seen_symbols)
        out.append("")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    vs.AlrtDialog(f"Wrote {len(out)} lines to:\n{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
