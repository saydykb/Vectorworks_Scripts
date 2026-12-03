"""
Intended behavior:
    For each item selected, define the fields of EquipItem, then add it to the device.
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
EquipItem{
        name: NAME, 
        make: MAKE, 
        model: MODEL, 
        TextPos: C, 
        Height: get from obj, 
        Width: get from obj, 
        Depth: get from obj, 
        power: 0, 
        weight: 0, 
        width_R: non-rack, 
        heightU: ---, 
        mount: front, 
        FitToSlot: False, 
        nslots: 0, 
        room ID: , 
        rack ID: , 
        rack U: , 
        slot ID: , 
        frameUID: , 
        rackUID: , 
        halfrackpos: L, 
        user1: , 
        user2: , 
        user3: , 
        user4: , 
        user5: , 
        user6: , 
        user7: , 
        user8: , 
        FrontView: False, 
        Use Symbol: True, 
        Symbol Name: get from drop point, 
        MountOffset: 0e00', 
        SpotlightPosX: 0, 
        SpotlightPosY: 0, 
        SpotlightPosZ: 0, 
        ShowText: True, 
        HasDevice: False, 
        LinkDeviceName: False, 
        BTU Auto Calculation: True, 
        BTU: 0, 
        __RackOffsetX: 0, 
        __RackOffsetY: 0, 
        __RackOffsetZ: 0, 
        __Version: 0, 
        xRot: 0°, 
        yRot: 0°, 
        AutoSizeText: False, 
        __LayerScale: 48
    }
"""
from scripts.helpers.utils import parse_name_by_hyphen
import vs

def get_obj_record(h, rec_name: str):
    droppoint_rec_num = vs.NumRecords(h)
    for i in range(droppoint_rec_num):
        rec_h = vs.GetRecord(h, i)
        this_rec_name = vs.GetName(rec_h)
        if rec_name == this_rec_name:
            return rec_h

def write_records(h, records): # {record_name: {field: value, ...}, ...}
    for record_name, record in records.items():
        has_record = vs.Eval(h, f"(R IN ['{record_name}'])")
        if not has_record:
            vs.SetRecord(h, record_name)
        for field, value in record.items():
            vs.SetRField(h, record_name, field, value)

def set_droppoint_equipment_record(droppoint_h):
    symbol_name = vs.GetRField(droppoint_h, "CC Drop Point", "Symbol")
    if symbol_name == "":
        vs.AlrtDialog("Droppoint does not have a symbol")
        return


    dialog_id = vs.CreateLayout("Droppoint Info", False, "Update", "Cancel")

    vs.CreateStaticText(dialog_id, 10, "Name: ", -1)
    vs.CreateStaticText(dialog_id, 12, "Make: ", -1)
    vs.CreateStaticText(dialog_id, 14, "Model: ", -1)
    vs.CreateEditText(dialog_id, 11, "", 40)
    vs.CreateEditText(dialog_id, 13, "", 40)
    vs.CreateEditText(dialog_id, 15, "", 40)

    vs.SetFirstLayoutItem(dialog_id, 10)
    vs.SetBelowItem(dialog_id, 10, 12, 0, 0)
    vs.SetBelowItem(dialog_id, 12, 14, 0, 0)
    vs.SetRightItem(dialog_id, 10, 11, 0, 0)
    vs.SetRightItem(dialog_id, 12, 13, 0, 0)
    vs.SetRightItem(dialog_id, 14, 15, 0, 0)
    
    def event_handler(item, data):
        if item == 1:
            name = vs.GetRField(droppoint_h, "CC Drop Point", "Name")

            name = vs.GetItemText(dialog_id, 11)
            make = vs.GetItemText(dialog_id, 13)
            model = vs.GetItemText(dialog_id, 15)
            obj_h = vs.GetObject(symbol_name)
            height, width, depth = vs.Get3DInfo(obj_h)
            layer_h = vs.GetLayer(droppoint_h)
            layer_scale = vs.GetLScale(layer_h)

            records = {"EquipItem":  
                       {
                        "name": name, # get from dialog
                        "make": make, # get from dialog
                        "model": model, # get from dialog
                        "TextPos": "C",
                        "Height": height,         # get from obj
                        "Width": width,          # get from obj
                        "Depth": depth,          # get from obj
                        "power": "0",
                        "weight": "0",
                        "width_R": "non-rack",
                        "heightU": "---",
                        "mount": "front",
                        "FitToSlot": "False",
                        "nslots": "0",
                        "room ID": "",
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
                        "Symbol Name": symbol_name,    # get from drop point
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
                        "__LayerScale": layer_scale,
                        }
                       }
            write_records(droppoint_h, records)
        if item == 2:
            return
    vs.RunLayoutDialog(dialog_id, event_handler)

def main():
    vs.ForEachObject(set_droppoint_equipment_record, "((VSEL=TRUE) & (R IN ['CC Drop Point']))")


if __name__ == "__main__":
    main()
