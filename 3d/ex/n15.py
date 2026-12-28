"""Reverse crunch : mains sous les fesses, genoux vers la poitrine, le coccyx s'enroule ; descente freinée, pieds retenus avant le sol."""
from poses import *

def clip(b):
    a0 = 14 if b.name == 'homme' else 18              # bassin posé sur les mains
    main = Palm(.112, -b.shh + b.arm * .80, dir=(.05, 1, 0), elbow=(1, -.1, .1))
    ref = [None]
    def pose(a, c, l, r):                             # le haut du dos reste au même endroit du tapis, c'est le bassin qui roule
        P = Pose(hips=(0, 0, .12), pitch=-90 - a, spine=(a + c, 0, 0), neck=(-4, 0, 0), rest=('dos', 'fesses'), lift=0, l=l, r=r, al=main, ar=main)
        y = -b.solve([(P, 1)])[1]['clavicle_l'].y
        if ref[0] is None: ref[0] = y
        return P.but(hips=(0, ref[0] - y, .12))
    yp = b.leg * .50
    pied = Plant(.10, yp, yaw=2, knee=(0, .3, 1)); frein = Ankle((.10, yp + .02, b.ankle + .07), pole=(0, .3, 1), foot=22)
    depart = pose(a0, 2, pied, pied); retenu = pose(a0 + 2, 2, frein, frein)
    haut = pose(40, 0, *(Leg(flex=148 - 40, abd=-1, rot=0, knee=116, foot=15) for _ in 'lr'))
    return Clip([K(0, depart), K(.3, depart), K(1.8, haut), K(2.6, haut), K(4.8, retenu), K(5.0, retenu), K(6.5, haut), K(7.3, haut), K(9.5, depart), K(9.8, depart)],
                view=78, elev=10, props=[Prop('tapis', at=(0, 0, 0))])
