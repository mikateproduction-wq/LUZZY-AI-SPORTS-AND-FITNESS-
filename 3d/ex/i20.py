"""Hollow hold groupé : bas du dos plaqué, genoux ramenés, épaules à peine décollées, bras tendus vers l'avant ; tenue, puis repos."""
from poses import *

def clip(b):
    def sol(a, c, nk): return Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, 0), neck=(nk, 0, 0), rest=('dos', 'fesses'), lift=-.008)
    y = b.leg * .50; pied = Plant(.11, y, yaw=2, knee=(0, .3, 1))
    def pose_sol(a, c):                               # bras le long du corps, paumes au sol : l'angle du bras est cherché pour que le poignet soit posé
        lo, hi = -30, 25
        for _ in range(12):
            f = (lo + hi) / 2; bras = Arm(flex=f, abd=13, elbow=6, pron=86, wrist=-3, curl=0); P = sol(a, c, -4).but(l=pied, r=pied, al=bras, ar=bras)
            if b.solve([(P, 1)])[1]['hand_l'].z > b.wristz + .003: hi = f
            else: lo = f
        return P
    repos, plaque = pose_sol(0, 0), pose_sol(12, 3)
    a, c = 17, 18; j = Leg(flex=112 - a, abd=0, rot=2, knee=114, foot=12); av = Arm(flex=c + 9, abd=4, elbow=4, pron=78, curl=0)
    tenue = sol(a, c, 6).but(l=j, r=j, al=av, ar=av)
    return Clip([K(0, repos), K(.9, plaque), K(2.2, tenue), K(5.8, tenue), K(7.3, repos), K(8.0, repos)], view=76, elev=10, breathe=1, props=[Prop('tapis', at=(0, 0, 0))])
