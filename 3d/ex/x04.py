"""Clam shell : couché sur le côté, hanches et genoux pliés, pieds collés ; le genou du dessus s'ouvre vers le plafond sans que le bassin roule, 2 s en haut, descente lente, puis l'autre côté."""
from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
HANCHE, GENOU, OUVRE = 45, 75, 54

def clip(b):
    k = b.u; c, s = (lambda x: math.cos(rad(x))), (lambda x: math.sin(rad(x)))
    P = Pose(hips=(0, 0, .17), roll=90, rest=('cote',), al=Arm(168, -9, 0, 12), ar=Arm(28, -14, 0, 85)); zc = .050 * k
    for _ in range(3):                                          # jambes posées l'une sur l'autre : chevilles puis genoux empilés
        q = b.solve([(P, 1)])[1]; h, H = q['thigh_l'], q['thigh_r']; x0, y0 = h.x, -h.y
        g = (x0 - b.L1 * c(HANCHE), y0 + b.L1 * s(HANCHE)); e = (g[0] - b.L2 * c(HANCHE - GENOU), g[1] + b.L2 * s(HANCHE - GENOU)); ep = .098 * k
        A0, H1 = Vector((e[0], e[1], zc)), Vector((H.x, -H.y, H.z)); A1 = A0 + Vector((0, 0, ep)); ax = (A1 - H1).normalized(); av = Vector((g[0], g[1], 0)) - Vector(((h.x + e[0]) / 2, (y0 + e[1]) / 2, 0)); av = (av - ax * av.dot(ax)).normalized(); up = ax.cross(av)
        if up.z < 0: up = -up
        def dessus(o):                                         # o = ouverture : le genou tourne autour de l'axe hanche-cheville, le pied ne bouge pas
            v = av * c(o) + up * s(o); return Ankle((-A1.x, A1.y, A1.z), pole=(-v.x, v.y, v.z), foot=8)
        P = P.but(l=Ankle(tuple(A0), pole=(av.x, av.y, .06), foot=8), r=dessus(0))
    o0 = zero(lambda o: b.solve([(P.but(r=dessus(o)), 1)])[1]['calf_r'].z - b.solve([(P, 1)])[1]['calf_l'].z - .150 * k, -40, 40)
    P = P.but(r=dessus(o0)); EP = ('spine_02', 'spine_03', 'clavicle_l', 'upperarm_tw_l')
    P = P.but(spine=(0, -zero(lambda i: zmin(b, P.but(spine=(0, -i, 0)), EP) + .004, 0, 22), 0))      # l'épaule du dessous repose sans s'enfoncer
    S, T = (b.solve([(P, 1)])[1][n] for n in ('upperarm_l', 'upperarm_r'))
    sous = Hand((S.x + .25 * k + .33 * b.palm, -S.y + .02 * k - .94 * b.palm, .062), 'monde', dir=(.35, -1, .06), normal=(0, 0, 1), elbow=(-.1, 1, .25), curl=.10)        # avant-bras plié sous la tête, paume vers le haut
    P = P.but(al=sous, ar=Palm(-(T.x - .10 * k), -T.y + .30 * k, z=.012, dir=(-.75, .65, .12), elbow=(.9, -.3, -.5), curl=.01))
    P = P.but(neck=(0, -zero(lambda n: zmin(b, P.but(neck=(0, -n, 0)), ('head',)) - .082 * k, -25, 25), 0))                                    # la tempe repose sur le bras
    sous.pos = (*sous.pos[:2], max(.062, zmin(b, P, ('head',)) - .020)); P = P.but(al=sous)                  # la paume monte jusqu'à la tempe
    bas, haut = P, P.but(r=dessus(o0 + OUVRE))
    genou = Hand((.062 * k, .062 * k, -.39 * k), 'cuisse', dir=(0, .25, -1), normal=(-.65, -.75, 0), elbow=(.9, -.6, -.2)); pied = Plant(.13, b.leg * .60, yaw=5, knee=(.08, .3, 1))
    # changement de côté : le buste se redresse sur les deux mains, passage assis face à la caméra, puis l'autre côté
    tourne = Pose(hips=(0, -.03, .11), pitch=-15, roll=26, yaw=-26, spine=(8, -10, 19), neck=(4, -8, 6), rest=('fesses',), al=Palm(.45 * k, -.03, .012, dir=(.6, .8, .12), elbow=(.5, -.8, -.2), curl=.01), ar=Arm(48, 34, 0, 48, curl=.1),
                  l=Ankle((-.34 * k, .54 * k, .085 * k), pole=(-.1, 1, .40), foot=8), r=Ankle((.56 * k, .44 * k, .15 * k), pole=(.1, .5, 1), foot=8))
    mi = lambda u, v, w=.4: tuple(lerp(x, y, w) for x, y in zip(u, v))
    pousse = P.but(hips=(0, -.01, .15), roll=62, yaw=-10, pitch=-4, spine=(5, -20, 8), neck=(3, -6, 3), rest=('fesses',), al=Palm(S.x - .03 * k, -S.y + .33 * k, .012, dir=(.45, 1, .12), elbow=(.35, -.15, -1), curl=.01), ar=Arm(52, 12, 0, 56, curl=.05),
                   l=Ankle(mi(P.l.pos, tourne.l.pos), pole=mi(P.l.pole, tourne.l.pole), foot=8), r=Ankle(mi(P.r.pos, tourne.r.pos), pole=mi(P.r.pole, tourne.r.pole), foot=8))
    leve = pousse.but(hips=(0, -.004, .165), roll=81, yaw=-4, pitch=-1, spine=mi(P.spine, pousse.spine, .25), neck=mi(P.neck, pousse.neck), rest=('cote',), l=Ankle(mi(P.l.pos, pousse.l.pos), pole=mi(P.l.pole, pousse.l.pole), foot=8), r=Ankle(mi(P.r.pos, pousse.r.pos), pole=mi(P.r.pole, pousse.r.pole), foot=8),
                     al=Hand((S.x + .16 * k, -S.y + .27 * k, .165), 'monde', dir=(.9, .35, .15), normal=(-.4, .9, .1), elbow=(-.05, .45, -.8), curl=.08), ar=P.ar)
    milieu = Pose(hips=(0, -.06, .11), pitch=-17, spine=(14, 0, 0), neck=(2, 0, 0), rest=('fesses',), al=genou, ar=genou, l=pied, r=pied)
    cote = [K(.2, bas), K(1.25, haut), K(3.25, haut), K(4.65, bas), K(4.75, bas), K(5.03, leve, 'in'), K(5.30, pousse, 'lin'), K(5.68, tourne, 'lin'), K(6.05, milieu, 'lin'), K(6.42, tourne.mirror(), 'lin'), K(6.80, pousse.mirror(), 'lin'), K(7.07, leve.mirror(), 'lin'), K(7.35, bas.mirror(), 'out')]
    return Clip([K(0, bas)] + cote + [K(q.t + 7.35, q.pose.mirror(), q.ease) for q in cote], view=4, elev=24, props=[Prop('tapis', at=(0, .12 * k, 0), yaw=90, size=(.95, 1.98 * k, .012))])
