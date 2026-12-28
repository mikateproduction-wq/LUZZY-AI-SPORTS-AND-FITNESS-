from poses import *
def clip(b):
    x, y = b.hipw + .01, b.leg * .46; genou = (.05, .3, 1); pied = Plant(x, y, yaw=2, knee=genou)
    pont_ = pont(b, 1, neck=(59, 0, 0), l=pied, r=pied)              # le bassin ne bouge plus de tout le clip
    leve = pont_.but(r=Ankle((x, y, b.ankle + .05), pole=genou, foot=14))         # pied à 5 cm du sol
    poitrine = pont_.but(r=Leg(flex=96, abd=2, rot=2, knee=118, foot=18))          # progression : genou vers la poitrine
    petit = [(.7, leve), (2.7, leve), (3.4, pont_), (3.6, pont_)]; grand = [(1.1, poitrine), (1.5, poitrine), (2.6, pont_), (2.8, pont_)]
    keys, t0 = [K(0, pont_)], 0
    for serie in (petit, grand):
        for miroir in (False, True): keys += [K(t0 + t, p.mirror() if miroir else p) for t, p in serie]; t0 = keys[-1].t
    return Clip(keys, view=62, breathe=.25, props=[Prop('tapis')])
