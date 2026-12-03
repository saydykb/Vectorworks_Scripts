"""
Sync Device <-> Equipment Item records.

Workflow
    1. Collect   - find every Equipment Item and the Devices linked to it, and read
                   every (non-plugin) record/field value on each of them. Nothing in
                   the drawing is modified during this step.
    2. Resolve   - for every field where the equipment item and its devices disagree,
                   show a dialog that lets the user pick which value to keep.
    3. Apply     - after the dialog closes with "Apply", attach any missing records
                   and write the chosen/shared values to the equipment item and all of
                   its devices. "Cancel" leaves the drawing untouched.
"""
import vs

from scripts.helpers.dialogs import SETUP_DIALOG_C, OK_BTN_ID
from scripts.helpers.devices import DEVICE_RECORD, EQUIP_RECORD, DEVICE_CRITERIA, EQUIP_CRITERIA
from scripts.helpers.records import get_record_name, obj_key, read_records
from scripts.helpers.utils import value_sort_key


NO_COPY = [DEVICE_RECORD, EQUIP_RECORD]   # records that are never synced

BLANK_LABEL = "<blank>"

# Which plug-in record the display name is read from, keyed by is_equipment
NAME_RECORDS = {True: EQUIP_RECORD, False: DEVICE_RECORD}


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------
class Member:
    """An equipment item or device taking part in a sync group."""

    def __init__(self, handle, is_equipment):
        self.handle = handle
        self.is_equipment = is_equipment
        self.name = (get_record_name(handle, NAME_RECORDS[is_equipment])
                     or ("(unnamed equipment)" if is_equipment else "(unnamed device)"))
        # { rec_name: { fld_name: value } } as read from the drawing
        self.records = {}

    @property
    def label(self):
        return f"{self.name} (Equipment)" if self.is_equipment else self.name


class SyncGroup:
    """One equipment item plus every device linked to it."""

    def __init__(self, equipment):
        self.equipment = equipment
        self.devices = []
        # { rec_name: [fld_name, ...] } preserving field order
        self.record_fields = {}

    @property
    def members(self):
        return [self.equipment] + self.devices


class Conflict:
    """A single field that has more than one distinct value inside a group."""

    def __init__(self, group, rec_name, fld_name, values):
        self.group = group
        self.rec_name = rec_name
        self.fld_name = fld_name
        # list of (value, [Member, ...]) - distinct values with the members holding them,
        # sorted so the dropdown and "Other Values" column list them in order
        self.values = sorted(values, key=lambda vh: value_sort_key(vh[0]))
        self.selected = self.default_index()

    def default_index(self):
        # Prefer the equipment item's value, otherwise the most common value.
        for i, (_, holders) in enumerate(self.values):
            if any(m.is_equipment for m in holders):
                return i
        return self.most_common_index()

    def most_common_index(self):
        best = 0
        for i, (_, holders) in enumerate(self.values):
            if len(holders) > len(self.values[best][1]):
                best = i
        return best

    @property
    def selected_value(self):
        return self.values[self.selected][0]


# ---------------------------------------------------------------------------
# Step 1: collect
# ---------------------------------------------------------------------------
def read_member_records(member, group):
    """Read every syncable record/field value attached to the member."""
    member.records = read_records(member.handle, NO_COPY)
    for rec_name, fields in member.records.items():
        field_order = group.record_fields.setdefault(rec_name, [])
        for fld_name in fields:
            if fld_name not in field_order:
                field_order.append(fld_name)


def collect_groups():
    groups = {}  # { equip_key: SyncGroup }

    def add_equipment(h):
        key = obj_key(h)
        if key not in groups:
            groups[key] = SyncGroup(Member(h, True))

    vs.ForEachObject(add_equipment, EQUIP_CRITERIA)

    seen_devices = set()

    def add_device(h):
        dev_key = obj_key(h)
        if dev_key in seen_devices:
            return
        h_equip = vs.CC_GetEquipmentItem(h)
        if not h_equip:
            return
        group = groups.get(obj_key(h_equip))
        if group is None:
            return
        seen_devices.add(dev_key)
        group.devices.append(Member(h, False))

    vs.ForEachObject(add_device, DEVICE_CRITERIA)

    # Only groups with linked devices need syncing
    result = [g for g in groups.values() if g.devices]
    for group in result:
        for member in group.members:
            read_member_records(member, group)
    return result


def find_conflicts(groups):
    """Return every field that has more than one distinct value within a group."""
    conflicts = []
    for group in groups:
        for rec_name, field_order in group.record_fields.items():
            for fld_name in field_order:
                values = []  # [(value, [members])]
                for member in group.members:
                    fields = member.records.get(rec_name)
                    if fields is None or fld_name not in fields:
                        continue  # record not attached - it will inherit the value
                    value = fields[fld_name]
                    for existing_value, holders in values:
                        if existing_value == value:
                            holders.append(member)
                            break
                    else:
                        values.append((value, [member]))
                if len(values) > 1:
                    conflicts.append(Conflict(group, rec_name, fld_name, values))
    return conflicts


# ---------------------------------------------------------------------------
# Step 2: resolve conflicts dialog
# ---------------------------------------------------------------------------
def display_value(value):
    return value if value != "" else BLANK_LABEL


def holders_text(holders, limit=4):
    names = [m.label for m in holders]
    if len(names) > limit:
        names = names[:limit] + [f"+{len(names) - limit} more"]
    return ", ".join(names)


def resolve_conflicts(conflicts):
    """
    Show the conflict dialog. Each conflict's `selected` attribute is updated in
    place. Returns True if the user clicked Apply, False if cancelled.
    """
    LB_ID = 3
    VALUE_LABEL_ID = 4
    VALUE_MENU_ID = 5
    USE_EQUIP_BTN_ID = 6
    USE_COMMON_BTN_ID = 7
    STATUS_ID = 8
    HOLDERS_ID = 9
    NO_IMAGE = -1

    COL_EQUIP, COL_RECORD, COL_FIELD, COL_KEEP, COL_OPTIONS = range(5)

    current = 0  # index of the conflict shown in the value menu

    dialog_id = vs.CreateResizableLayout(
        "Resolve Record Conflicts",
        False,
        "Apply",
        "Cancel",
        True,
        True,
    )

    vs.CreateStaticText(
        dialog_id, STATUS_ID,
        f"{len(conflicts)} conflicting field(s) found. Select a row, then choose the value to keep.",
        -1,
    )
    vs.CreateLB(dialog_id, LB_ID, 110, 16)
    vs.CreateStaticText(dialog_id, VALUE_LABEL_ID, "Keep value:", -1)
    vs.CreatePullDownMenu(dialog_id, VALUE_MENU_ID, 60)
    vs.CreateStaticText(dialog_id, HOLDERS_ID, "", 90)
    vs.CreatePushButton(dialog_id, USE_EQUIP_BTN_ID, "Use Equipment Values for All")
    vs.CreatePushButton(dialog_id, USE_COMMON_BTN_ID, "Use Most Common Values for All")

    vs.SetFirstLayoutItem(dialog_id, STATUS_ID)
    vs.SetBelowItem(dialog_id, STATUS_ID, LB_ID, 0, 4)
    vs.SetBelowItem(dialog_id, LB_ID, VALUE_LABEL_ID, 0, 8)
    vs.SetRightItem(dialog_id, VALUE_LABEL_ID, VALUE_MENU_ID, 4, 0)
    vs.SetBelowItem(dialog_id, VALUE_LABEL_ID, HOLDERS_ID, 0, 4)
    vs.SetBelowItem(dialog_id, HOLDERS_ID, USE_EQUIP_BTN_ID, 0, 10)
    vs.SetRightItem(dialog_id, USE_EQUIP_BTN_ID, USE_COMMON_BTN_ID, 10, 0)

    vs.SetEdgeBinding(dialog_id, STATUS_ID, True, True, True, False)
    vs.SetEdgeBinding(dialog_id, LB_ID, True, True, True, True)
    vs.SetEdgeBinding(dialog_id, VALUE_LABEL_ID, True, False, False, True)
    vs.SetEdgeBinding(dialog_id, VALUE_MENU_ID, True, True, False, True)
    vs.SetEdgeBinding(dialog_id, HOLDERS_ID, True, True, False, True)
    vs.SetEdgeBinding(dialog_id, USE_EQUIP_BTN_ID, True, False, False, True)
    vs.SetEdgeBinding(dialog_id, USE_COMMON_BTN_ID, True, False, False, True)

    # --- helpers -----------------------------------------------------------
    def set_row(row):
        c = conflicts[row]
        vs.SetLBItemInfo(dialog_id, LB_ID, row, COL_EQUIP, c.group.equipment.name, NO_IMAGE)
        vs.SetLBItemInfo(dialog_id, LB_ID, row, COL_RECORD, c.rec_name, NO_IMAGE)
        vs.SetLBItemInfo(dialog_id, LB_ID, row, COL_FIELD, c.fld_name, NO_IMAGE)
        vs.SetLBItemInfo(dialog_id, LB_ID, row, COL_KEEP, display_value(c.selected_value), NO_IMAGE)
        others = [display_value(v) for i, (v, _) in enumerate(c.values) if i != c.selected]
        vs.SetLBItemInfo(dialog_id, LB_ID, row, COL_OPTIONS, " | ".join(others), NO_IMAGE)

    def build_list():
        vs.InsertLBColumn(dialog_id, LB_ID, COL_EQUIP, "Equipment", 160)
        vs.InsertLBColumn(dialog_id, LB_ID, COL_RECORD, "Record", 140)
        vs.InsertLBColumn(dialog_id, LB_ID, COL_FIELD, "Field", 140)
        vs.InsertLBColumn(dialog_id, LB_ID, COL_KEEP, "Keep Value", 170)
        vs.InsertLBColumn(dialog_id, LB_ID, COL_OPTIONS, "Other Values", 220)
        # Row index == conflict index, so sorting must stay off.
        vs.EnableLBSorting(dialog_id, LB_ID, False)
        vs.EnableLBSingleLineSelection(dialog_id, LB_ID, True)
        for row in range(len(conflicts)):
            vs.InsertLBItem(dialog_id, LB_ID, row, conflicts[row].group.equipment.name)
            set_row(row)

    def update_holders():
        c = conflicts[current]
        _, holders = c.values[c.selected]
        vs.SetItemText(dialog_id, HOLDERS_ID, f"Currently on: {holders_text(holders, 8)}")

    def show_conflict(row):
        nonlocal current
        current = row
        c = conflicts[row]
        vs.DeleteAllItems(dialog_id, VALUE_MENU_ID)
        for i, (value, _) in enumerate(c.values):
            vs.AddChoice(dialog_id, VALUE_MENU_ID, display_value(value), i)
        vs.SelectChoice(dialog_id, VALUE_MENU_ID, c.selected, True)
        update_holders()

    def apply_to_all(pick):
        for row, c in enumerate(conflicts):
            c.selected = pick(c)
            set_row(row)
        show_conflict(current)

    # --- event handler -----------------------------------------------------
    def dialog_handler(item, data):
        if item == SETUP_DIALOG_C:
            build_list()
            vs.SetLBSelection(dialog_id, LB_ID, 0, 0, True)
            show_conflict(0)

        elif item == LB_ID:
            success, _event, row, _col = vs.GetLBEventInfo(dialog_id, LB_ID)
            if success and 0 <= row < len(conflicts) and row != current:
                show_conflict(row)

        elif item == VALUE_MENU_ID:
            index, _text = vs.GetSelectedChoiceInfo(dialog_id, VALUE_MENU_ID, 0)
            if 0 <= index < len(conflicts[current].values):
                conflicts[current].selected = index
                set_row(current)
                update_holders()

        elif item == USE_EQUIP_BTN_ID:
            apply_to_all(lambda c: c.default_index())

        elif item == USE_COMMON_BTN_ID:
            apply_to_all(lambda c: c.most_common_index())



    result = vs.RunLayoutDialog(dialog_id, dialog_handler)
    return result == OK_BTN_ID


# ---------------------------------------------------------------------------
# Step 3: apply
# ---------------------------------------------------------------------------
def build_targets(groups, conflicts):
    """
    Work out the final value for every field in every group.
    Returns { id(group): { rec_name: { fld_name: value } } }.
    """
    chosen = {(id(c.group), c.rec_name, c.fld_name): c.selected_value for c in conflicts}
    targets = {}
    for group in groups:
        group_targets = {}
        for rec_name, field_order in group.record_fields.items():
            rec_targets = {}
            for fld_name in field_order:
                key = (id(group), rec_name, fld_name)
                if key in chosen:
                    rec_targets[fld_name] = chosen[key]
                    continue
                # No conflict: use the single value held by whoever has it
                for member in group.members:
                    fields = member.records.get(rec_name)
                    if fields is not None and fld_name in fields:
                        rec_targets[fld_name] = fields[fld_name]
                        break
            group_targets[rec_name] = rec_targets
        targets[id(group)] = group_targets
    return targets


def apply_changes(groups, conflicts):
    targets = build_targets(groups, conflicts)
    stats = {"records_added": 0, "fields_set": 0, "objects_changed": 0}

    for group in groups:
        group_targets = targets[id(group)]
        for member in group.members:
            h = member.handle
            changed = False
            for rec_name, rec_targets in group_targets.items():
                current = member.records.get(rec_name)
                if current is None:
                    vs.SetRecord(h, rec_name)
                    stats["records_added"] += 1
                    changed = True
                    current = {}
                for fld_name, value in rec_targets.items():
                    if fld_name in current and current[fld_name] == value:
                        continue
                    vs.SetRField(h, rec_name, fld_name, value)
                    stats["fields_set"] += 1
                    changed = True
            if changed:
                vs.ResetObject(h)
                stats["objects_changed"] += 1
    return stats


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    # 1. Collect (read only)
    groups = collect_groups()
    if not groups:
        vs.AlrtDialog("No Equipment Items with linked Devices were found.")
        return

    conflicts = find_conflicts(groups)

    # 2. Resolve
    if conflicts:
        if not resolve_conflicts(conflicts):
            vs.AlrtDialog("Sync cancelled. No changes were made.")
            return

    # 3. Apply
    stats = apply_changes(groups, conflicts)
    vs.ReDrawAll()

    if stats["objects_changed"] == 0:
        vs.AlrtDialog("Everything is already in sync. No changes were needed.")
    else:
        vs.AlrtDialog(
            f"Sync complete.\n"
            f"Equipment groups: {len(groups)}\n"
            f"Conflicts resolved: {len(conflicts)}\n"
            f"Records attached: {stats['records_added']}\n"
            f"Fields updated: {stats['fields_set']}\n"
            f"Objects changed: {stats['objects_changed']}"
        )


if __name__ == "__main__":
    main()
