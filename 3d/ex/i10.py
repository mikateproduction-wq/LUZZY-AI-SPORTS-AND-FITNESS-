from poses import *
def clip(b):
    x, y = b.hipw + .01, b.leg * .46; genou = (.05, .3, 1)                              # pieds près des fesses : tibias presque verticaux en haut
    def deux(m): return pont(b, m, neck=(6 + 53 * m, 0, 0), l=Plant(x, y, yaw=2, knee=genou), r=Plant(x, y, yaw=2, knee=genou))
    def une(m): return deux(m).but(r=Ankle((x, y + .02, b.ankle + lerp(.09, .11, m)), pole=genou, foot=lerp(22, 14, m)))   # pied droit décollé, genou plié
    m0 = .08 if b.name == 'femme' else 0                             # au sol, dos et fesses touchent tous les deux
    pose, bas, haut = deux(m0), une(m0), une(1)
    cote = [(.7, bas), (.9, bas), (1.9, haut), (2.5, haut), (3.6, bas), (4.6, haut), (5.2, haut), (6.3, bas), (6.9, pose), (7.1, pose)]
    keys = [K(0, pose)] + [K(t, p) for t, p in cote] + [K(7.1 + t, p.mirror()) for t, p in cote]
    return Clip(keys, view=62, props=[Prop('tapis')])
