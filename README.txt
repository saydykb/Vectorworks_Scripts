VECTORWORKS SCRIPTS
===================

Custom Python scripts for Vectorworks / ConnectCAD, run from a single
"Run Process" dropdown menu, and editable without restarting Vectorworks.


WHY THIS EXISTS
---------------
Vectorworks caches a script the first time it sees it and keeps running the
cached copy, so edits do not show up until Vectorworks is restarted (which
takes minutes). A script does not even have to run successfully to be cached,
so a bug can get stuck in the cache. Developer mode is meant to fix this but
does not work reliably, and imports from the Resource Manager are awkward.

This setup avoids all of that: the only script stored in Vectorworks is
main.py. Every other script lives in this folder and is reloaded fresh on
every run, so you can edit a file and run it again straight away.


SETUP
-----
1. Copy main.py into a Python script in the Resource Manager and run it.
2. The first run creates ~/Documents/Vectorworks_Scripts with
   active_scripts.py and CustomDropdownDialog.py if they are missing.
3. Put your scripts in that folder (see FOLDER LAYOUT; subfolders are fine).
4. Run the main.py script in Vectorworks to open the "Run Process" menu.


FOLDER LAYOUT
-------------
main.py, active_scripts.py, CustomDropdownDialog.py
                     The framework. main.py looks for the other two by fixed
                     path, so these must stay at the top of the folder.
scripts/             Everything in the Run Process menu, by topic:
    helpers/         shared functions used by several scripts
    devices/         ConnectCAD devices and equipment items
    circuits/        circuits and cables
    rooms/           room numbers and device locations
    panels/          panel drawings
    general/         classes and other general tools
    debug/           tools for finding out how objects are stored
archive/             Scripts that work but are not in the menu or not used.

Every folder under scripts/ (including scripts/helpers/) has an __init__.py so Python
treats it as a package. Debug output files (inspect_output.txt,
create_devices_log.txt) are written to the top of the folder.


HOW IT FITS TOGETHER
--------------------
main.py
    The only script stored in Vectorworks. It adds this folder to Python's
    import path, unloads every module previously loaded from this folder
    (so edits are picked up), then loads active_scripts.py and runs it.

active_scripts.py
    Builds the "Run Process" dropdown. To add a script:
        1. Put the script in the right scripts/ subfolder and import it at
           the top, e.g.
               from scripts.devices.my_script import main as my_script
        2. Add a menu entry in main():
               dropdown.add_choice("Menu Text", lambda: my_script())
           For a class-based script use lambda: MyClass().run()

CustomDropdownDialog.py
    Base class for a dialog with one dropdown. Subclass it and override:
        add_choices()  - gather data and fill self.choices with the options.
                         Also a good place to collect anything run_choice
                         needs (e.g. a dict of totals per option).
        run_choice(selected_index, selected_text)
                       - do the work for the chosen option.
    Calling run() runs add_choices(), shows the dropdown, then calls
    run_choice() with the selection. active_scripts.py and
    scripts/circuits/cable_length.py are both built on it.

scripts/helpers/
    Shared functions used by several scripts (see HELPER MODULES below).
    Import them as e.g.  from scripts.helpers.utils import dim


MENU FUNCTIONS
--------------
Change Room Numbers  (scripts/rooms/change_device_room_numbers.py)
    Works on the SELECTED devices. Asks for a room (e.g. "101-Lobby"), an
    optional rack, and a "Delete Rack Location?" checkbox. For each device it:
      - sets the location room to the room name (spaces removed),
      - replaces the part of the device name before the first "-" with the
        room number, and sets the Display Tag to the new name,
      - sets the rack (and rebuilds the rack location text) if one was
        entered, clears it if the checkbox is ticked, otherwise leaves it.
    Entering "Room" as the room clears the room and rack.

Change Circuit Prefix  (scripts/circuits/change_cable_prefix.py)
    Lists every circuit prefix in the drawing (the part of the circuit number
    before the first "-"). Pick one and type a replacement; every circuit with
    that prefix is renumbered, e.g. CTL-005 -> C-005.

Change Cable Type  (scripts/circuits/change_cable_type.py)
    Shows one dropdown per circuit prefix, listing the ConnectCAD cable types
    (read from CableTypes.txt in both the user and application ConnectCAD
    databases for the running Vectorworks version). Every circuit with that
    prefix gets the chosen cable type; "No Change" leaves a prefix alone.

Sync Room Numbers  (scripts/rooms/sync_device_with_location.py)
    Uses two layers: "Schematic_Outline" and "Schematic".
      - On Schematic_Outline it finds every rectangle / polygon / polyline
        and the text inside it, which must read "Room#-RoomName" (e.g.
        "101-Lobby").
      - Every device on Schematic whose centre is inside that shape gets the
        same changes as Change Room Numbers: room number prefix on the name
        and Display Tag, room name in the location.

Sync Records  (scripts/devices/sync_device_equipment_records.py)
    Makes each Equipment Item and the devices linked to it carry the same
    custom records and field values.
      1. Collects every Equipment Item, its linked devices
         (CC_GetEquipmentItem) and all their ordinary records. Nothing is
         changed yet. The Device / EquipItem plug-in records are not synced.
      2. If any field has different values within a group, a dialog lists the
         conflicts. Select a row, then pick the value to keep from the
         "Keep value" dropdown (values are sorted: numbers, then text, then
         blanks). "Currently on" shows which objects hold that value. The
         equipment item's value is selected by default; buttons can set every
         conflict to the equipment value or the most common value.
      3. Apply: missing records are attached and every object in the group
         gets the chosen / shared values. Cancel changes nothing.

Calculate Cable Length  (scripts/circuits/cable_length.py)
    Lists every cable type used by circuits. Pick one to see the total
    calculated cable length of all circuits using it.

Deselect not Circuit / Deselect not Device / Deselect not Equipment
    (built into active_scripts.py)
    Deselects everything that is not a Circuit, Device or Equipment Item,
    leaving only that kind of object selected. Handy before running scripts
    that work on the selection.

Create Devices From Equipment  (scripts/devices/create_devices_from_equipment.py)
    Creates a schematic device for every Equipment Item.
      - Asks which design layer to place them on (defaults to "Schematic").
      - Each device is 2.5" wide, built from a CC-Device-Graphics rectangle
        with CC_DeviceFromShape, and named (Name and Display Tag) after its
        equipment item.
      - Sockets are created from the equipment's device definition (the
        "Socket groups" data on its symbol): inputs on the left edge, outputs
        on the right, the first 3/4" below the top and then every 1/4". The
        device is made tall enough to fit them.
      - Devices are laid out in rows of 8 below anything already on the layer.
      - Equipment that already has a device with the same name on that layer
        is skipped, so it is safe to run again.
    Settings (sizes, gaps, class, layer) are at the top of the file. Set
    WRITE_LOG = True to write create_devices_log.txt with details per item.

Align Sockets on Selected Devices  (scripts/devices/align_device_sockets.py)
    For each SELECTED device, puts its sockets in the standard layout:
    inputs on the left edge, outputs on the right (bidirectional sockets
    follow their Orientation), the first 3/4" below the top of the device
    and then every 1/4", keeping their current top-to-bottom order. Sockets
    already in place are not touched. Create Devices From Equipment uses the
    same function.

Get Info  (scripts/debug/get_info.py)
    Shows the type number, plug-in name and parent type of the first
    selected object. Quick check of what an object is.

Inspect Selected  (scripts/debug/inspect_selected.py)
    Debug tool. Writes everything about the selected objects to
    inspect_output.txt at the top of the folder: type, class, location, every record
    and field value (JSON pretty-printed), and everything nested inside
    groups, plug-in objects and symbols. Use it to find how ConnectCAD stores
    something before scripting it.

Find Equipment/Device Symbols  (scripts/devices/find_device_symbols.py)
    Checks every symbol in the current file and writes
    "<file name> - symbol report.csv" to ~/Documents with each symbol's
    folder, type (2D / 3D / hybrid), whether it has a ConnectCAD device
    definition, make, model and records. The alert lists the 3D / hybrid
    symbols that have a device definition (usable as equipment + device).

Prep Panel  (scripts/panels/prep_panel.py)
    In-house helper that converts the graphics of a panel drawing so it is
    ready to use in Lightwright. Works on the SELECTED objects on the active
    layer:
      - Ungroups everything, including nested groups.
      - Puts all text in class CC-Panel-Text, polylines that are in class
        "None" in CC-Panel-Line, and rectangles that are in class "None" in
        CC-Panel-Outline, and sets their pen colour to "by class". The
        classes are created if they don't exist.
      - Replaces every connector symbol (name starting with "con_") with the
        punchout_D-SeriesBlank symbol, or punchout_D-SeriesBlank_rotated when
        the original's name contains "rotated", keeping its position,
        rotation and class.
    Both punchout symbol definitions must already be in the file; if either
    is missing, no symbols are replaced (the class changes still happen).
    An alert reports how many objects of each kind were changed.

Change Class Tool  (scripts/general/change_class_tool.py)
    Pick a class from the class dropdown and click "Use". Then click
    objects one at a time; each one clicked is moved into that class.
    Click empty space to finish.
      - Picks whatever the Selection tool would pick at that spot, so a
        background shape, sheet border or viewport under the click counts as
        an object and will be re-classed. Objects in hidden or locked
        classes/layers can't be picked.
      - Plug-in objects (e.g. ConnectCAD devices) are reset after the change
        so they redraw.
    Finish by clicking empty space, NOT Esc. Esc cancels the pick without
    telling the script, and Vectorworks then refuses to run further scripts
    until it is restarted.

Not in the menu (archive/):
    change_adapter_socket.py - renames sockets inside the selected adapters
        to "PortNN" with tag "NN" (works, but not currently needed).
    device_collection.py - files device symbols into folders by make (not
        currently used).
    logger.py - small helper that shows accumulating messages with
        vs.Message (not currently used).


HELPER MODULES (scripts/helpers/)
---------------------------------
scripts/helpers/dialogs.py
    SETUP_DIALOG_C, SETDOWN_DIALOG_C, OK_BTN_ID, CANCEL_BTN_ID
        Event / button ids used by Layout Manager dialog handlers.

scripts/helpers/utils.py
    output_path(filename)
                         Path for a debug/output file at the top of the
                         scripts folder.
    dim(text)            Converts a dimension string such as '2.5"' or
                         '3/4"' to document units.
    parse_name_by_hyphen(text, n)
                         The part just before the n-th hyphen:
                         ('101-room-rack', 2) -> 'room'. '' if there
                         are fewer than n parts.
    value_sort_key(value)
                         Sort key: numbers by value, text alphabetically
                         (with "Rack 2" before "Rack 10"), blanks last.

scripts/helpers/records.py
    obj_key(h)           Stable key for an object (its UUID); handles are
                         not reliable dictionary keys.
    get_record_names(h)  Names of all records attached to an object or
                         symbol definition.
    is_user_record(rec, excluded)
                         True for an ordinary record (not a plug-in record
                         and not in the excluded list).
    read_records(h, excluded)
                         All ordinary records on an object as
                         {record: {field: value}}.
    get_param_fields(h)  The object's plug-in (parametric) record name and
                         its field names.
    get_record_name(h, record)
                         An object's name from its plug-in record's "name"
                         or "tag" field, falling back to the object name.
                         Shows one alert per run if no name can be found.

scripts/helpers/devices.py
    DEVICE_RECORD, EQUIP_RECORD, SOCKET_RECORD, DEVICE_CRITERIA, EQUIP_CRITERIA
                         ConnectCAD plug-in names and search criteria.
    collect_equipment()  Every Equipment Item with its name.
    verify_device(h, type, record)
                         True if the object is that type and has that record.
    parse_room_name(text)
                         "101-Lobby-East" -> "101-Lobby".
    parse_room_number(text)
                         "101-Lobby" -> "101".
    change_device_room_number(h, name, number, rack)
                         The device update used by both room-number menus.

scripts/helpers/circuits.py
    get_circuit_prefix(h)
                         Part of a circuit number before the first "-".
    collect_circuit_prefixes()
                         Sorted list of every prefix in the drawing.

scripts/helpers/sockets.py
    How ConnectCAD stores sockets (found by testing):
      - A device's first child is a group holding its real contents (body
        shape, label, sockets). ConnectCAD rebuilds everything after that
        group from it, so sockets must be added to / moved in that group;
        anything else is removed when the script ends. SetParent into a
        device is not allowed; CreateDuplicateObject into the group works.
      - An equipment item's sockets are JSON in the "Socket groups" field of
        the "ConnectCAD Device Definition" record on its symbol.
    socket_y(top, index), body_height_for(count)
                         The 3/4" + 1/4" socket layout.
    socket_side(type, orientation, ...)
                         Left for IN, right for OUT, orientation for IO.
    socket_container(device)
                         The device's first group (where sockets live).
    device_parts(device), device_body(device)
                         A device's sockets and body shape, and the body's
                         edges in device coordinates.
    socket_definition_sources(equip), equipment_socket_groups(equip)
                         Where an equipment item's socket JSON can be read
                         from, and the parsed socket groups.
    expand_socket_groups(groups), count_per_side(specs)
                         One entry per socket (qty > 1 becomes name_1,
                         name_2, ...) and how many go on each side.
    create_socket(device, spec, x, y), add_sockets(device, specs)
                         Create sockets inside a device at their positions.

