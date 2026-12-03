import vs
import os
from pathlib import Path

from scripts.helpers.circuits import get_circuit_prefix, collect_circuit_prefixes
from scripts.helpers.dialogs import SETUP_DIALOG_C


def get_cable_types():

    def parse_cable_type_file(file_path):
        cable_types = []
        with open(file_path, "r", encoding="utf-8-sig") as file:
            cable_types_str = file.read()
            cable_types_lines = cable_types_str.splitlines()
            for type_str in cable_types_lines:
                type_list = type_str.split('\t')
                type_dict = {
                        "Category": type_list[0],
                        "Make/Model": type_list[1],
                        "Description": type_list[2],
                        "O.D.": type_list[3]
                        }
                cable_types.append(type_dict)
        return cable_types

    cable_types = []
    version = vs.GetVersion()
    vw_year = version[0] + 1995

    file_path = (Path.home() 
                 / "Library/Application Support/Vectorworks"
                 / str(vw_year)
                 / "Libraries/Defaults/ConnectCAD/ConnectCAD_Database/CableTypes.txt"
                 )
    cable_types = parse_cable_type_file(file_path)
    file_path = (Path("/Applications")
                 / f"Vectorworks {str(vw_year)}"
                 / "Libraries/Defaults/ConnectCAD/ConnectCAD_Database/CableTypes.txt")
    cable_types += parse_cable_type_file(file_path)
    return cable_types


def main():
    HAS_HELP = False
    UPDATE = 1
    CANCEL = 2
    PULL_DOWN_ID = 1000
    TYPE_ID = 2000
    PULL_DOWN_WIDTH = 10
    TYPE_WIDTH = 10
    result = {}

    prefix_list = collect_circuit_prefixes()
    if not prefix_list:
        vs.AlrtDialog("No circuits with prefix pattern 'Prefix-' found")
        return

    cable_types = get_cable_types()
    type_names = []
    type_names.append("No Change")
    type_names.append("---")
    for cable_type in cable_types:
        type_names.append(cable_type["Make/Model"])
    type_names[2:] = sorted(type_names[2:])

    
    dialog_id = vs.CreateLayout("Add Cable Type", HAS_HELP, "Update", "Cancel")
    for i in range(len(prefix_list)):
        vs.CreateStaticText(dialog_id, PULL_DOWN_ID + i, prefix_list[i], len(prefix_list[i])+ 1)
        vs.CreatePullDownMenu(dialog_id, TYPE_ID + i, TYPE_WIDTH)
        if i == 0:
            vs.SetFirstLayoutItem(dialog_id, PULL_DOWN_ID)
            vs.SetRightItem(dialog_id, PULL_DOWN_ID, TYPE_ID, 10, 0)
        else:
            vs.SetBelowItem(dialog_id, PULL_DOWN_ID + i - 1, PULL_DOWN_ID + i, 0, 0)
            vs.SetRightItem(dialog_id, PULL_DOWN_ID + i, TYPE_ID + i, 10, 0)

    def dialog_handler(item, data):
        nonlocal result
        if item == SETUP_DIALOG_C:
            for i in range(len(prefix_list)):
                for j in range(len(type_names)):
                    vs.AddChoice(dialog_id, TYPE_ID + i, type_names[j], j)

        if item == UPDATE:
            for i in range(len(prefix_list)):
                prefix = prefix_list[i]
                new_type_index = vs.GetSelectedChoiceIndex(dialog_id, TYPE_ID + i, 0)
                if new_type_index == -1:
                    vs.AlrtDialog("Please Select a Cable Type")
                    return 0
                new_type = type_names[new_type_index]
                result[prefix] = new_type
            return 1
        if item == CANCEL:
            return 2
    
    vs.RunLayoutDialog(dialog_id, dialog_handler)
    if result: 
        def change_cable_type(h):
            nonlocal result
            prefix = get_circuit_prefix(h)
            if prefix and prefix in result and result[prefix] != "No Change":
                vs.SetRField(h, "Circuit", "Cable Type", result[prefix])
                vs.ResetObject(h)
            
        vs.ForEachObject(change_cable_type, "PON='Circuit'")
