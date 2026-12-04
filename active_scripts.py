import vs
import sys
from CustomDropdownDialog import CustomDropdownDialog

# Devices and equipment
from scripts.devices.create_devices_from_equipment import main as create_devices_from_equipment
from scripts.devices.align_device_sockets import main as align_device_sockets
from scripts.devices.sync_device_equipment_records import main as sync_device_records
from scripts.devices.find_device_symbols import main as find_device_symbols

# Circuits and cables
from scripts.circuits.change_cable_prefix import main as change_circuit_prefix
from scripts.circuits.change_cable_type import main as change_cable_type
from scripts.circuits.cable_length import CableLengthDropdownDialog

# Rooms and locations
from scripts.rooms.change_device_room_numbers import main as change_device_room_numbers
from scripts.rooms.sync_device_with_location import main as sync_room_numbers

# Panels
from scripts.panels.prep_panel import main as prep_panel

# Debugging
from scripts.debug.get_info import get_info
from scripts.debug.inspect_selected import main as inspect_selected

# General
from scripts.general.change_class_tool import main as change_class_tool

# Records
from scripts.equipment.make_droppoint_EquipItem import main as make_droppoint_EquipItem
from scripts.equipment.rename_droppoints import main as rename_droppoints

def main():
    dropdown = MainDropdownDialog()
    dropdown.add_choice("Change Room Numbers", lambda: change_device_room_numbers())
    dropdown.add_choice("Change Circuit Prefix", lambda: change_circuit_prefix())
    dropdown.add_choice("Change Cable Type", lambda: change_cable_type())
    dropdown.add_choice("Sync Room Numbers", lambda: sync_room_numbers())
    dropdown.add_choice("Sync Records", lambda: sync_device_records())
    dropdown.add_choice("Calculate Cable Length", lambda: CableLengthDropdownDialog().run())
    dropdown.add_choice("Deselect not Circuit", lambda: vs.DSelectObj("INSYMBOL & INVIEWPORT & (PON<>'Circuit')"))
    dropdown.add_choice("Deselect not Device", lambda: vs.DSelectObj("INSYMBOL & INVIEWPORT & (PON<>'Device')"))
    dropdown.add_choice("Deselect not Equipment", lambda: vs.DSelectObj("INSYMBOL & INVIEWPORT & (PON<>'EquipItem')"))
    dropdown.add_choice("Create Devices From Equipment", lambda: create_devices_from_equipment())
    dropdown.add_choice("Align Sockets on Selected Devices", lambda: align_device_sockets())
# "Renumber adapter Sockets" works but is not needed; it is in archive/change_adapter_socket.py
    dropdown.add_choice("Get Info", lambda: get_info())
    dropdown.add_choice("Inspect Selected (writes inspect_output.txt)", lambda: inspect_selected())
    dropdown.add_choice("Find Equipment/Device Symbols", lambda: find_device_symbols())
    dropdown.add_choice("Prep Panel", lambda: prep_panel())
    dropdown.add_choice("Change Class Tool", lambda: change_class_tool())
    dropdown.add_choice("Droppoint to EquipItem", lambda: make_droppoint_EquipItem())
    dropdown.add_choice("Rename Drop Points", lambda: rename_droppoints())
    dropdown.run()

class MainDropdownDialog(CustomDropdownDialog):
    def __init__(self):
        super().__init__("Run Process:", "Run")
        self.run_dict = {}
        


    def add_choice(self, choice: str, choice_func):
        # add choice func as a lambda function. lambda: Class().func()
        self.choices.append(choice)
        self.run_dict[choice] = choice_func

    def run_choice(self, selected_index, selected_text):
        if selected_index == -1:
            vs.AlrtDialog("No valid choice selected")
        else: self.run_dict[selected_text]()

    def add_choices(self):
        pass
