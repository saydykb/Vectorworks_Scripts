# ---------------------
# Notes
# ---------------------
"""
Intended behavior:
    For each drop point, define the fields of EquipItem, then add it to the device.
    Cancel skips that item
"""
"""
Steps:
    perform the gui and set action for each device
"""
"""
Record Examples
CC Drop Point{
        Category: Basic, 
        Name: W-2G1, 
        CountConnectedEquips: 0, 
        Symbol: Wall Plate 1 Gang, 
        __SlabPosX: 0, 
        __SlabPosY: 0, 
        __SlabPosZ: 0, 
        RoomID: , 
        __Version: 2800, 
        CableSlack: 2.5e-01'
        }
"""

# ---------------------
# Imports
# ---------------------
from scripts.helpers.utils import parse_name_by_hyphen, value_sort_key
import re
import vs

# ---------------------
# Droppoint Class
# ---------------------
class Droppoint:
    def __init__(self, h):
        self._handle = h 
        self._symbol_name = ""
        self._name = ""
        self.droppoint_name = ""  # Name on the CC Drop Point record as read from the drawing
        self._make = ""
        self._model = ""
        self._height = ""
        self._width = ""
        self._depth = ""
        self._layer_scale = ""
        self.obj_h = None
        self.layer_h = None
        self._room = ""
        self.is_equipment = False
        self.EquipItem = {
                    "name": self.name, # get from dialog
                    "make": self.make, # get from dialog
                    "model": self.model, # get from dialog
                    "TextPos": "C",
                    "Height": self._height,         # get from obj
                    "Width": self._width,          # get from obj
                    "Depth": self._depth,          # get from obj
                    "power": "0",
                    "weight": "0",
                    "width_R": "non-rack",
                    "heightU": "---",
                    "mount": "front",
                    "FitToSlot": "False",
                    "nslots": "0",
                    "room ID": self._room,
                    "rack ID": "",
                    "rack U": "",
                    "slot ID": "",
                    "frameUID": "",
                    "rackUID": "",
                    "halfrackpos": "L",
                    "user1": "",
                    "user2": "",
                    "user3": "",
                    "user4": "",
                    "user5": "",
                    "user6": "",
                    "user7": "",
                    "user8": "",
                    "FrontView": "False",
                    "Use Symbol": "True",
                    "Symbol Name": self.symbol_name,    # get from drop point
                    "MountOffset": "0",
                    "SpotlightPosX": "0",
                    "SpotlightPosY": "0",
                    "SpotlightPosZ": "0",
                    "ShowText": "True",
                    "HasDevice": "False",
                    "LinkDeviceName": "False",
                    "BTU Auto Calculation": "True",
                    "BTU": "0",
                    "__RackOffsetX": "0",
                    "__RackOffsetY": "0",
                    "__RackOffsetZ": "0",
                    "__Version": "0",
                    "xRot": "0",
                    "yRot": "0",
                    "AutoSizeText": "False",
                    "__LayerScale": self._layer_scale,
                    }
        self.read()
    
    @property
    def handle(self):
        return self._handle

    @handle.setter
    def handle(self, new_value):
        self._handle = new_value
        self.read()

    @property
    def symbol_name(self):
        return self._symbol_name

    @symbol_name.setter
    def symbol_name(self, new_value):
        self._symbol_name = new_value
        self.EquipItem["Symbol Name"] = new_value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, new_value):
        self._name = new_value
        self.EquipItem["name"] = new_value

    @property
    def make(self):
        return self._make
    
    @make.setter
    def make(self, new_value):
        self._make = new_value
        self.EquipItem["make"] = new_value

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, new_value):
        self._model = new_value
        self.EquipItem["model"] = new_value

    @property
    def room(self):
        return self._room

    @room.setter
    def room(self, new_value):
        self._room = new_value
        self.EquipItem["room ID"] = new_value


    def read(self):
        self.read_symbol_name()
        self.read_name()
        self.read_make()
        self.read_model()
        self.read_obj_h()
        self.read_layer_h()
        self.read_layer_scale()
        if self.symbol_name and self.obj_h:
            self.read_dimensions()
        self.read_equipment_status()
        # Equipment keeps the EquipItem room; otherwise use the drop point's room
        if not self.is_equipment:
            self.read_room()

    def read_symbol_name(self):
        self.symbol_name = vs.GetRField(self.handle, "CC Drop Point", "Symbol")

    def read_name(self):
        self.droppoint_name = vs.GetRField(self.handle, "CC Drop Point", "Name")
        self.name = self.droppoint_name

    def read_room(self):
        self.room = vs.GetRField(self.handle, "CC Drop Point", "RoomID")

    def read_make(self):
        self.make = parse_name_by_hyphen(self.symbol_name, 0)

    def read_model(self):
        self.model = parse_name_by_hyphen(self.symbol_name, 1)

    def read_obj_h(self):
        if not self._symbol_name:
            return
        self.obj_h = vs.GetObject(self.symbol_name)

    def read_dimensions(self):
        height, width, depth = vs.Get3DInfo(self.obj_h)
        self._height = f"{height}"
        self._width = f"{width}"
        self._depth = f"{depth}"
        self.EquipItem["Height"] = self._height
        self.EquipItem["Width"] = self._width
        self.EquipItem["Depth"] = self._depth

    def read_layer_h(self):
        self.layer_h = vs.GetLayer(self.handle)

    def read_layer_scale(self):
        layer_scale = vs.GetLScale(self.layer_h)
        self._layer_scale = f"{layer_scale}"
        self.EquipItem["__LayerScale"] = self._layer_scale

    def read_equipment_status(self):
        result = vs.Eval(self.handle, "(R IN ['EquipItem'])")
        if result == 0:
            self.is_equipment = False
            return
        else:
            self.is_equipment = True
            for field in self.EquipItem:
                self.EquipItem[field] = vs.GetRField(self.handle, "EquipItem", field)
            self._symbol_name = self.EquipItem["Symbol Name"]
            self._name = self.EquipItem["name"]
            self._make = self.EquipItem["make"]
            self._model = self.EquipItem["model"]
            self._room = self.EquipItem["room ID"]

    def write(self): # {record_name: {field: value, ...}, ...}
        vs.SetRField(self.handle, 'CC Drop Point', "Name", self._name)
        has_record = vs.Eval(self.handle, f"(R IN ['EquipItem'])")
        if self.is_equipment:
            if not has_record:
                vs.SetRecord(self.handle, 'EquipItem')
            for field, value in self.EquipItem.items():
                vs.SetRField(self.handle, 'EquipItem', field, value)
        else:
            if has_record:
                vs.DelRecord(self.handle, 'EquipItem')
        vs.ResetObject(self.handle)


# ---------------------
# Duplicate Names
# ---------------------
def suffix_duplicates(names, editable):
    """
    Return a copy of `names` where repeated names get _01, _02, ...
    Only the positions in `editable` are changed; every other name is kept
    and its number is skipped. A name already ending in _## is renumbered
    rather than getting a second suffix.
    """
    names = list(names)
    counts = {}
    for name in names:
        if name:
            counts[name] = counts.get(name, 0) + 1

    for duplicate in sorted(name for name, count in counts.items() if count > 1):
        members = [k for k, name in enumerate(names) if name == duplicate and k in editable]
        if not members:
            continue
        base = re.sub(r"_\d{2,}$", "", duplicate)
        taken = {name for k, name in enumerate(names) if k not in members}
        number = 1
        for k in members:
            while f"{base}_{number:02d}" in taken:
                number += 1
            names[k] = f"{base}_{number:02d}"
            taken.add(names[k])
            number += 1
    return names


def duplicate_names_popup(droppoint_list, rows):
    """
    Edit the names of the drop points at positions `rows` (the ones sharing a name).

    Apply:          copies the edited names onto the drop points and closes.
                    Nothing is written to the drawing.
    Return:         closes without changing anything.
    Generate Names: fills in _01, _02, ... suffixes and stays open.
    """
    SETUP_ID = 12255
    APPLY_ID = 1
    RETURN_ID = 2
    GENERATE_ID = 3
    MESSAGE_ID = 4
    FIRST_ROW_ID = 10  # each row uses two ids: label, then name field

    def label_id(row):
        return FIRST_ROW_ID + 2 * row

    def field_id(row):
        return FIRST_ROW_ID + 2 * row + 1

    popup_id = vs.CreateLayout("Duplicate Names", False, "Apply", "Return")
    vs.CreateStaticText(popup_id, MESSAGE_ID, "These drop points share a name. Edit them so every name is unique:", -1)
    vs.SetFirstLayoutItem(popup_id, MESSAGE_ID)

    above = MESSAGE_ID
    for row, k in enumerate(rows):
        droppoint = droppoint_list[k]
        # Number matches the "i of N" counter in the main dialog
        label = f"#{k + 1}  {droppoint.room}  {droppoint.model}".rstrip()
        vs.CreateStaticText(popup_id, label_id(row), label, 30)
        vs.CreateEditText(popup_id, field_id(row), droppoint.name, 40)
        vs.SetBelowItem(popup_id, above, label_id(row), 0, 0)
        vs.SetRightItem(popup_id, label_id(row), field_id(row), 0, 0)
        above = label_id(row)

    vs.CreatePushButton(popup_id, GENERATE_ID, "Generate Names")
    vs.SetBelowItem(popup_id, above, GENERATE_ID, 0, 1)

    def read_fields():
        return [vs.GetItemText(popup_id, field_id(row)) for row in range(len(rows))]

    applied = False

    def popup_handler(item, data):
        nonlocal applied

        if item == GENERATE_ID:
            names = [d.name for d in droppoint_list]
            for row, text in enumerate(read_fields()):
                names[rows[row]] = text
            names = suffix_duplicates(names, set(rows))
            for row, k in enumerate(rows):
                vs.SetItemText(popup_id, field_id(row), names[k])

        if item == APPLY_ID:
            for row, text in enumerate(read_fields()):
                droppoint_list[rows[row]].name = text
            applied = True

    vs.RunLayoutDialog(popup_id, popup_handler)
    return applied


# ---------------------
# Droppoint Dialog
# ---------------------
def droppoint_dialog(droppoint_list):

    # Constants
    SETUP_ID = 12255
    UPDATE_ID = 1
    CANCEL_ID = 2
    OLD_NAME_ID = 4
    OLD_NAME_VAL = 5
    IMAGE_ID = 6
    CHECKBOX_ID = 7
    SYMBOL_ID = 8
    SYMBOL_VAL = 9
    NAME_ID = 10
    NAME_VAL = 11
    MAKE_ID = 12
    MAKE_VAL = 13
    MODEL_ID = 14
    MODEL_VAL = 15
    I_VAL = 16
    I_ID = 17
    PREVIOUS_ID = 18
    NEXT_ID = 19
    ROOM_ID = 20
    ROOM_VAL = 21
    REVERT_ID = 23
    APPLY_ALL_ID = 24
    # Items enabled only when the drop point is marked as equipment
    EQUIPMENT_ITEM_IDS = (NAME_VAL, MAKE_VAL, MODEL_VAL, REVERT_ID)
    
    #variables
    i = 0
    num_droppoints = len(droppoint_list)

    if num_droppoints == 0:
        return

    # Helper Functions
    def set_droppoint_dialog(droppoint: Droppoint):
        vs.SetControlText(dialog_id, OLD_NAME_VAL, droppoint.name)
        vs.UpdateSymbolDisplayControl(dialog_id, IMAGE_ID, droppoint.symbol_name, 0, 2)
        vs.SetBooleanItem(dialog_id, CHECKBOX_ID, droppoint.is_equipment)
        vs.SetControlText(dialog_id, SYMBOL_VAL, droppoint.symbol_name)
        vs.SetControlText(dialog_id, ROOM_VAL, droppoint.room)
        vs.SetItemText(dialog_id, NAME_VAL, droppoint.name)
        vs.SetItemText(dialog_id, MAKE_VAL, droppoint.make)
        vs.SetItemText(dialog_id, MODEL_VAL, droppoint.model)
        vs.SetControlText(dialog_id, I_VAL, f"{i+1}")
        for item_id in EQUIPMENT_ITEM_IDS:
            vs.EnableItem(dialog_id, item_id, droppoint.is_equipment)

    def current_model(droppoint: Droppoint):
        # The drop point on screen uses the Model field, so in-progress edits count
        if droppoint is droppoint_list[i]:
            return vs.GetItemText(dialog_id, MODEL_VAL)
        return droppoint.model

    def generate_name(droppoint: Droppoint, model=None):
        """
        Room-Model. When several drop points share the same room and model,
        each gets _01, _02, ... in the order they were found. If that name is
        already used by another drop point, the number goes up until it is free.
        """
        if model is None:
            model = current_model(droppoint)
        parts = [part for part in (droppoint.room, model) if part]
        base = "-".join(parts)

        same_type = [
            other for other in droppoint_list
            if other is droppoint
            or (other.room == droppoint.room and current_model(other) == model)
        ]
        if len(same_type) > 1:
            number = next(n for n, other in enumerate(same_type, 1) if other is droppoint)
            name = f"{base}_{number:02d}"
        else:
            number = 0
            name = base

        taken = {other.name for other in droppoint_list if other is not droppoint}
        while name in taken:
            number += 1
            name = f"{base}_{number:02d}"
        return name

    def find_duplicate_names():
        """Names (ignoring blanks) used by more than one drop point."""
        counts = {}
        for droppoint in droppoint_list:
            if droppoint.name:
                counts[droppoint.name] = counts.get(droppoint.name, 0) + 1
        return sorted(name for name, count in counts.items() if count > 1)

    dialog_id = vs.CreateLayout("Droppoint Info", False, "Update", "Cancel")
    vs.CreateStaticText(dialog_id, OLD_NAME_ID, "Old Name: ", 10)
    vs.CreateStaticText(dialog_id, OLD_NAME_VAL, "", 30)
    vs.CreateSymbolDisplayControl( dialog_id, IMAGE_ID, "", 100, 100, 20, 0, 2)
    vs.CreateCheckBox(dialog_id, CHECKBOX_ID, "Make into Equipment?")
    vs.CreatePushButton(dialog_id, REVERT_ID, "Revert")
    vs.CreatePushButton(dialog_id, APPLY_ALL_ID, "Apply to All")
    vs.CreateStaticText(dialog_id, SYMBOL_ID, "Symbol Name :", 13)
    vs.CreateStaticText(dialog_id, SYMBOL_VAL, "", 30)
    vs.CreateStaticText(dialog_id, ROOM_ID, "Room: ", 13)
    vs.CreateStaticText(dialog_id, ROOM_VAL, "", 30)
    vs.CreateStaticText(dialog_id, NAME_ID, "Name: ", 6)
    vs.CreateStaticText(dialog_id, MAKE_ID, "Make: ", 6)
    vs.CreateStaticText(dialog_id, MODEL_ID, "Model: ", 7)
    # Fixed width so the count isn't clipped when it grows past one digit
    vs.CreateStaticText(dialog_id, I_VAL, f"{i+1}", len(str(num_droppoints)) + 1)
    vs.CreateStaticText(dialog_id, I_ID, f" of {num_droppoints}", -1)
    vs.CreateEditText(dialog_id, NAME_VAL, "", 40)
    vs.CreateEditText(dialog_id, MAKE_VAL, "", 40)
    vs.CreateEditText(dialog_id, MODEL_VAL, "", 40)
    vs.CreatePushButton(dialog_id, PREVIOUS_ID, "Previous")
    vs.CreatePushButton(dialog_id, NEXT_ID, "Next")

    # Old Name
    vs.SetFirstLayoutItem(dialog_id, OLD_NAME_ID)
    vs.SetRightItem(dialog_id, OLD_NAME_ID, OLD_NAME_VAL, 0, 0)
    # Image
    vs.SetBelowItem(dialog_id, OLD_NAME_ID, IMAGE_ID, 0, 0)
    # Symbol Name
    vs.SetBelowItem(dialog_id, IMAGE_ID, SYMBOL_ID, 0, 0)
    vs.SetRightItem(dialog_id, SYMBOL_ID, SYMBOL_VAL, 0, 0)
    # Room (read-only)
    vs.SetBelowItem(dialog_id, SYMBOL_ID, ROOM_ID, 0, 0)
    vs.SetRightItem(dialog_id, ROOM_ID, ROOM_VAL, 0, 0)
    # Checkbox
    vs.SetBelowItem(dialog_id, ROOM_ID, CHECKBOX_ID, 0, 0)
    vs.SetRightItem(dialog_id, CHECKBOX_ID, APPLY_ALL_ID, 0, 0)
    #Field 1
    vs.SetBelowItem(dialog_id, CHECKBOX_ID, NAME_ID, 0, 0)
    vs.SetRightItem(dialog_id, NAME_ID, NAME_VAL, 0, 0)
    vs.SetRightItem(dialog_id, NAME_VAL, REVERT_ID, 0, 0)
    # Field 2
    vs.SetBelowItem(dialog_id, NAME_ID, MAKE_ID, 0, 0)
    vs.SetRightItem(dialog_id, MAKE_ID, MAKE_VAL, 0, 0)
    # Field 3
    vs.SetBelowItem(dialog_id, MAKE_ID, MODEL_ID, 0, 0)
    vs.SetRightItem(dialog_id, MODEL_ID, MODEL_VAL, 0, 0)
    # i of total
    vs.SetBelowItem(dialog_id, MODEL_ID, I_VAL, 0, 1)
    vs.SetRightItem(dialog_id, I_VAL, I_ID, 2, 0)
    # Buttons
    vs.SetBelowItem(dialog_id, I_VAL, PREVIOUS_ID, 0, 0)
    vs.SetRightItem(dialog_id, PREVIOUS_ID, NEXT_ID, 0, 0)

    def dialog_handler(item, data):
        nonlocal i

        if item == SETUP_ID:
            i = 0
            set_droppoint_dialog(droppoint_list[i])
        
        if item == PREVIOUS_ID:
            droppoint = droppoint_list[i]
            droppoint.is_equipment = vs.GetBooleanItem(dialog_id, CHECKBOX_ID)
            droppoint.name = vs.GetItemText(dialog_id, NAME_VAL)
            droppoint.make = vs.GetItemText(dialog_id, MAKE_VAL)
            droppoint.model = vs.GetItemText(dialog_id, MODEL_VAL)
            i -= 1
            if i < 0:
                i += num_droppoints
            set_droppoint_dialog(droppoint_list[i])

        if item == NEXT_ID:
            droppoint = droppoint_list[i]
            droppoint.is_equipment = vs.GetBooleanItem(dialog_id, CHECKBOX_ID)
            droppoint.name = vs.GetItemText(dialog_id, NAME_VAL)
            droppoint.make = vs.GetItemText(dialog_id, MAKE_VAL)
            droppoint.model = vs.GetItemText(dialog_id, MODEL_VAL)
            i += 1
            if i >= num_droppoints:
                i -= num_droppoints
            set_droppoint_dialog(droppoint_list[i])

        if item == CHECKBOX_ID:
            droppoint = droppoint_list[i]
            droppoint.is_equipment = vs.GetBooleanItem(dialog_id, CHECKBOX_ID)

            for item_id in EQUIPMENT_ITEM_IDS:
                vs.EnableItem(dialog_id, item_id, droppoint.is_equipment)

            # Ticking the box fills in Room-Model; unticking restores the drop point name
            if droppoint.is_equipment:
                vs.SetItemText(dialog_id, NAME_VAL, generate_name(droppoint))
            else:
                vs.SetItemText(dialog_id, NAME_VAL, droppoint.droppoint_name)

        if item == APPLY_ALL_ID:
            # Keep any edits to the current drop point before applying
            droppoint = droppoint_list[i]
            droppoint.is_equipment = vs.GetBooleanItem(dialog_id, CHECKBOX_ID)
            droppoint.name = vs.GetItemText(dialog_id, NAME_VAL)
            droppoint.make = vs.GetItemText(dialog_id, MAKE_VAL)
            droppoint.model = vs.GetItemText(dialog_id, MODEL_VAL)
            make_equipment = droppoint.is_equipment
            for droppoint in droppoint_list:
                if make_equipment:
                    # Existing equipment keeps its name; the rest get Room-Model
                    if not droppoint.is_equipment:
                        droppoint.is_equipment = True
                        droppoint.name = generate_name(droppoint, droppoint.model)
                else:
                    # Back to the name on the drop point record
                    droppoint.is_equipment = False
                    droppoint.name = droppoint.droppoint_name
            set_droppoint_dialog(droppoint_list[i])

        if item == REVERT_ID:
            # Toggle between the stored name (last saved by Previous/Next/Update) and Room-Model
            droppoint = droppoint_list[i]
            if vs.GetItemText(dialog_id, NAME_VAL) == droppoint.name:
                vs.SetItemText(dialog_id, NAME_VAL, generate_name(droppoint))
            else:
                vs.SetItemText(dialog_id, NAME_VAL, droppoint.name)

        if item == UPDATE_ID:
            droppoint = droppoint_list[i]
            droppoint.is_equipment = vs.GetBooleanItem(dialog_id, CHECKBOX_ID)
            droppoint.name = vs.GetItemText(dialog_id, NAME_VAL)
            droppoint.make = vs.GetItemText(dialog_id, MAKE_VAL)
            droppoint.model = vs.GetItemText(dialog_id, MODEL_VAL)

            duplicates = find_duplicate_names()
            if duplicates:
                rows = [k for k, d in enumerate(droppoint_list) if d.name in duplicates]
                duplicate_names_popup(droppoint_list, rows)
                # Back to the main dialog either way; click Update again to save.
                # -1 keeps the dialog open; nothing has been written
                set_droppoint_dialog(droppoint_list[i])
                return -1

            for droppoint in droppoint_list:
                droppoint.write()
            vs.ReDrawAll()


        if item == CANCEL_ID:
            return

    vs.RunLayoutDialog(dialog_id, dialog_handler)


    

def main():
    droppoint_list = []
    def add_droppoint(h):
        droppoint = Droppoint(h)
        droppoint_list.append(droppoint)
    active_layer_h = vs.ActLayer()
    active_layer = vs.GetLName(active_layer_h)
    vs.ForEachObject(add_droppoint, f"((L='{active_layer}') & (R IN ['CC Drop Point']))")
    # By room, then by name (numbers in numeric order, so _2 before _10; blanks last)
    droppoint_list.sort(key=lambda d: (value_sort_key(d.room), value_sort_key(d.name)))
    droppoint_dialog(droppoint_list)
    


if __name__ == "__main__":
    main()
