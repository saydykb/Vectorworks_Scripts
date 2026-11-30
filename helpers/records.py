"""Reading records, fields and names from objects."""
import vs


# Fields tried (case-insensitive, in order) when reading an object's name from its
# plug-in record. The first non-blank one wins.
NAME_FIELDS = ['name', 'tag']

_name_diagnostic_shown = False


def obj_key(h):
    """Stable key for a handle (handles themselves are not reliable dict keys)."""
    try:
        uuid = vs.GetObjectUuid(h)
        if uuid:
            return uuid
    except Exception:
        pass
    return str(h)


def get_record_names(h):
    """Names of all records attached to a handle (works on symbol definitions)."""
    return [vs.GetName(vs.GetRecord(h, i)) for i in range(1, vs.NumRecords(h) + 1)]


def is_user_record(rec_handle, excluded=()):
    """True for an ordinary record: not a plug-in format and not in `excluded`."""
    return vs.GetName(rec_handle) not in excluded and not vs.IsPluginFormat(rec_handle)


def read_records(h, excluded=()):
    """
    Read every ordinary record attached to the object.
    Returns { rec_name: { fld_name: value } } with fields in record order.
    Plug-in (parametric) records and records named in `excluded` are skipped.
    """
    records = {}
    for i in range(1, vs.NumRecords(h) + 1):
        rec_handle = vs.GetRecord(h, i)
        if not is_user_record(rec_handle, excluded):
            continue
        rec_name = vs.GetName(rec_handle)
        fields = {}
        for j in range(1, vs.NumFields(rec_handle) + 1):
            fld_name = vs.GetFldName(rec_handle, j)
            fields[fld_name] = vs.GetRField(h, rec_name, fld_name)
        records[rec_name] = fields
    return records


def get_param_fields(h):
    """
    Look at the object's hidden parametric (plug-in) record.
    Returns (record_name, { lower-case field name: actual field name }),
    or ("", {}) if the object is not a plug-in object.
    """
    fields = {}
    param_rec = vs.GetParametricRecord(h)
    if not param_rec:
        return "", fields
    for j in range(1, vs.NumFields(param_rec) + 1):
        fld_name = vs.GetFldName(param_rec, j)
        fields.setdefault(fld_name.lower(), fld_name)
    return vs.GetName(param_rec), fields


def get_record_name(h, rec_name):
    """
    Read an object's name from its plug-in record (e.g. 'EquipItem' or 'Device'),
    falling back to GetName.

    The plug-in record is the object's hidden *parametric* record, which
    NumRecords/GetRecord do not list, so it is read via GetParametricRecord.
    If no name is found, an alert listing the record's fields is shown once.
    """
    global _name_diagnostic_shown

    # 1. Direct read using the expected record name
    for fld in NAME_FIELDS:
        value = vs.GetRField(h, rec_name, fld)
        if value:
            return value

    # 2. Look the fields up on the parametric record itself (handles other
    #    record names / field capitalisation)
    param_name, fields = get_param_fields(h)
    if param_name:
        for wanted in NAME_FIELDS:
            if wanted in fields:
                value = vs.GetRField(h, param_name, fields[wanted])
                if value:
                    return value

    # 3. Plain object name
    value = vs.GetName(h)
    if value:
        return value

    # Nothing found: show once which record/fields this object actually has,
    # so NAME_FIELDS can be corrected.
    if not _name_diagnostic_shown:
        _name_diagnostic_shown = True
        candidates = [f for low, f in fields.items() if "name" in low or "tag" in low]
        vs.AlrtDialog(
            "Could not find a name for an object.\n"
            f"Expected record: {rec_name}\n"
            f"Parametric record: {param_name or '(none)'}\n"
            f"Name/tag-like fields: {', '.join(candidates) or '(none)'}\n"
            f"All fields: {', '.join(list(fields.values())[:40]) or '(none)'}"
        )
    return ""
