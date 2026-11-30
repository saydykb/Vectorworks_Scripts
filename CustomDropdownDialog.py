import vs

class CustomDropdownDialog:
    def __init__(self, layout_name, run_button_name):
        self.layout_name = layout_name
        self.choices = []
        self.SHOW_HELP = False
        self.SETUP_DIALOG= 12255
        self.UPDATE_ID = 1
        self.CANCEL_ID = 2
        self.HELP_ID = 3 #Not Used
        self.PULLDOWN_ID = 4
        self.PULLDOWN_WIDTH = 50
        self.run_button = run_button_name
        self.cancel_button = "Cancel"
    
    def run(self):
        self.add_choices()
        self.dialog_id = vs.CreateLayout(self.layout_name, self.SHOW_HELP, self.run_button, self.cancel_button)
        vs.CreatePullDownMenu(self.dialog_id, self.PULLDOWN_ID, self.PULLDOWN_WIDTH)
        vs.SetFirstLayoutItem(self.dialog_id, self.PULLDOWN_ID)

        selected_index = -1
        selected_text = ""

        def dialogHandler(item, data):
            nonlocal selected_index, selected_text
            if item == self.SETUP_DIALOG:
                for index, option_text in enumerate(self.choices):
                    vs.AddChoice(self.dialog_id, self.PULLDOWN_ID, option_text, index)

                if self.choices:
                    vs.SelectChoice(self.dialog_id, self.PULLDOWN_ID, 0, True)

            elif item == self.UPDATE_ID: 
                selected_index, selected_text = vs.GetSelectedChoiceInfo(self.dialog_id, self.PULLDOWN_ID, 0)

        result = vs.RunLayoutDialog(self.dialog_id, dialogHandler)

        if result == self.UPDATE_ID:
            self.run_choice(selected_index, selected_text)
        return None


# override these methods
    def run_choice(self, selected_index, selected_text):
        raise NotImplementedError

    def add_choices(self):
        raise NotImplementedError
