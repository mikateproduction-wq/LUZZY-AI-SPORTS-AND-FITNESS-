from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
MAINS = tuple(f'{f}_0{i}_{s}' for f in FINGERS + ('thumb',) for i in (1, 2, 3) for s in 'lr') + ('hand_l', 'hand_r')
def voie(t, cles):
    """Valeur au temps t d'un canal décrit par (temps, valeur), départs et arrêts freinés."""
    for (a, x), (c, y) in zip(cles, cles[1:]):
        if t <= c: u = min(1, max(0, (t - a) / (c - a))); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return cles[-1][1]

def corps(P, s, jambes, bras, cou, y=0, paume=-95):
    """P = bassin, s = enroulement du dos, jambes = angle avec le sol, bras = angle avec le buste (90 devant, 180 derrière la tête)."""
    a, j = Arm(bras, 2, -45, 4, pron=paume, curl=.05), Leg(jambes + P + 90, 1.5, 3, 2, 34)
    return Pose(hips=(0, y, .11), pitch=P, spine=(s, 0, 0), neck=(cou, 0, 0), rest=('dos', 'fesses'), l=j, r=copy.deepcopy(j), al=a, ar=copy.deepcopy(a))

def clip(b):
    s0 = 4; dif = lambda P: zmin(b, corps(P, s0, 20, 160, 0), ('spine_02', 'spine_03')) - zmin(b, corps(P, s0, 20, 160, 0), ('pelvis', 'thigh_tw_l', 'thigh_tw_r'))
    p0 = zero(dif, -120, -70); j0 = zero(lambda j: zmin(b, corps(p0, s0, j, 160, 0), ('foot_l', 'ball_l')) - .001, -12, 12)
    a0 = 360 - zero(lambda a: zmin(b, corps(p0, s0, 20, 360 - a, 0), MAINS) - .003, 160, 205); n0 = zero(lambda n: zmin(b, corps(p0, s0, 20, 160, n), ('head',)) - .002, -25, 35)
    P1, S1, J1 = -38, 16, 60; A1 = 90 + 30 + P1 + S1                 # en haut : buste et jambes en V, mains vers les pieds
    G = np.linspace(p0, P1, 16); z = np.array([b.solve([(corps(g, 14, 20, 100, 0), 1)])[1]['thigh_l'].z for g in G]); Y = np.concatenate([[0], np.cumsum(np.radians(np.diff(G)) * (z[1:] + z[:-1]) / 2)])      # roule sur les fesses sans glisser
    T = 4.8; h0, h1 = 1.55, 2.0                                       # montée 0.3 à 1.55 s, haut tenu, descente lente jusqu'à 4.5 s
    def f(b, u):
        t = u * T; P = voie(t, [(.35, p0), (h0, P1), (h1, P1), (4.35, p0)])
        s = voie(t, [(.25, s0), (.95, 28), (h0 + .05, S1), (h1, S1), (3.3, 32), (4.5, s0)])
        return corps(P, s, voie(t, [(.3, j0), (h0, J1), (h1, J1), (4.45, j0)]), voie(t, [(.25, a0), (h0, A1), (h1, A1), (4.45, a0)]), voie(t, [(.25, n0), (.9, 14), (h0, 8), (h1, 8), (3.4, 14), (4.5, n0)]), float(np.interp(P, G, Y)), voie(t, [(.35, -95), (h0, -35), (h1, -35), (4.35, -95)]))
    return Clip(fn=f, dur=T, view=78, elev=7, props=[Prop('tapis', at=(0, -.05, 0), size=(.75, 2.3, .012))])
