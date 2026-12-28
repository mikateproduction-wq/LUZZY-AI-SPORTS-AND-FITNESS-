"""Bicycle crunch : épaules décollées, rotation du buste coude vers genou opposé, autre jambe longue ; mains légères derrière la tête."""
from poses import *

def clip(b):
    main = lambda e: Hand((.070, -.066, .055), 'tete', dir=(-.55, -.45, .55), normal=(-.7, .7, .05), elbow=e, curl=.12)
    large, vers = (1, -.05, .1), (.25, 1, -.35)       # coude ouvert / coude qui suit la rotation
    def pose(c, rot, l, r, el, er, nk=4, a=18):
        jambe = lambda j: Leg(flex=j[0] - a, abd=j[3] if len(j) > 3 else 0, rot=0, knee=j[1], foot=j[2])
        return Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, rot), neck=(nk, 0, rot * .12), rest=('dos', 'fesses'), lift=-.008, l=jambe(l), r=jambe(r), al=main(el), ar=main(er))
    loin = (.8, .6, .25)                              # coude du dessous : ouvert mais au-dessus du tapis
    table = (90, 90, 10)
    repos = pose(0, 0, table, table, large, large, nk=-2, a=10)
    g = pose(27, 34, (128 if b.name == 'homme' else 136, 118, 15, -4), (13, 4, 50), loin, vers)      # coude droit vers genou gauche, jambe droite longue
    d = g.mirror()
    return Clip([K(0, repos), K(1.2, g), K(1.45, g), K(2.65, d), K(2.9, d), K(4.1, g), K(4.35, g), K(5.55, d), K(5.8, d), K(7.0, repos), K(7.4, repos)],
                view=68, elev=14, props=[Prop('tapis', at=(0, 0, 0))])
