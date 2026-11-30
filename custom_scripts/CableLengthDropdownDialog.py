import vs
from CustomDropdownDialog import CustomDropdownDialog

class CableLengthDropdownDialog(CustomDropdownDialog):
    def __init__(self):
        super().__init__("Select Cable Type", "Run")
        self.cable_lengths = {}
    
    def add_choices(self):

        def circuit_callback(h):

            cable_type =  vs.GetRField(h, 'Circuit', 'Cable Type')
            cable_length_str = vs.GetRField(h, 'Circuit', 'CableCalculatedLength')

            if cable_length_str != '' and cable_length_str != "---":
                cable_length = float(cable_length_str)
            else:
                cable_length = 0

            if cable_type and cable_type not in self.choices:
                self.choices.append(cable_type)
                self.cable_lengths[cable_type] = cable_length
            else: 
                self.cable_lengths[cable_type] += cable_length


        vs.ForEachObject(circuit_callback, "(R IN ['Circuit'])")
    
    def run_choice(self, selected_index, selected_text):
        vs.AlrtDialog(f"Length of {selected_text} is {self.cable_lengths[selected_text]}")
        return selected_index, selected_text
