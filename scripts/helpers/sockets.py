"""
ConnectCAD socket helpers: reading socket definitions, creating sockets and
working out where they belong on a device.

How ConnectCAD stores things (found by inspecting devices and testing in Vectorworks):
    - A device's contents start with a Group holding its real contents: the
      body shape, the label symbol and one 'Socket' plug-in object per socket.
      ConnectCAD rebuilds the objects that follow the group (copies of the
      same things) from it. Sockets must be added to / moved in that first
      group; anything put among the copies is removed when the script ends.
      Coordinates are local to the device.
    - Socket fields: type (IN / OUT / IO), name, tag, signal, connector,
      n_circuits, Orientation (L / R).
    - An equipment item's sockets are not objects. They are JSON in the
      'Socket groups' field of the 'ConnectCAD Device Definition' record on
      its symbol (named in the equipment's 'Symbol Name' field).
"""
import json
import vs

from scripts.helpers.devices import EQUIP_RECORD, SOCKET_RECORD
from scripts.helpers.utils import dim


FIRST_SOCKET_OFFSET = '3/4"'   # top of the device body -> first socket insertion point
SOCKET_SPACING = '1/4"'        # insertion point -> next insertion point

DEVICE_DEFINITION_RECORD = 'ConnectCAD Device Definition'
SOCKET_GROUPS_FIELD = 'Socket groups'
EQUIP_SYMBOL_FIELD = 'Symbol Name'

GROUP_TYPE = 11
SYMBOL_TYPE = 15
BODY_SHAPE_TYPES = (3, 5, 21)  # rectangle, polygon, polyline

LEFT, RIGHT = 'L', 'R'

# Fields ConnectCAD's own sockets have that a new socket leaves blank
SOCKET_DEFAULT_FIELDS = {
    'ConnSymbol': 'skt_con_',
    'TextSymbol': 'skt_txt_',
}


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def socket_y(top, index):
    """Y of the index-th socket (0 = first) on a side, given the body's top."""
    return top - dim(FIRST_SOCKET_OFFSET) - index * dim(SOCKET_SPACING)


def body_height_for(count):
    """Body height that fits `count` sockets on one side, with 1/4" below the last."""
    return dim(FIRST_SOCKET_OFFSET) + count * dim(SOCKET_SPACING)


def socket_side(sock_type, orientation='', x=None, center_x=None):
    """
    LEFT for inputs, RIGHT for outputs. Bidirectional/other sockets use their
    orientation (L / R), then their current position, then default to LEFT.
    """
    sock_type = (sock_type or '').strip().upper()
    if sock_type == 'IN':
        return LEFT
    if sock_type == 'OUT':
        return RIGHT
    orientation = (orientation or '').strip().upper()
    if orientation in (LEFT, RIGHT):
        return orientation
    if x is not None and center_x is not None:
        return LEFT if x <= center_x else RIGHT
    return LEFT


# ---------------------------------------------------------------------------
# Reading a device
# ---------------------------------------------------------------------------
def is_socket(h):
    rec = vs.GetParametricRecord(h)
    return bool(rec) and vs.GetName(rec) == SOCKET_RECORD


def socket_container(device):
    """
    Where the device's sockets are stored: its first group if it has one
    (ConnectCAD devices do), otherwise the device itself.
    """
    first = vs.FInGroup(device)
    if first and vs.GetTypeN(first) == GROUP_TYPE:
        return first
    return device


def device_parts(device):
    """
    Return (sockets, shapes) from the device's socket container (its first
    group). The copies that follow the group are ignored: ConnectCAD rebuilds
    them, so changes made to them are lost.
    """
    sockets, shapes = [], []
    h = vs.FInGroup(socket_container(device))
    while h:
        if is_socket(h):
            sockets.append(h)
        elif vs.GetTypeN(h) in BODY_SHAPE_TYPES:
            shapes.append(h)
        h = vs.NextObj(h)
    return sockets, shapes


def bbox(h):
    """(left, bottom, right, top)"""
    (x1, y1), (x2, y2) = vs.GetBBox(h)
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def device_body(device, shapes=None):
    """
    The device body as (left, bottom, right, top) in the device's local
    coordinates (the same coordinates as its sockets): the largest
    rectangle/polygon inside the device. If there is none, the device's
    bounding box is converted to local coordinates instead.
    """
    if shapes is None:
        _sockets, shapes = device_parts(device)
    best, best_area = None, -1.0
    for h in shapes:
        left, bottom, right, top = bbox(h)
        area = (right - left) * (top - bottom)
        if area > best_area:
            best, best_area = (left, bottom, right, top), area
    if best:
        return best
    left, bottom, right, top = bbox(device)
    ox, oy = vs.GetSymLoc(device)
    return left - ox, bottom - oy, right - ox, top - oy


# ---------------------------------------------------------------------------
# Socket definitions on equipment items
# ---------------------------------------------------------------------------
def _read_socket_groups(h):
    text = vs.GetRField(h, DEVICE_DEFINITION_RECORD, SOCKET_GROUPS_FIELD)
    if not text:
        return None
    try:
        return json.loads(text).get('socket groups', [])
    except (ValueError, AttributeError):
        return None


def socket_definition_sources(h_equip):
    """
    Everything that might hold the equipment item's socket JSON, in the order
    to try: the symbol definition named in 'Symbol Name', then every symbol
    instance inside the equipment item (searching its groups).
    Returns [(description, handle)].
    """
    sources = []
    sym_name = vs.GetRField(h_equip, EQUIP_RECORD, EQUIP_SYMBOL_FIELD)
    if sym_name:
        sym_def = vs.GetObject(sym_name)
        if sym_def:
            sources.append((f"symbol definition '{sym_name}'", sym_def))

    def walk(h):
        while h:
            t = vs.GetTypeN(h)
            if t == SYMBOL_TYPE:
                sources.append((f"symbol instance '{vs.GetSymName(h)}' inside the equipment item", h))
            elif t == GROUP_TYPE:
                walk(vs.FInGroup(h))
            h = vs.NextObj(h)

    walk(vs.FInGroup(h_equip))
    return sources


def equipment_socket_groups(h_equip):
    """
    The equipment item's socket groups (list of dicts from the JSON), or [].
    Uses the first source from socket_definition_sources() that has at least
    one socket group; empty or missing definitions fall through to the next.
    """
    for _description, h in socket_definition_sources(h_equip):
        groups = _read_socket_groups(h)
        if groups:
            return groups
    return []


def expand_socket_groups(groups):
    """
    Turn socket groups into one spec per socket, in order:
    {'name', 'type', 'signal', 'connector', 'side'}.
    A group with qty > 1 becomes name_1, name_2, ...
    """
    specs = []
    for group in groups:
        try:
            qty = int(group.get('qty', 1))
        except (TypeError, ValueError):
            qty = 1
        base = str(group.get('name', 'Socket'))
        sock_type = str(group.get('type', ''))
        side = socket_side(sock_type, group.get('orientation', ''))
        for i in range(1, max(qty, 1) + 1):
            specs.append({
                'name': base if qty <= 1 else f"{base}_{i}",
                'type': sock_type,
                'signal': str(group.get('signal', '')),
                'connector': str(group.get('connector', '')),
                'side': side,
            })
    return specs


def count_per_side(specs):
    left = sum(1 for s in specs if s['side'] == LEFT)
    return left, len(specs) - left


# ---------------------------------------------------------------------------
# Creating sockets
# ---------------------------------------------------------------------------
def create_socket(device, spec, x, y):
    """Create one socket at local (x, y) and put it in the device's socket container."""
    h = vs.CreateCustomObjectN(SOCKET_RECORD, (x, y), 0, False)
    if not h:
        return None
    vs.SetRField(h, SOCKET_RECORD, 'name', spec['name'])
    vs.SetRField(h, SOCKET_RECORD, 'tag', spec['name'])
    vs.SetRField(h, SOCKET_RECORD, 'type', spec['type'])
    vs.SetRField(h, SOCKET_RECORD, 'signal', spec['signal'])
    vs.SetRField(h, SOCKET_RECORD, 'connector', spec['connector'])
    vs.SetRField(h, SOCKET_RECORD, 'Orientation', spec['side'])
    for fld, value in SOCKET_DEFAULT_FIELDS.items():
        vs.SetRField(h, SOCKET_RECORD, fld, value)

    vs.ResetObject(h)

    # Vectorworks does not allow SetParent into a device, so copy the socket
    # into the device's socket container (its first group) and delete the
    # original. Sockets copied anywhere else in the device are removed by
    # ConnectCAD when the script ends.
    copy = vs.CreateDuplicateObject(h, socket_container(device))
    vs.DelObject(h)
    h = copy
    if h:
        vs.ResetObject(h)
    return h


def add_sockets(device, specs):
    """
    Create the sockets on the device at their final positions: inputs on the
    left edge, outputs on the right, 3/4" below the top then 1/4" apart.
    Returns the number created.
    """
    if not specs:
        return 0
    left, _bottom, right, top = device_body(device)
    index = {LEFT: 0, RIGHT: 0}
    created = 0
    for spec in specs:
        side = spec['side']
        x = left if side == LEFT else right
        if create_socket(device, spec, x, socket_y(top, index[side])):
            created += 1
        index[side] += 1
    vs.ResetObject(device)
    return created
