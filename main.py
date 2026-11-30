
import os
import sys
import vs
import importlib
import importlib.util


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

home_dir = os.path.expanduser("~")

script_dir = os.path.join(
    home_dir,
    "Documents",
    "Vectorworks_Scripts"
)

file_path = os.path.join(
    script_dir,
    "active_scripts.py"
)

helper_file_path = os.path.join(
	script_dir,
	"CustomDropdownDialog.py"
)


# ---------------------------------------------------------
# Helper: reload all local modules
# ---------------------------------------------------------

def reload_local_modules(directory):
    """
    Remove all modules from sys.modules that were loaded
    from the specified directory.

    This allows changes to local Python files to be picked
    up without restarting Vectorworks.
    """

    directory = os.path.abspath(directory)

    for module_name, module in list(sys.modules.items()):

        # Some entries in sys.modules can be None
        if module is None:
            continue

        module_file = getattr(module, "__file__", None)

        # Built-in modules and modules without a file
        # don't need to be removed.
        if not module_file:
            continue

        try:
            module_file = os.path.abspath(module_file)

            if os.path.commonpath([
                module_file,
                directory
            ]) == directory:

                del sys.modules[module_name]

        except ValueError:
            # Can occur if paths are on different drives
            # (mostly relevant on Windows).
            continue

    importlib.invalidate_caches()


# ---------------------------------------------------------
# Create script directory if necessary
# ---------------------------------------------------------

if not os.path.exists(script_dir):
    os.makedirs(script_dir)


# ---------------------------------------------------------
# Make sure our script directory is first on sys.path
# ---------------------------------------------------------

if script_dir in sys.path:
    sys.path.remove(script_dir)

sys.path.insert(0, script_dir)


# ---------------------------------------------------------
# Create active_scripts.py if it doesn't exist
# ---------------------------------------------------------

if not os.path.exists(file_path):
	vs.AlrtDialog('''active_scripts.py does not exist.
Creating in Documents/Vectorworks_Scripts now.
Edit this document to add scripts to execute.
''')
	with open(file_path, "w", encoding="utf-8") as f:

		f.write('''import vs
import sys
from CustomDropdownDialog import CustomDropdownDialog

def main():
    dropdown = MainDropdownDialog()
    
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
''')

if not os.path.exists(helper_file_path):
	
	with open(helper_file_path, "w", encoding="utf-8") as f:
		vs.AlrtDialog('''CustomDropdownDialog.py does not exist.
Creating in Documents/Vectorworks_Scripts now.
This provides the dropdown menu for your active_scripts.py.
''')
		f.write('''import vs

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
''')


# ---------------------------------------------------------
# Reload all of our local Python modules
# ---------------------------------------------------------

reload_local_modules(script_dir)


# ---------------------------------------------------------
# Load active_scripts.py
# ---------------------------------------------------------

spec = importlib.util.spec_from_file_location(
    "active_scripts",
    file_path
)

active_scripts = importlib.util.module_from_spec(spec)

spec.loader.exec_module(active_scripts)


# ---------------------------------------------------------
# Run the active script
# ---------------------------------------------------------

active_scripts.main()
