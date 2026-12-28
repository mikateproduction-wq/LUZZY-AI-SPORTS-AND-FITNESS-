from poses import *

def clip(b):
    """Deux squats sautés enchaînés. Vol balistique (h = g·T²/8), réception sur l'avant du pied puis talon, genoux dans l'axe."""
    e, y, u, g = b.hipw + .085, 14, b.u, 9.81
    kn = (math.tan(rad(y)) * 1.35, 1, .15); T = .46; h = g * (T / 2) ** 2 / 2
    def sq(p, flex, coude, abd=8, **k): return squat(b, p, ecart=e, yaw=y, al=Arm(flex, abd, 0, coude, curl=.5), ar=Arm(flex, abd, 0, coude, curl=.5)).but(l=Plant(e, .02, yaw=y, knee=kn), r=Plant(e, .02, yaw=y, knee=kn), **k)
    av = lambda p, d: p.but(hips=(0, p.hips[1] + d * u, p.hips[2]))        # poids au milieu du pied
    pret = av(sq(.36, 38, 78), .04)
    bas = av(sq(.92, -36, 16, 17), .05)                                # bras en arrière, prêts à lancer
    t0 = 34; zt = b.hip_h(12, t0) - .012                               # extension complète, sur l'avant du pied
    pieds = lambda a: Plant(e, .02, yaw=y, heel=a, knee=kn)
    pousse = Pose(hips=(0, .055, zt), pitch=5, spine=(-4, 0, 0), neck=(-2, 0, 0), l=pieds(t0), r=pieds(t0), al=Arm(112, 8, 0, 20, curl=.4), ar=Arm(112, 8, 0, 20, curl=.4))
    vol = lambda: Ankle((e - .01, .045, zt + h - (b.leg * .975)), pole=kn, foot=30)
    air = pousse.but(hips=(0, .085, zt + h), pitch=3, l=vol(), r=vol(), al=Arm(148, 10, 0, 14, curl=.3), ar=Arm(148, 10, 0, 14, curl=.3))
    touche = pousse.but(hips=(0, .02, b.hip_h(26, 22) - .012), pitch=12, l=pieds(22), r=pieds(22), al=Arm(98, 9, 0, 34, curl=.4), ar=Arm(98, 9, 0, 34, curl=.4))
    recu = av(sq(.86, 56, 60, 15), .05); T1 = T / 2; T2 = math.sqrt(2 * (air.hips[2] - touche.hips[2]) / g)
    def saut(t): return [K(t + .43, pousse, 'in'), K(t + .43 + T1, air, 'out'), K(t + .43 + T1 + T2, touche, 'in'), K(t + .83 + T1 + T2, recu, 'out')]
    J = .83 + T1 + T2; t1 = 1.45; t2 = t1 + J + .55
    return Clip([K(0, pret), K(.25, pret), K(1.35, bas), K(t1, bas)] + saut(t1) + [K(t2, bas)] + saut(t2) + [K(t2 + J + .2, recu), K(t2 + J + 1.1, pret), K(t2 + J + 1.35, pret)], view=50)
