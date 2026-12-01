import vs

class DeviceSymbolProcessor:
    def __init__(self, folder_name):
        self.device_list = {}
        self.SYMBOL_FOLDER_TYPE = 16
        self.folder_name = folder_name
        self.parent_folder = self.createDeviceFolder()
        self.getDeviceSymbols()
        self.run()

    def storeDeviceSymbols(self,h):
        make = vs.GetRField(h, "Device", "make")
        model = vs.GetRField(h, "Device", "model")
        key = f"{make}.{model}"
        if make not in self.device_list:
            self.device_list[make] = {}
        if model not in self.device_list[make]:
            self.device_list[make][model] = h

    def getDeviceSymbols(self):
        vs.ForEachObject(self.storeDeviceSymbols, "R in ['Device']")

    def createDeviceFolder(self):
        if vs.GetObject(self.folder_name) == 0:
            vs.NameObject(self.folder_name)
            vs.BeginFolderN(self.SYMBOL_FOLDER_TYPE)
            vs.EndFolder()
            return vs.GetObject(self.folder_name)
        else:
            return None
    
    def createFolderHierarchy(self):
        for make in self.device_list:
            hasFolder = False
            folder = vs.FInFolder(self.parent_folder)
            while folder != None:
                if vs.GetName(folder) == make:
                    break
                else:
                    folder = vs.NextObj(folder)

    def getObjectFolder(self, symbol):
        parent = symbol
        while True:
            parent = vs.GetParent(parent)
            if vs.GetTypeN(parent) == 92:
                return parent
            if not parent:
                return None

    def run(self):
        for make in self.device_list:
            for model, symbol in self.device_list[make].items():
                if self.getObjectFolder(symbol) == self.parent_folder:
                    pass
                else:
                    vs.InsertSymbolInFolder(self.parent_folder, symbol)
