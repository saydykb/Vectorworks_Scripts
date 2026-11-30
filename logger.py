import vs

class Logger:
    def __init__(self):
        self.log_message = ''

    def log(self, message: str):
        self.log_message = self.log_message + "\n" + message
        vs.Message(self.log_message)
