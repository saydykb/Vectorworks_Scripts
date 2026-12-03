import vs
from scripts.helpers.devices import parse_room_name, parse_room_number, change_device_room_number

# supports boxes, polygons, and polylines
def is_inside(h_device, h_box):
    hbbox = vs.GetBBox(h_device)
    hleft = hbbox[0][0]
    htop = hbbox[0][1]
    hright = hbbox[1][0]
    hbottom = hbbox[1][1]
    hcenter = ((hleft + hright) / 2, (htop + hbottom) / 2)
    box_type = vs.GetTypeN(h_box)

    if box_type == 3:
        bbox = vs.GetBBox(h_box)
        left = bbox[0][0]
        top = bbox[0][1]
        right = bbox[1][0]
        bottom = bbox[1][1]

        if hcenter[0] >= left and hcenter[0] <= right and hcenter[1] <= top and hcenter[1] >= bottom:
            return True
        return False
    if box_type == 5 or box_type == 21:
        return vs.PtInPoly(hcenter, h_box)
    return False

def relocate_device(device_h, room_name: str):
    room_name = parse_room_name(room_name)
    room_number = parse_room_number(room_name)
    change_device_room_number(device_h, room_name, room_number)
    


def main():
    boxes = []
    texts = []
    devices = []
    def add_box(h):
        boxes.append(h)
    def add_text(h):
        texts.append(h)
    def add_device(h):
        devices.append(h)
    def verify_layer(layer_name):
        layer = vs.GetLayerByName(layer_name)
        if not layer:
            vs.AlrtDialog(f"Layer {layer_name} does not exist")
    verify_layer("Schematic_Outline")
    verify_layer("Schematic")
    vs.ForEachObject(add_box, "(L='Schematic_Outline') & ((T=RECT) | (T=POLY) | (T=POLYLINE))")
    vs.ForEachObject(add_text, "(L='Schematic_Outline') & (T=TEXT)")
    vs.ForEachObject(add_device, "(L='Schematic') & (PON='Device')")
    for box in boxes:
        processed = []
        location = None
        for text in texts:
            if is_inside(text, box):
                location = vs.GetText(text)
                break
        if location: 
            for device in devices:
                if is_inside(device, box):
                    relocate_device(device, location)
                    processed.append(device)
            for device in processed:
                devices.remove(device)






