"""ConnectCAD device and equipment-item helpers."""
import re
import vs

from helpers.records import get_record_name


DEVICE_RECORD = "Device"
EQUIP_RECORD = "EquipItem"
SOCKET_RECORD = "Socket"

DEVICE_CRITERIA = f"INSYMBOL & INVIEWPORT & (PON='{DEVICE_RECORD}')"
EQUIP_CRITERIA = f"INSYMBOL & INVIEWPORT & (PON='{EQUIP_RECORD}')"


# --- equipment items ------------------------------------------------------
def collect_equipment():
    """Return [(handle, name)] for every equipment item, in drawing order."""
    items = []

    def add(h):
        items.append((h, get_record_name(h, EQUIP_RECORD)))

    vs.ForEachObject(add, EQUIP_CRITERIA)
    return items


# --- devices ----------------------------------------------------------------
def verify_device(h: vs.Handle, obj_type: int, record_name: str):
    """True if the object is of `obj_type` and has a record named `record_name`."""
    num_records = vs.NumRecords(h)
    records_dict = {}
    for num_record in range(1, int(num_records) + 1):
        h_record = vs.GetRecord(h, num_record)
        name_record = vs.GetName(h_record)
        records_dict[name_record] = (num_record, h_record)
    if vs.GetTypeN(h) == obj_type and record_name in records_dict:
        return True
    return False


# --- room names / numbers ------------------------------------------------------
def parse_room_name(room_name):
    """'101-Lobby-anything' -> '101-Lobby'"""
    result = re.search(r"^[^-]*-[^-]*", room_name)
    if result:
        return result.group()
    return room_name


def parse_room_number(room_name):
    """'101-Lobby' -> '101'"""
    room_number = re.search(r"^[^-]+", room_name)
    if room_number:
        room_number = room_number.group()
    else:
        room_number = room_name
    return room_number


def change_device_room_number(h, name: str, num: str, rack=None):
    """
    Set a device's room, rename it with the new room number prefix, and
    optionally set its rack ('' clears the rack, None leaves it unchanged).
    """
    name = "".join(name.split())
    num = "".join(num.split())
    if num == 'Room':
        vs.SetRField(h, DEVICE_RECORD, "loc_room", '')
        rack = ''
    else:
        vs.SetRField(h, DEVICE_RECORD, "loc_room", name)
    old_name = vs.GetRField(h, DEVICE_RECORD, "name")
    new_name = re.sub(f"^[^-]+", num, old_name)
    if rack is not None:
        vs.SetRField(h, DEVICE_RECORD, "loc_rack", rack)
        rack_U = vs.GetRField(h, DEVICE_RECORD, "loc_rack_u")
        rack_slot = vs.GetRField(h, DEVICE_RECORD, "loc_slot")
        rack_location = rack + " " + rack_U + " " + rack_slot
        vs.SetRField(h, DEVICE_RECORD, "racklocation", rack_location)
    vs.SetRField(h, DEVICE_RECORD, "name", new_name)
    vs.SetRField(h, DEVICE_RECORD, "tag", new_name)
    vs.ResetObject(h)
