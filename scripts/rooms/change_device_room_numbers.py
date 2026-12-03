import vs

from scripts.helpers.devices import parse_room_name, parse_room_number, change_device_room_number

PLUGIN_TYPE = 86
ROOM_TEXT_ID = 3
ROOM_ID = 4
RACK_TEXT_ID = 5
RACK_ID = 6
CHECKBOX_ID = 7


def main():

    id = vs.CreateLayout("Change Device Room Number", True, 'Update', "Cancel")
    vs.CreateStaticText(id, ROOM_TEXT_ID, "Room: ", 6)
    vs.CreateEditText(id, ROOM_ID, "Room", 40)
    vs.CreateStaticText(id, RACK_TEXT_ID, "Rack: ", 6)
    vs.CreateEditText(id, RACK_ID, "", 40)
    vs.CreateCheckBox(id, CHECKBOX_ID, "Delete Rack Location?")
    
    vs.SetFirstLayoutItem(id, ROOM_TEXT_ID)
    vs.SetRightItem(id, ROOM_TEXT_ID, ROOM_ID, 0, 0)
    vs.SetBelowItem(id, ROOM_TEXT_ID, RACK_TEXT_ID, 0, 0)
    vs.SetRightItem(id, RACK_TEXT_ID, RACK_ID, 0, 0)
    vs.SetBelowItem(id, RACK_TEXT_ID, CHECKBOX_ID, 0, 0)
    

    def callback(item: int, data: int):
        nonlocal id   

        if item == 1:
            room_name = vs.GetItemText(id, ROOM_ID)
            room_name = parse_room_name(room_name)
            room_number = parse_room_number(room_name)
            if vs.GetBooleanItem(id, CHECKBOX_ID):
                # if checked to delete, set rack to a blank string to erase the text
                rack = ''
            else:
                rack = vs.GetItemText(id, RACK_ID)
                # if the text field is blank, set rack to None so that it doesn't update
                if rack == '':
                    rack = None
            change_device_room_numbers(room_name, room_number, rack)
        if item == CHECKBOX_ID:
            if vs.GetBooleanItem(id, CHECKBOX_ID):
                vs.EnableItem(id, RACK_ID, False)
            else:
                vs.EnableItem(id, RACK_ID, True)
        else:
            pass


    result = vs.RunLayoutDialog(id, callback)

def change_device_room_numbers(name: str, num: str, rack):
    h_obj = vs.FSActLayer()
    i = 0

    if h_obj:
        while h_obj != 0:
            i += 1
            change_device_room_number(h_obj, name, num, rack)
            h_obj = vs.NextSObj(h_obj)

    else:
        vs.AlrtDialog("No object selected")

if __name__ == "__main__":
    main()
