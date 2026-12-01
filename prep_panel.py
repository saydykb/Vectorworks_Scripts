import vs

TEXT_CLASS = 'CC-Panel-Text'
LINE_CLASS = 'CC-Panel-Line'
OUTLINE_CLASS = 'CC-Panel-Outline'

PUNCHOUT = 'punchout_D-SeriesBlank'
PUNCHOUT_ROTATED = 'punchout_D-SeriesBlank_rotated'

RECT_TYPE = 3
TEXT_TYPE = 10
GROUP_TYPE = 11
SYMBOL_TYPE = 15
POLYLINE_TYPE = 21

def ensure_class(name):
    """Create the class if it doesn't exist, without changing the active class."""
    for i in range(1, vs.ClassNum() + 1):
        if vs.ClassList(i) == name:
            return
    current = vs.ActiveClass()
    vs.NameClass(name)
    vs.NameClass(current)

def ungroup_all(h, out):
    """Ungroup h (and any nested groups); add the resulting objects to out."""
    if vs.GetTypeN(h) == GROUP_TYPE:
        children = []
        child = vs.FInGroup(h)
        while child:
            children.append(child)
            child = vs.NextObj(child)
        vs.HUngroup(h)
        for c in children:
            ungroup_all(c, out)
    else:
        vs.SetSelect(h)
        out.append(h)

def symbol_exists(name):
    return bool(vs.GetObject(name))

def main():
    # --- Step 1: collect selected objects on the active layer ---
    selected = []
    h = vs.FSActLayer()
    while h:
        selected.append(h)
        h = vs.NextSObj(h)

    # --- Step 2: ungroup everything first ---
    objects = []
    for h in selected:
        ungroup_all(h, objects)

    # --- Step 3: set classes ---
    ensure_class(TEXT_CLASS)
    ensure_class(LINE_CLASS)
    ensure_class(OUTLINE_CLASS)

    text_count = line_count = rect_count = 0
    symbols = []

    for h in objects:
        t = vs.GetTypeN(h)
        if t == TEXT_TYPE:
            vs.SetClass(h, TEXT_CLASS)
            vs.SetPenColorByClass(h)
            text_count += 1
        elif t == POLYLINE_TYPE and vs.GetClass(h) == 'None':
            vs.SetClass(h, LINE_CLASS)
            vs.SetPenColorByClass(h)
            line_count += 1
        elif t == RECT_TYPE and vs.GetClass(h) == 'None':
            vs.SetClass(h, OUTLINE_CLASS)
            vs.SetPenColorByClass(h)
            rect_count += 1
        elif t == SYMBOL_TYPE:
            symbols.append(h)

    # --- Step 4: replace symbols with punchouts ---
    missing = [n for n in (PUNCHOUT, PUNCHOUT_ROTATED) if not symbol_exists(n)]
    if missing:
        vs.AlrtDialog('Symbol definition(s) not found in this file:\n' +
                      '\n'.join(missing) + '\n\nSymbols were not replaced.')
        sym_count = 0
    else:
        sym_count = 0
        for h in symbols:
            name = vs.GetSymName(h)
            if not name.startswith('con_'):
                continue   # only replace connector symbols
            new_name = PUNCHOUT_ROTATED if 'rotated' in name.lower() else PUNCHOUT

            x, y = vs.GetSymLoc(h)
            rot = vs.GetSymRot(h)
            cls = vs.GetClass(h)

            vs.Symbol(new_name, (x, y), rot)
            new_h = vs.LNewObj()
            vs.SetClass(new_h, cls)
            vs.SetSelect(new_h)

            vs.DelObject(h)
            sym_count += 1

    vs.ReDrawAll()
    vs.AlrtDialog(
        'Updated {} text object(s) to {}\n'
        'Updated {} polyline(s) to {}\n'
        'Updated {} rectangle(s) to {}\n'
        'Replaced {} symbol(s) with punchouts'.format(
            text_count, TEXT_CLASS,
            line_count, LINE_CLASS,
            rect_count, OUTLINE_CLASS,
            sym_count))


if __name__ == "__main__":
    main()
