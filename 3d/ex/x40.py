"""Routine de mobilité des poignets, à genoux : cercles des poings, bascule avant paumes au sol, bascule arrière dos des mains au sol, paumes poussées devant, doigts étirés un par un."""
from poses import *
from anim import _frame

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]
def rampe(x, a=.16):
    """0 à 1 à vitesse constante, départ et arrêt progressifs."""
    x = min(1, max(0, x)); v = 1 / (1 - a)
    return v * x * x / (2 * a) if x < a else 1 - v * (1 - x) ** 2 / (2 * a) if x > 1 - a else v * (x - a / 2)

# Main = (poignet, orientation, pôle du coude, doigts), en (dehors, avant, haut) dans le monde
def ori(fd, nm):
    """Orientation : fd = direction des doigts, nm = direction de la paume."""
    return _frame(V(fd), V(nm)).to_quaternion()
def main(w, fd, nm, coude=(.4, -.5, -1), curl=.12): return (V(w), ori(fd, nm), V(coude), curl)
def _sl(a, c, t): return a.slerp(c if a.dot(c) >= 0 else -c, t)
def trajet(L, u, avance=1.0):
    """Courbe de Bézier entre la première et la dernière main de L, les autres servant de points de contrôle. avance > 1 : la main s oriente avant d arriver."""
    s, so = doux(u), doux(u * avance); P = [m[0] for m in L]; Q = [m[1] for m in L]; E = [m[2] for m in L]
    while len(P) > 1: P = [a.lerp(c, s) for a, c in zip(P, P[1:])]; E = [a.lerp(c, s) for a, c in zip(E, E[1:])]; Q = [_sl(a, c, so) for a, c in zip(Q, Q[1:])]
    return P[0], Q[0], E[0], lerp(L[0][3], L[-1][3], doux(u * 1.5))
def bras(b, m):
    M = m[1].to_matrix(); fd, nm = M.col[0], M.col[1]
    return Hand(tuple(m[0] + fd * b.palm + nm * .022), "monde", dir=tuple(fd), normal=tuple(nm), elbow=tuple(m[2]), curl=m[3])

def clip(b):
    k = b.u; Lh = (b.h['middle_01_l'] - b.h['hand_l']).length + (b.t['middle_03_l'] - b.h['middle_01_l']).length; Tr = math.hypot(b.shh, b.shy); av = math.atan2(b.shy, b.shh)
    # --- corps : th = recul de la cuisse (0 = verticale), pi = buste
    por = [1.0]; zs = b.wristz + b.arm; Yh = math.sqrt(Tr ** 2 - (zs - b.kneez - b.L1) ** 2) - .03 * k
    def appui(s, r=1):
        """Épaules avancées de s devant les poignets, bras presque tendus : renvoie (th, pi)."""
        S = V((Yh + s, b.wristz + math.sqrt((por[0] * r * b.arm) ** 2 - s * s))); D = S - V((0, b.kneez)); d = D.length; q = (b.L1 ** 2 - Tr ** 2 + d * d) / (2 * d); h = math.sqrt(max(0, b.L1 ** 2 - q * q)); D.normalize()
        H = D * q + V((-D.y, D.x)) * h; return math.degrees(math.atan2(-H.x, H.y)), math.degrees(math.atan2(S.x - H.x, S.y - b.kneez - H.y) - av)
    sz, bas = (64, 3), (30, 46)
    def corps(t):
        s2 = piste(t, (5.7, .11), (6.4, .055), (7.2, .155), (7.4, .155), (8.2, .055), (9.0, .155), (9.3, .155)) * k; s3 = piste(t, (10.85, .09), (11.6, .025), (11.9, .025), (12.6, .09), (13.4, .025), (13.8, .025)) * k
        mel = lambda a, c, u: tuple(lerp(x, y, doux(u)) for x, y in zip(a, c))
        if t < 5.6: return mel(sz, appui(s2), (t - 4.3) / 1.05)
        if t < 9.3: return appui(s2)
        if t < 10.8: return mel(appui(s2), bas, (t - 9.5) / .55) if t < 10.05 else mel(bas, appui(s3, .975), (t - 10.05) / .55)
        return appui(s3, .975) if t < 13.8 else mel(appui(s3, .975), sz, (t - 14.0) / 1.1)
    def pose(t, al=None, ar=None):
        th, pi = corps(t); q = min(1, max(0, (pi - 3) / 70)); r = 7 * (piste(t, (17.6, 0), (18.5, 1), (20.9, 1), (21.8, -1), (24.2, -1), (25.0, 0)))
        return Pose(hips=(0, -b.L1 * math.sin(rad(th)), b.kneez + b.L1 * math.cos(rad(th))), pitch=pi, spine=(0, 0, r), neck=(lerp(10, -14, q), 0, -r * .5), l=Kneel(b.hipw, 0), r=Kneel(b.hipw, 0), al=al, ar=ar)
    _, p = b.solve([(pose(0), 1)]); C = V((0, -(p['upperarm_l'].y), p['upperarm_l'].z)); X = b.shw
    # --- mains
    W = C + V((X * .80, b.A2 * .96, -b.A1 * .80)); cp = (.35, -.5, -1)
    def poing(t):
        A = piste(t, (.1, 0), (.55, 1), (3.75, 1), (4.2, 0)); a = 4 * math.pi * (rampe((t - .1) / 2.0) - rampe((t - 2.2) / 2.0)); d = V((A * .42 * math.sin(a), 1, A * .85 * math.cos(a))).normalized()
        q = V((0, 1, 0)).rotation_difference(d); return main(W, d, q @ V((0, 0, -1)), cp, 1)
    m0 = b.m0['l']; ep = float(((b.v[b.domb == b.gi['hand_l']] - np.array(b.h['hand_l'])) @ -np.array(m0)).max())                       # épaisseur côté dos de la main
    P = lambda w, fd, nm, el=(.6, -.6, -.5), c=.12: main(w, fd, nm, el, c)
    plat = P((X, Yh, b.wristz), (0, -1, 0), (0, 0, -1), (.5, -.4, -.7), -.3); dosm = P((X, Yh, ep), (0, -1, 0), (0, 0, 1), (1, 0, .15), -.3)
    lo, hi = .96, 1.15                                                          # portée réelle : bras tendus à 99,5 % quand les paumes sont au sol
    for _ in range(14):
        por[0] = (lo + hi) / 2; _, q = b.solve([(pose(6.4, bras(b, plat), bras(b, plat)), 1)]); lo, hi = (lo, por[0]) if (q['upperarm_l'] - V((X, -Yh, b.wristz))).length > .995 * b.arm else (por[0], hi)
    sol = [poing(0), P((X, Yh * .75, .62 * k), (0, .7, -.7), (-1, 0, 0)), P((X, Yh, .44 * k), (.1, -.1, -1), (0, 1, 0)), plat]
    haut = lambda fd, nm: P((X * 1.1, Yh, .34 * k), fd, nm); ret = [plat, haut((.1, -.25, -1), (0, 1, 0)), haut((.1, 0, -1), (-1, 0, 0)), haut((0, -.25, -1), (0, -1, 0)), dosm]
    def bout(tip, fd, nm, el, lg=.97, c=.1): return P(V(tip) - V(fd).normalized() * Lh * lg, fd, nm, el, c)                                # main placée par le bout des doigts
    cl = lambda s: (V((-.45, .15, .88)).lerp(V((-.92, .26, .26)), s), V((-.88, 0, -.45)).lerp(V((.22, .97, 0)), s))
    def pousse(s): fd, nm = cl(s); return bout((0, C.y + lerp(.27 * k, 1.03 * b.arm, s), C.z + lerp(-.02, -.01, s)), fd, nm, (lerp(.9, .8, s), -.1, -.8), lerp(.98, .90, s))
    joint = [dosm, P((X, Yh * .8, .36 * k), (0, .1, -1), (-.3, -1, 0)), P((X, C.y + .28 * k, C.z - .30 * k), (-.1, .9, -.2), (-1, 0, -.1)), pousse(0)]
    wt = V((.075 * k, C.y + .78 * b.arm, C.z - .05 * k))
    def etire(n):
        """n = temps depuis le début des étirements : quatre doigts, un par un. Renvoie (main étirée, main qui tire)."""
        i = min(3, max(0, int(n / .6))); u = min(1, max(0, n / .6 - i)); pl = math.sin(math.pi * u) ** 2; off = lerp(-.026, .026, (i + doux((u - .75) / .25) * (i < 3)) / 3) * k
        fd = V((0, .16 - .42 * pl, 1)).normalized(); nm = V((0, 1, -.16 + .42 * pl)).normalized(); d = wt + fd * Lh * .80 + nm * .030
        return P(wt, fd, nm, (.5, -.4, -1), -.06 - .22 * pl), P(V((-(d.x + off) + .035 * k, d.y, d.z)) + V((1, .1, -.12)) * b.palm, (-1, -.1, .12), (-.1, -1, 0), (.8, .1, -1), .34)
    e0, t0 = etire(0); e1, t1 = etire(2.4); fin = poing(0)
    loin = lambda fd, nm, y=-.10: P((.26 * k, wt.y + y * k, C.z - .04), fd, nm, (.8, -.1, -.9)); dev = loin((-1, .2, .1), (0, -.3, -1), .02)
    def deux(t):
        """(gauche, droite)"""
        if t < 4.3: m = poing(t); return m, m
        if t < 5.7: m = trajet(sol, (t - 4.3) / 1.4, 1.06); return m, m
        if t < 9.3: return plat, plat
        if t < 10.8: m = trajet(ret, (t - 9.3) / 1.5); return m, m
        if t < 13.8: return dosm, dosm
        if t < 15.1: m = trajet(joint, (t - 13.8) / 1.3); return m, m
        if t < 17.6: m = pousse(doux((t - 15.3) / .95)); return m, m
        if t < 18.5: u = (t - 17.6) / .9; return trajet([pousse(1), e0], u), trajet([pousse(1), dev, t0], u)
        if t < 20.9: return etire(t - 18.5)
        if t < 21.8: u = (t - 20.9) / .9; n = loin((-.4, .5, .8), (-1, 0, 0)); return trajet([e1, n, t0], u), trajet([t1, n, e0], u)
        if t < 24.2: return etire(t - 21.8)[::-1]
        u = (t - 24.2) / .9; return trajet([t1, loin((-.2, 1, 0), (-1, 0, 0)), fin], u), trajet([e1, fin], u)
    F = 25.2
    def f(b, u): t = (u % 1) * F; g, d = deux(t); return pose(t, bras(b, g), bras(b, d))
    return Clip([K(t, f(b, t / F)) for t in (.85, 5.7, 6.6, 10.0, 11.7, 15.2, 17.0, 19.4)] + [K(F, f(b, 0))], fn=f, dur=F, view=52, elev=14, props=[Prop('tapis', at=(0, .05, 0))])
