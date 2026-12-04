# ---------------------
# Notes
# ---------------------
"""
Intended behavior:
    Step through the selected drop points on the active layer and rename them.
    The new name is written to the CC Drop Point record, and to the
    EquipItem record too when the drop point is an equipment item.
    Nothing is written until Update; Cancel leaves every name as it was.
"""

# ---------------------
# Imports
# ---------------------
import vs

DROPPOINT_RECORD = "CC Drop Point"
EQUIP_RECORD = "EquipItem"


# ---------------------
# Droppoint Name Class
# ---------------------
class DroppointName:
    def __init__(self, h):
        self.handle = h
        self.is_equipment = vs.Eval(h, f"(R IN ['{EQUIP_RECORD}'])") != 0
        self.symbol_name = vs.GetRField(h, DROPPOINT_RECORD, "Symbol")
        if self.is_equipment:
            self.old_name = vs.GetRField(h, EQUIP_RECORD, "name")
            self.room = vs.GetRField(h, EQUIP_RECORD, "room ID")
        else:
            self.old_name = vs.GetRField(h, DROPPOINT_RECORD, "Name")
            self.room = vs.GetRField(h, DROPPOINT_RECORD, "RoomID")
        self.name = self.old_name

    def write(self):
        if self.name == self.old_name:
            return
        vs.SetRField(self.handle, DROPPOINT_RECORD, "Name", self.name)
        if self.is_equipment:
            vs.SetRField(self.handle, EQUIP_RECORD, "name", self.name)
        vs.ResetObject(self.handle)


# ---------------------
# Rename Dialog
# ---------------------
def rename_dialog(droppoint_list):

    # Constants
    SETUP_ID = 12255
    UPDATE_ID = 1
    CANCEL_ID = 2
    OLD_NAME_ID = 4
    OLD_NAME_VAL = 5
    IMAGE_ID = 6
    TYPE_ID = 7
    TYPE_VAL = 8
    ROOM_ID = 9
    ROOM_VAL = 10
    NAME_ID = 11
    NAME_VAL = 12
    I_VAL = 13
    I_ID = 14
    PREVIOUS_ID = 15
    NEXT_ID = 16
    REVERT_ID = 17

    # Variables
    i = 0
    num_droppoints = len(droppoint_list)

    if num_droppoints == 0:
        vs.AlrtDialog("No drop points selected on the active layer.")
        return

    # Helper Functions
    def show(droppoint: DroppointName):
        vs.SetControlText(dialog_id, OLD_NAME_VAL, droppoint.old_name)
        vs.UpdateSymbolDisplayControl(dialog_id, IMAGE_ID, droppoint.symbol_name, 0, 2)
        vs.SetControlText(dialog_id, TYPE_VAL, "Equipment item" if droppoint.is_equipment else "Drop point")
        vs.SetControlText(dialog_id, ROOM_VAL, droppoint.room)
        vs.SetItemText(dialog_id, NAME_VAL, droppoint.name)
        vs.SetControlText(dialog_id, I_VAL, f"{i+1}")

    def save_current():
        droppoint_list[i].name = vs.GetItemText(dialog_id, NAME_VAL)

    dialog_id = vs.CreateLayout("Rename Drop Points", False, "Update", "Cancel")
    vs.CreateStaticText(dialog_id, OLD_NAME_ID, "Old Name: ", 10)
    vs.CreateStaticText(dialog_id, OLD_NAME_VAL, "", 30)
    vs.CreateSymbolDisplayControl(dialog_id, IMAGE_ID, "", 100, 100, 20, 0, 2)
    vs.CreateStaticText(dialog_id, TYPE_ID, "Type: ", 10)
    vs.CreateStaticText(dialog_id, TYPE_VAL, "", 30)
    vs.CreateStaticText(dialog_id, ROOM_ID, "Room: ", 10)
    vs.CreateStaticText(dialog_id, ROOM_VAL, "", 30)
    vs.CreateStaticText(dialog_id, NAME_ID, "New Name: ", 10)
    vs.CreateEditText(dialog_id, NAME_VAL, "", 40)
    vs.CreatePushButton(dialog_id, REVERT_ID, "Revert")
    # Fixed width so the count isn't clipped when it grows past one digit
    vs.CreateStaticText(dialog_id, I_VAL, f"{i+1}", len(str(num_droppoints)) + 1)
    vs.CreateStaticText(dialog_id, I_ID, f" of {num_droppoints}", -1)
    vs.CreatePushButton(dialog_id, PREVIOUS_ID, "Previous")
    vs.CreatePushButton(dialog_id, NEXT_ID, "Next")

    # Old Name
    vs.SetFirstLayoutItem(dialog_id, OLD_NAME_ID)
    vs.SetRightItem(dialog_id, OLD_NAME_ID, OLD_NAME_VAL, 0, 0)
    # Image
    vs.SetBelowItem(dialog_id, OLD_NAME_ID, IMAGE_ID, 0, 0)
    # Type
    vs.SetBelowItem(dialog_id, IMAGE_ID, TYPE_ID, 0, 0)
    vs.SetRightItem(dialog_id, TYPE_ID, TYPE_VAL, 0, 0)
    # Room
    vs.SetBelowItem(dialog_id, TYPE_ID, ROOM_ID, 0, 0)
    vs.SetRightItem(dialog_id, ROOM_ID, ROOM_VAL, 0, 0)
    # New Name
    vs.SetBelowItem(dialog_id, ROOM_ID, NAME_ID, 0, 0)
    vs.SetRightItem(dialog_id, NAME_ID, NAME_VAL, 0, 0)
    vs.SetRightItem(dialog_id, NAME_VAL, REVERT_ID, 0, 0)
    # i of total
    vs.SetBelowItem(dialog_id, NAME_ID, I_VAL, 0, 1)
    vs.SetRightItem(dialog_id, I_VAL, I_ID, 2, 0)
    # Buttons
    vs.SetBelowItem(dialog_id, I_VAL, PREVIOUS_ID, 0, 0)
    vs.SetRightItem(dialog_id, PREVIOUS_ID, NEXT_ID, 0, 0)

    def dialog_handler(item, data):
        nonlocal i

        if item == SETUP_ID:
            i = 0
            show(droppoint_list[i])

        if item == PREVIOUS_ID:
            save_current()
            i = (i - 1) % num_droppoints
            show(droppoint_list[i])

        if item == NEXT_ID:
            save_current()
            i = (i + 1) % num_droppoints
            show(droppoint_list[i])

        if item == REVERT_ID:
            vs.SetItemText(dialog_id, NAME_VAL, droppoint_list[i].old_name)

        if item == UPDATE_ID:
            save_current()
            for droppoint in droppoint_list:
                droppoint.write()
            vs.ReDrawAll()

    vs.RunLayoutDialog(dialog_id, dialog_handler)


def main():
    droppoint_list = []

    def add_droppoint(h):
        droppoint_list.append(DroppointName(h))

    active_layer = vs.GetLName(vs.ActLayer())
    vs.ForEachObject(add_droppoint, f"((L='{active_layer}') & (SEL=TRUE) & (R IN ['{DROPPOINT_RECORD}']))")
    rename_dialog(droppoint_list)


if __name__ == "__main__":
    main()
