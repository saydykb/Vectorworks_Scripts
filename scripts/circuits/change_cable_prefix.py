import vs
import re

from scripts.helpers.circuits import collect_circuit_prefixes
from scripts.helpers.dialogs import SETUP_DIALOG_C

def main():
    HAS_HELP = False
    UPDATE = 1
    CANCEL = 2
    PULL_DOWN_ID = 3
    TEXT_ID = 4
    PULL_DOWN_WIDTH = 10
    TEXT_WIDTH = 10
    result = None

    prefix_list = collect_circuit_prefixes()
    if not prefix_list:
        vs.AlrtDialog("No circuits with prefix pattern 'Prefix-' found")
        return
    if len(prefix_list) == 1:
        choices = False
    else:
        choices = True
    
    dialog_id = vs.CreateLayout("Replace Circuit Prefix", HAS_HELP, "Update", "Cancel")
    if choices:
        vs.CreatePullDownMenu(dialog_id, PULL_DOWN_ID, PULL_DOWN_WIDTH)
    else:
        vs.CreateStaticText(dialog_id, PULL_DOWN_ID, prefix_list[0], len(prefix_list[0])+ 1)
    vs.CreateEditText(dialog_id, TEXT_ID, "", TEXT_WIDTH)

    vs.SetFirstLayoutItem(dialog_id, PULL_DOWN_ID)
    vs.SetRightItem(dialog_id, PULL_DOWN_ID, TEXT_ID, 10, 0)

    def dialog_handler(item, data):
        nonlocal result
        if item == SETUP_DIALOG_C:
            if choices:
                for i in range(len(prefix_list)):
                    vs.AddChoice(dialog_id, PULL_DOWN_ID, prefix_list[i], i)

        if item == UPDATE:
            if choices:
                old_prefix_index = vs.GetSelectedChoiceIndex(dialog_id, PULL_DOWN_ID, 0)
                if old_prefix_index == -1:
                    vs.AlrtDialog("Please Select a Prefix")
                    return 0
                old_prefix = prefix_list[old_prefix_index]
            else:
                old_prefix = prefix_list[0]
            new_prefix = vs.GetItemText(dialog_id, TEXT_ID)
            result = (old_prefix, new_prefix)
            return 1
        if item == CANCEL:
            return 2
    
    vs.RunLayoutDialog(dialog_id, dialog_handler)
    if result: 
        def change_prefix(h):
            old_circuit = vs.GetRField(h, "Circuit", "Number")
            prefix = re.search(r"^[^-]+", old_circuit)
            if prefix:
                prefix = prefix.group()
                if prefix == result[0]:
                    new_circuit = re.sub(r"^[^-]+", result[1], old_circuit)
                    vs.SetRField(h, "Circuit", "Number", new_circuit)
                    vs.ResetObject(h)
            
        vs.ForEachObject(change_prefix, "PON='Circuit'")
