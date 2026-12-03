import os
import csv
import vs

from scripts.helpers.records import get_record_names

# Resource type for symbol definitions in BuildResourceList
SYMBOL_RESOURCE = 16
# Object type of a resource-manager folder
FOLDER_TYPE = 92
# Record(s) that mark a symbol definition as having a ConnectCAD device definition.
# DeviceCollection.py already relies on 'Device'; add names here if your
# symbols use something else (check the "Records" column of the report).
DEVICE_RECORDS = {'Device'}

SYMBOL_TYPES = {0: '2D', 1: '3D', 2: 'Hybrid'}

# Device record field name -> report column
DEVICE_FIELDS = {
    'make': 'Make',
    'model': 'Model',
    'description': 'Description',
    'type': 'Device Type',
    'HasEquipment': 'Has Equipment',
}


def get_device_fields(h, has_device):
    """Key fields from the ConnectCAD 'Device' record, blank if there isn't one."""
    fields = {label: '' for label in DEVICE_FIELDS.values()}
    if has_device:
        for field, label in DEVICE_FIELDS.items():
            fields[label] = vs.GetRField(h, 'Device', field)
    return fields


def get_folder_path(h):
    """Resource-manager folder path of a symbol definition, e.g. 'AV/Displays'."""
    parts = []
    parent = vs.GetParent(h)
    while parent and vs.GetTypeN(parent) == FOLDER_TYPE:
        parts.insert(0, vs.GetName(parent))
        parent = vs.GetParent(parent)
    return '/'.join(parts)


def get_symbol_type(h):
    """2D / 3D / Hybrid. GetSymbolType accepts a symbol definition handle as well
    as an instance (the developer-scripting examples call it on GetObject(name))."""
    return SYMBOL_TYPES.get(vs.GetSymbolType(h), 'Unknown')


def main():
    # folderIndex 0 = symbols in the current document only
    list_id, count = vs.BuildResourceList(SYMBOL_RESOURCE, 0, '')

    rows = []
    for i in range(1, count + 1):
        h = vs.GetResourceFromList(list_id, i)
        if not h:
            continue
        name = vs.GetName(h)
        records = get_record_names(h)
        sym_type = get_symbol_type(h)
        has_device = any(r in DEVICE_RECORDS for r in records)
        rows.append({
            'Name': name,
            'Folder': get_folder_path(h),
            'Type': sym_type,
            'Device Definition': 'Yes' if has_device else 'No',
            'Equipment + Device': 'Yes' if has_device and sym_type in ('3D', 'Hybrid') else 'No',
            **get_device_fields(h, has_device),
            'Records': '; '.join(records),
        })

    rows.sort(key=lambda r: (r['Equipment + Device'] != 'Yes', r['Folder'], r['Name']))

    doc_name = os.path.splitext(vs.GetFName())[0] or 'Untitled'
    out_path = os.path.join(os.path.expanduser('~/Documents'),
                            f'{doc_name} - symbol report.csv')
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ['Name'])
        writer.writeheader()
        writer.writerows(rows)

    matches = [r['Name'] for r in rows if r['Equipment + Device'] == 'Yes']
    preview = '\n'.join(matches[:25]) + ('\n...' if len(matches) > 25 else '')
    vs.AlrtDialog(
        f'{len(rows)} symbols checked.\n'
        f'{len(matches)} are 3D/hybrid with a device definition.\n\n'
        f'{preview}\n\nFull report saved to:\n{out_path}'
    )
