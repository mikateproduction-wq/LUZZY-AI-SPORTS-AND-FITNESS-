"""Tirage debout à l'élastique passé autour d'un poteau : bras tendus devant, les coudes partent en arrière près du corps, omoplates serrées, pause, retour lent."""
from poses import *

def clip(b):
    u = b.u; e = b.hipw * 1.15; g = 14; pied = Plant(e, .0, yaw=7, knee=(.12, 1, .05))
    def pose(k):
        """k = 0 : bras tendus ; k = 1 : coudes en arrière, omoplates serrées. Le buste ne bouge pas."""
        a = Arm(lerp(66, -36, k), lerp(1, 13, k), 0, lerp(5, 121, k), pron=0, curl=.95)
        return Pose(hips=(0, -.012 * u, b.hip_h(g) - .006), pitch=-1, spine=(2 - 2 * k, 0, 0), neck=(-1 + 1.5 * k, 0, 0), l=pied, r=pied, al=a, ar=a, shrug=-4 * k)
    b.solve([(pose(1), 1)]); z = b.F['main_l'][1].z                           # point d'attache à la hauteur des mains en fin de tirage : on tire à l'horizontale
    D, q, r = 1.04 * u, .055, .010; o = q + r; P = lambda x, y: (x, y, z)      # poteau carré de 11 cm, l'élastique en fait le tour
    tour = [('main_l', P(o, D)), ('main_r', P(-o, D)), (P(o, D), P(o, D + 2 * q + r)), (P(-o, D), P(-o, D + 2 * q + r)), (P(o, D + 2 * q + r), P(-o, D + 2 * q + r))]
    return Clip([K(0, pose(0)), K(.3, pose(0)), K(1.35, pose(1)), K(2.35, pose(1)), K(4.3, pose(0)), K(4.6, pose(0))], view=118,
                props=[Prop('mur', at=(0, D, 0), size=(2 * q, 2 * q, 2.0)), Prop('mur', at=(0, D + q - .24, 0), size=(.48, .48, .03))] + [Prop('elastique', de=i, a=j) for i, j in tour])
