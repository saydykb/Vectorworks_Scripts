"""
Align the sockets on ConnectCAD devices.

For each device:
    - Inputs (type IN) go on the left edge of the device body, outputs (OUT) on
      the right edge. Bidirectional (IO) sockets follow their Orientation (L / R).
    - On each side, the first socket's insertion point is 3/4" below the top of
      the body, and each following socket is 1/4" below the one above it
      (3/4", 1", 1 1/4", ...).
    - Sockets keep their current top-to-bottom order.
    - Sockets that are already in the right place are not touched.

Run directly, it aligns the sockets on every selected device.
create_devices_from_equipment.py calls align_device_sockets() on each new device.
"""
import vs

from scripts.helpers.devices import DEVICE_RECORD, SOCKET_RECORD
from scripts.helpers.sockets import LEFT, device_body, device_parts, socket_side, socket_y
from scripts.helpers.utils import dim


TOLERANCE = '0.001"'   # closer than this counts as already in place

SELECTED_DEVICES = f"(SEL=TRUE) & (PON='{DEVICE_RECORD}')"


def align_device_sockets(device):
    """
    Move the device's sockets to their correct positions.
    Returns (number of sockets checked, number moved).
    """
    tolerance = dim(TOLERANCE)

    sockets, shapes = device_parts(device)
    if not sockets:
        return 0, 0
    left, _bottom, right, top = device_body(device, shapes)
    center_x = (left + right) / 2

    sides = {LEFT: [], 'R': []}
    for socket in sockets:
        x, y = vs.GetSymLoc(socket)
        side = socket_side(
            vs.GetRField(socket, SOCKET_RECORD, 'type'),
            vs.GetRField(socket, SOCKET_RECORD, 'Orientation'),
            x, center_x,
        )
        sides[side].append((y, x, socket))

    moved = 0
    for side, entries in sides.items():
        target_x = left if side == LEFT else right
        # keep the current top-to-bottom order
        entries.sort(key=lambda e: -e[0])
        for index, (y, x, socket) in enumerate(entries):
            dx, dy = target_x - x, socket_y(top, index) - y
            wrong_side = vs.GetRField(socket, SOCKET_RECORD, 'Orientation').strip().upper() != side
            if abs(dx) > tolerance or abs(dy) > tolerance or wrong_side:
                if abs(dx) > tolerance or abs(dy) > tolerance:
                    vs.HMove(socket, dx, dy)
                if wrong_side:
                    vs.SetRField(socket, SOCKET_RECORD, 'Orientation', side)
                vs.ResetObject(socket)
                moved += 1

    if moved:
        vs.ResetObject(device)
    return len(sockets), moved


def main():
    devices = []
    vs.ForEachObject(devices.append, SELECTED_DEVICES)
    if not devices:
        vs.AlrtDialog("Select one or more devices first.")
        return

    checked = moved = changed_devices = 0
    for device in devices:
        c, m = align_device_sockets(device)
        checked += c
        moved += m
        if m:
            changed_devices += 1

    vs.ReDrawAll()
    vs.AlrtDialog(
        f"Checked {checked} socket(s) on {len(devices)} device(s).\n"
        f"Moved {moved} socket(s) on {changed_devices} device(s)."
    )


if __name__ == "__main__":
    main()
