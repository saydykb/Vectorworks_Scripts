"""
Create a ConnectCAD device for every Equipment Item.

    1. Ask which design layer the devices go on.
    2. Find every Equipment Item and read its name (scripts.helpers.devices.collect_equipment).
    3. For each one, draw a 2.5" wide rectangle and turn it into a device with
       CC_DeviceFromShape, so everything else is ConnectCAD's default. The device
       Name and Display Tag are set to the equipment item's name.
    4. Sockets are created from the equipment item's device definition (the
       'Socket groups' JSON on its symbol): inputs on the left edge, outputs on
       the right, the first 3/4" below the top and the rest 1/4" apart. The
       rectangle is made tall enough to fit them, then align_device_sockets.py
       checks the result.
    5. Devices are laid out in a grid below anything already on the layer, so
       they never stack on each other or on existing objects.

Equipment items that already have a device with the same name on the target
layer are skipped, so the script can be re-run safely.
"""
import os
import vs

from scripts.helpers.dialogs import SETUP_DIALOG_C, OK_BTN_ID
from scripts.helpers.devices import DEVICE_RECORD, collect_equipment
from scripts.helpers.sockets import (DEVICE_DEFINITION_RECORD, SOCKET_GROUPS_FIELD, _read_socket_groups,
                             add_sockets, body_height_for, count_per_side, device_parts,
                             equipment_socket_groups, expand_socket_groups,
                             socket_definition_sources)
from scripts.helpers.utils import dim, output_path
from scripts.devices.align_device_sockets import align_device_sockets


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
DEFAULT_LAYER = 'Schematic'

DEVICE_WIDTH = '2.5"'
DEVICE_HEIGHT = '1"'          # rectangle height for equipment with no sockets
GAP_X = '1"'                  # space between devices in a row
GAP_Y = '1"'                  # space between rows
COLUMNS = 8                   # devices per row
DEVICE_CLASS = 'CC-Device-Graphics'  # class of the rectangle the device is built from
RECT_MATCH_TOLERANCE = '0.001"'      # for finding the leftover rectangle afterwards

# Device record fields for the name (from change_device_room_numbers.py)
NAME_FIELDS_TO_SET = ['name', 'tag']

DESIGN_LAYER = 1  # GetObjectVariableInt(layer, 154)
GROUP_TYPE = 11

# Debug log: what happened for each equipment item (written to the top of the scripts folder)
WRITE_LOG = False
LOG_FILE = output_path("create_devices_log.txt")
# Object types measured when finding free space on the layer:
# rectangle, oval, polygon, group (non-empty), symbol, polyline
MEASURED_TYPES = (3, 4, 5, 11, 15, 21)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def design_layer_names():
    names = []
    h = vs.FLayer()
    while h:
        if vs.GetObjectVariableInt(h, 154) == DESIGN_LAYER:
            names.append(vs.GetLName(h))
        h = vs.NextLayer(h)
    return names


def choose_layer():
    """Show a layer pulldown. Returns the chosen layer name, or None if cancelled."""
    LABEL_ID = 4
    MENU_ID = 5
    layers = design_layer_names()
    if not layers:
        vs.AlrtDialog("This file has no design layers.")
        return None

    dialog_id = vs.CreateLayout("Create Devices from Equipment", False, "Create", "Cancel")
    vs.CreateStaticText(dialog_id, LABEL_ID, "Place devices on layer:", -1)
    vs.CreatePullDownMenu(dialog_id, MENU_ID, 30)
    vs.SetFirstLayoutItem(dialog_id, LABEL_ID)
    vs.SetRightItem(dialog_id, LABEL_ID, MENU_ID, 4, 0)

    chosen = None

    def handler(item, data):
        nonlocal chosen
        if item == SETUP_DIALOG_C:
            for i, name in enumerate(layers):
                vs.AddChoice(dialog_id, MENU_ID, name, i)
            default = layers.index(DEFAULT_LAYER) if DEFAULT_LAYER in layers else 0
            vs.SelectChoice(dialog_id, MENU_ID, default, True)
        elif item == OK_BTN_ID:
            _index, chosen = vs.GetSelectedChoiceInfo(dialog_id, MENU_ID, 0)

    if vs.RunLayoutDialog(dialog_id, handler) != OK_BTN_ID:
        return None
    return chosen


def layer_contents(layer_name):
    """Return (bounding box of everything on the layer or None, set of device names on it)."""
    box = None
    device_names = set()

    def add(h):
        nonlocal box
        rec = vs.GetParametricRecord(h)
        is_device = bool(rec) and vs.GetName(rec) == DEVICE_RECORD
        if is_device:
            device_names.add(vs.GetRField(h, DEVICE_RECORD, 'name'))

        # Only measure objects that always have a real size. Calling GetBBox on
        # a zero-size object (empty text, zero-length line, some plug-ins) makes
        # Vectorworks log an error, and a try/except cannot catch it.
        t = vs.GetTypeN(h)
        if not (is_device or t in MEASURED_TYPES):
            return
        if t == GROUP_TYPE and not vs.FInGroup(h):
            return
        try:
            (x1, y1), (x2, y2) = vs.GetBBox(h)
        except Exception:
            return
        left, right = min(x1, x2), max(x1, x2)
        bottom, top = min(y1, y2), max(y1, y2)
        if right - left == 0 and top - bottom == 0:
            return
        if box is None:
            box = [left, bottom, right, top]
        else:
            box = [min(box[0], left), min(box[1], bottom), max(box[2], right), max(box[3], top)]

    vs.ForEachObject(add, f"(L='{layer_name}')")
    return box, device_names


def delete_leftover_rect(x1, y1, x2, y2):
    """
    Delete the rectangle(s) of DEVICE_CLASS on the active layer that exactly
    match the given corners. Matching by position (not by the old handle) is
    safe even if ConnectCAD already deleted the original.
    """
    tol = dim(RECT_MATCH_TOLERANCE)
    want = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    layer = vs.GetLName(vs.ActLayer())
    matches = []

    def check(h):
        (a1, b1), (a2, b2) = vs.GetBBox(h)
        got = (min(a1, a2), min(b1, b2), max(a1, a2), max(b1, b2))
        if all(abs(g - w) <= tol for g, w in zip(got, want)):
            matches.append(h)

    vs.ForEachObject(check, f"(L='{layer}') & (T=RECT) & (C='{DEVICE_CLASS}')")
    for h in matches:
        vs.DelObject(h)


def create_device(name, left, top, width, height):
    """Draw the rectangle, convert it to a device and name it. Returns the device handle."""
    vs.Rect((left, top), (left + width, top - height))
    shape = vs.LNewObj()
    vs.SetClass(shape, DEVICE_CLASS)
    device = vs.CC_DeviceFromShape(shape)
    # CC_DeviceFromShape leaves the original rectangle behind; remove it
    delete_leftover_rect(left, top, left + width, top - height)
    if not device:
        return None
    for fld in NAME_FIELDS_TO_SET:
        vs.SetRField(device, DEVICE_RECORD, fld, name)
    vs.ResetObject(device)
    return device


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    equipment = collect_equipment()
    if not equipment:
        vs.AlrtDialog("No Equipment Items were found.")
        return

    layer_name = choose_layer()
    if not layer_name:
        return

    width = dim(DEVICE_WIDTH)
    height = dim(DEVICE_HEIGHT)
    gap_x = dim(GAP_X)
    gap_y = dim(GAP_Y)

    # Start below anything already on the layer so nothing overlaps.
    box, existing_names = layer_contents(layer_name)
    if box is None:
        start_x, start_y = 0.0, 0.0
    else:
        start_x, start_y = box[0], box[1] - gap_y

    original_layer = vs.GetLName(vs.ActLayer())
    vs.Layer(layer_name)

    created, skipped, failed = [], [], []
    unnamed = 0
    sockets_created = 0
    sockets_moved = 0
    no_sockets = []
    log = []

    x, row_top = start_x, start_y
    row_bottom = row_top
    column = 0

    for h_equip, name in equipment:
        if not name:
            unnamed += 1
            name = f"Equipment {unnamed}"
        log.append(f"Equipment '{name}'")
        if name in existing_names:
            skipped.append(name)
            log.append("  skipped: a device with this name is already on the layer\n")
            continue

        # Where the socket definition could come from, and what each source holds
        for description, h_src in socket_definition_sources(h_equip):
            text = vs.GetRField(h_src, DEVICE_DEFINITION_RECORD, SOCKET_GROUPS_FIELD)
            groups = _read_socket_groups(h_src)
            log.append(f"  {description}: field length {len(text)}, groups parsed: "
                       f"{'none' if groups is None else len(groups)}")

        # Sockets from the equipment's device definition decide the height
        specs = expand_socket_groups(equipment_socket_groups(h_equip))
        log.append(f"  sockets to build: {len(specs)} "
                   f"({', '.join(sp['name'] + '/' + sp['type'] + '/' + sp['side'] for sp in specs[:12])})")
        if specs:
            dev_height = body_height_for(max(count_per_side(specs)))
        else:
            dev_height = height
            no_sockets.append(name)

        device = create_device(name, x, row_top, width, dev_height)
        if device is None:
            failed.append(name)
            log.append("  CC_DeviceFromShape failed\n")
            continue

        made = add_sockets(device, specs)
        sockets_created += made
        log.append(f"  sockets created and copied into the device: {made}")
        log.append(f"  sockets inside the device after creating: {len(device_parts(device)[0])}")

        # Check every socket ended up in the right place
        _checked, moved = align_device_sockets(device)
        sockets_moved += moved
        log.append(f"  sockets inside the device after aligning: {len(device_parts(device)[0])} "
                   f"(moved {moved})\n")

        created.append(name)
        existing_names.add(name)

        # Use the device's real size (ConnectCAD may resize it) to place the next one
        (x1, y1), (x2, y2) = vs.GetBBox(device)
        dev_right = max(x1, x2)
        row_bottom = min(row_bottom, y1, y2)

        column += 1
        if column >= COLUMNS:
            column = 0
            x = start_x
            row_top = row_bottom - gap_y
            row_bottom = row_top
        else:
            x = max(dev_right, x + width) + gap_x

    if original_layer and original_layer != layer_name:
        vs.Layer(original_layer)
    vs.ReDrawAll()

    lines =[f"Created {len(created)} device(s) on layer '{layer_name}'."]
    lines.append(f"Created {sockets_created} socket(s).")
    if sockets_moved:
        lines.append(f"Moved {sockets_moved} socket(s) into position afterwards.")
    if no_sockets:
        names = ", ".join(no_sockets[:10]) + (" ..." if len(no_sockets) > 10 else "")
        lines.append(f"{len(no_sockets)} equipment item(s) had no socket definition: {names}")
    if skipped:
        lines.append(f"Skipped {len(skipped)} that already had a device with the same name.")
    if failed:
        lines.append(f"Could not create: {', '.join(failed[:10])}" + (" ..." if len(failed) > 10 else ""))
    if WRITE_LOG:
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(log))
        lines.append(f"Details written to {os.path.basename(LOG_FILE)}")
    vs.AlrtDialog("\n".join(lines))


if __name__ == "__main__":
    main()
