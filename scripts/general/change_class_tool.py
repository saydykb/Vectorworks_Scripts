import vs



# --------------------
# Helper Functions
# --------------------

# Dialog to get class
def get_class() -> str | None:
    UPDATE_ID = 1
    CANCEL_ID = 2
    PULLDOWN_ID = 4
    dialog_id = vs.CreateLayout("Select Class:", False, "Use", "Cancel")
    vs.CreateClassPullDownMenu(dialog_id, PULLDOWN_ID, 24)
    vs.SetFirstLayoutItem(dialog_id, PULLDOWN_ID)
    class_name = ''

    def dialog_handler(item, data):
        nonlocal class_name
        SETUP_DIALOG_C = 12255

        if item == UPDATE_ID:
            i, class_name = vs.GetSelectedChoiceInfo(dialog_id, PULLDOWN_ID, 0)
            return
        elif item == CANCEL_ID:
            return

    result = vs.RunLayoutDialog(dialog_id, dialog_handler)

    if result == 1:
        return class_name
    return 

# --------------------
# Main
# --------------------
def main():
    class_name = get_class()
    if not class_name:
        return

    vs.Message(f"Click objects to set class '{class_name}'. Click empty space to finish.")

    def on_click(pt):
        h = vs.PickObject(pt)
        if h == vs.Handle(0):
            vs.ClrMessage()
            return
        vs.SetClass(h, class_name)
        vs.ResetObject(h)
        vs.ReDraw()
        vs.GetPt(on_click)
    vs.GetPt(on_click)
