from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
MAINS = tuple(f'{f}_0{i}_{s}' for f in FINGERS + ('thumb',) for i in (1, 2, 3) for s in 'lr') + ('hand_l', 'hand_r')
def pas(t, a, c): u = min(1, max(0, (t - a) / (c - a))); return u * u * u * (u * (u * 6 - 15) + 10)

def corps(P, s, jambes, bras, cou, y=0):
    """Sur le dos, bras derrière la tête. P = bassin, s = enroulement du bas du dos ; jambes et bras = angle avec le sol (degrés)."""
    a, j = Arm(270 + P + s - bras, 2, -45, 5, pron=-95, curl=.05), Leg(jambes + P + 90, 1.5, 3, 2, 34)
    return Pose(hips=(0, y, .11), pitch=P, spine=(s, 0, 0), neck=(cou, 0, 0), rest=('dos', 'fesses'), l=j, r=copy.deepcopy(j), al=a, ar=copy.deepcopy(a))

def clip(b):
    # allongé : omoplates, fesses, tête, mains et talons au sol
    dif = lambda P, s: zmin(b, corps(P, s, 20, 20, 0), ('spine_02', 'spine_03')) - zmin(b, corps(P, s, 20, 20, 0), ('pelvis', 'thigh_tw_l', 'thigh_tw_r'))
    s0, s1 = 4, 36; p0 = zero(lambda P: dif(P, s0), -120, -70); pc = zero(lambda P: dif(P, s1), -135, -80)
    j0 = zero(lambda j: zmin(b, corps(p0, s0, j, 20, 0), ('foot_l', 'ball_l')) - .001, -12, 12); a0 = zero(lambda a: zmin(b, corps(p0, s0, 20, a, 0), MAINS) - .003, -25, 25); n0 = zero(lambda n: zmin(b, corps(p0, s0, 20, 20, n), ('head',)) - .002, -25, 35)
    P1, J1, A1, N1 = pc + 8, 21, pc + 8 + s1 + 90 + 4, 10             # forme creuse : bras dans le prolongement du buste, bas du dos plaqué
    amp, per, n, t0 = 10, 1.55, 4, 2.1; t1 = t0 + per * n; T = t1 + 2.2
    creuse = lambda th, y=0: corps(P1 + th, s1, J1 - th, A1 + th, N1, y)
    # roulement sans glisser : le bassin avance de l'angle multiplié par sa hauteur
    G = np.linspace(-amp - 1, amp + 1, 23); z = np.array([b.solve([(creuse(g), 1)])[1]['thigh_l'].z for g in G]); Y = np.concatenate([[0], np.cumsum(np.radians(np.diff(G)) * (z[1:] + z[:-1]) / 2)]); Y -= np.interp(0, G, Y)
    def f(b, u):
        t = u * T
        if t0 < t < t1:
            th = amp * math.sin(2 * math.pi * (t - t0) / per) * pas(t, t0, t0 + .6) * (1 - pas(t, t1 - .6, t1)); return creuse(th, float(np.interp(th, G, Y)))
        q = pas(t, .25, 1.25) * (1 - pas(t, t1 + .75, t1 + 1.85)); m = pas(t, .5, 1.8) * (1 - pas(t, t1 + .2, t1 + 1.6))     # le dos se plaque avant que bras et jambes montent, et se relâche en dernier
        return corps(lerp(p0, P1, q), lerp(s0, s1, q), lerp(j0, J1, m), lerp(a0, A1, m), lerp(n0, N1, q))
    return Clip(fn=f, dur=T, view=80, elev=7, props=[Prop('tapis', at=(0, -.05, 0), size=(.75, 2.3, .012))])
