import vs

def get_info():
    h = vs.FSActLayer()
    vs.AlrtDialog('Type: {}\nPON: {}\nParent type: {}'.format(
        vs.GetTypeN(h),
        vs.GetName(vs.GetParametricRecord(h)),
        vs.GetTypeN(vs.GetParent(h))))
