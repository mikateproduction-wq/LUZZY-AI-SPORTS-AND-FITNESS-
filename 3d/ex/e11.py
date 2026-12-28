"""Hollow hold complet : corps en barque, bras et jambes longs, bas du dos collé ; option genoux pliés montrée avant le repos."""
from poses import *

def clip(b):
    def sol(a, c, nk, j, f):                          # j = (élévation de la cuisse au-dessus du sol, genou, pointe) ; f = élévation des bras au-dessus du sol
        g = Leg(flex=j[0] - a, abd=-3.5, rot=0, knee=j[1], foot=j[2]); m = Arm(flex=180 + c - f, abd=0, turn=-28, elbow=4, pron=-28, curl=.05)
        return Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, 0), neck=(nk, 0, 0), rest=('dos', 'fesses'), lift=-.008, l=g, r=g, al=m, ar=m)
    e0 = 3.2 if b.name == 'homme' else 1.0             # talons au ras du sol
    repos = sol(0, 0, -4, (e0, 3, 40), 1)
    plaque = sol(11, 3, -4, (e0, 3, 45), 1.5)
    barque = sol(17, 16, 4, (17, 2, 62), 20)
    plie = sol(17, 16, 4, (88, 92, 35), 20)
    return Clip([K(0, repos), K(.9, plaque), K(2.4, barque), K(5.8, barque), K(7.0, plie), K(7.8, plie), K(9.6, repos), K(10.2, repos)], view=78, elev=10, breathe=1, props=[Prop('tapis', at=(0, .04, 0))])
