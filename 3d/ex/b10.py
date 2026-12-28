"""Dead Bug : bas du dos plaqué, bras et jambe opposés s'allongent au ras du sol, retour, autre côté."""
from poses import *

def clip(b):
    def sol(a, c, l, r, al, ar):          # a = bascule du bassin qui plaque les lombaires, c = haut du dos ; cuisses données par rapport au SOL
        jambe = lambda j: Leg(flex=j[0] - a, abd=1.5, rot=2, knee=j[1], foot=j[2])
        bras = lambda f: Arm(flex=f + c, abd=1, turn=-25, elbow=3, pron=-25, curl=.05)
        return Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, 0), neck=(-4 - 2.2 * c, 0, 0), rest=('dos', 'fesses'), lift=-.008, l=jambe(l), r=jambe(r), al=bras(al), ar=bras(ar))
    table, long_ = (90, 90, 5), (5.5, 3, 18)
    neutre = sol(0, 0, table, table, 90, 90)          # dos relâché
    gaine = sol(12, 2.5, table, table, 90, 90)          # bas du dos au sol
    ext = sol(13, 2.5, long_, table, 90, 174)           # jambe gauche + bras droit, le dos ne décolle pas
    m = ext.mirror()
    return Clip([K(0, neutre), K(.9, gaine), K(1.1, gaine), K(2.7, ext), K(3.1, ext), K(4.5, gaine), K(4.8, gaine), K(6.4, m), K(6.8, m), K(8.2, gaine), K(8.4, gaine), K(9.2, neutre), K(9.4, neutre)],
                view=68, elev=14, props=[Prop('tapis', at=(0, 0, 0))])
