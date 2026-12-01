import vs
import re

ADAPTOR = "CC Adaptor"
RECORD = "Socket"
NAME = "name"
TAG = "tag"

def change_adapter_socket():
    done_symbols = set()

    def format_socket(h):
        socket_name = vs.GetRField(h, RECORD, NAME)
        match = re.search(r"\d{2}", socket_name)
        if match:
            socket_number = match.group(0)
            vs.SetRField(h, RECORD, NAME, "Port" + socket_number)
            vs.SetRField(h, RECORD, TAG, socket_number)
            vs.ResetObject(h)

    def walk(h_first):
        h = h_first
        while h != vs.Handle(0):
            t = vs.GetTypeN(h)
            rec = vs.GetParametricRecord(h)
            if rec != vs.Handle(0) and vs.GetName(rec) == RECORD:
                format_socket(h)
            elif t == 15:                                  # symbol instance
                sym_name = vs.GetSymName(h)
                if sym_name not in done_symbols:
                    done_symbols.add(sym_name)
                    walk(vs.FInSymDef(vs.GetObject(sym_name)))
            elif t in (11, 86):                            # group or plug-in
                walk(vs.FInGroup(h))
            h = vs.NextObj(h)

    def get_socket(h_adapter):
        walk(vs.FInGroup(h_adapter))
        vs.ResetObject(h_adapter)

    vs.ForEachObject(get_socket, "((SEL=TRUE) & (PON='{}'))".format(ADAPTOR))

def main():
    change_adapter_socket()

if __name__ == "__main__":
    main()
