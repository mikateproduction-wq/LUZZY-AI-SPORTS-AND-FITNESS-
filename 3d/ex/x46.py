"""Grand écart facial assis : buste droit mains derrière, puis le poids avance, les mains passent devant, tenue en respirant."""
from poses import *
import bisect

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur)]. Aucun dépassement, paliers immobiles, départs et arrivées freinés."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'lowerarm_{s}'].transposed() @ R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * lerp(d0.length, d1.length, k); po = tri(R['spine_03'].transposed() @ p0.lerp(p1, k))
    R, p = b.solve([(P.but(**{'a' + s: Hand(tri(w), 'monde', elbow=po)}), 1)]); h = R[f'lowerarm_{s}'] @ h0.to_quaternion().slerp(h1.to_quaternion(), k).to_matrix(); fd, nm = h @ f0, h @ b.m0[s]
    H = Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=po, curl=lerp(G0.curl, G1.curl, k))
    if w.z < .35:                                            # la main se présente au-dessus du sol : aucun doigt ne le traverse
        R, p = b.solve([(P.but(**{'a' + s: H}), 1)]); bas = min((p[n] + R[n] @ (b.t[n] - b.h[n])).z for n in (f'{f}_03_{s}' for f in FINGERS + ('thumb',))); H.pos = (H.pos[0], H.pos[1], H.pos[2] + max(0, .011 - bas))
    return H

def passe(b, P, s, G0, M, G1, k):
    """Trajet courbe de la main de G0 à G1, attiré par M au milieu : contourne le corps d'un seul geste, sans arrêt."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    return melange(b, P, s, melange(b, P, s, G0, M, k), melange(b, P, s, M, G1, k), k)

def fige(b, P):
    """Même pose, hauteur du bassin déjà calculée : les réglages suivants vont plus vite."""
    R, p = b.solve([(P, 1)]); h = p['pelvis'] - R['pelvis'] @ (b.h['pelvis'] - b.hip0); return P.but(hips=(h.x, -h.y, h.z), rest=None)

def surface(b, P, z, x=0):
    """Épaisseur de la cuisse gauche devant l'os, à la distance z sous la hanche : la main s'y pose sans entrer dedans."""
    v = peau(b, P, 'thigh_l', 'thigh_tw_l'); Q, o = b.F['cuisse_l']; q = (v - np.array(o)) @ np.array(Q); return float(-q[(abs(q[:, 0] - x) < .035) & (abs(q[:, 2] - z) < .06)][:, 1].min())

def peau(b, P, *os):
    """Points de la peau portés par ces os, pour la pose P (Blender : gauche, arrière, haut)."""
    return b.skin(*b.solve([(P, 1)]), np.isin(b.domb, [b.gi[g] for g in os]))

def cherche(f, lo, hi, n=14):
    """Dichotomie : dernière valeur (de lo vers hi) où f est vraie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) else (lo, m)
    return lo

def souffle(t, a, z, T):
    """Respiration de a à z : 0 au repos, 1 poumons pleins. T = durée d'un cycle."""
    return 0 if t <= a or t >= z else (1 - math.cos(2 * math.pi * (t - a) / T)) / 2

def jambes_sol(b, x=None, ouvre=0, genou=5, pointe=0, **k):
    """Assis, jambes posées au sol, rotules et orteils vers le plafond, talons au contact du sol. x = écart des chevilles (None = pieds joints), ouvre = angle de chaque jambe."""
    d = b.leg * math.cos(rad(genou / 2)); z = b.ankle; joint = x is None and not ouvre; X = b.hipw + d * math.sin(rad(ouvre)) if ouvre else (.06 if joint else x); P = None
    for _ in range(5):
        hz = b.solve([(P, 1)])[1]['thigh_l'].z if P else .09; y = math.sqrt(d * d - (X - b.hipw) ** 2 - (z - hz) ** 2)
        j = Ankle((X, y, z), pole=(0, 0, 1), foot=pointe); P = Pose(hips=(0, 0, .10), rest=('fesses',), l=j, r=j).but(**k); f = peau(b, P, 'foot_l', 'ball_l'); z -= f[:, 2].min() - .001
        if joint: X -= f[:, 0].min() - .004
    return P

def glisse(b, P):
    """Renvoie main(y) : paume posée sur le dessus de la jambe, à la distance y vers l'avant, qui suit la pente de la cuisse et du tibia."""
    S = peau(b, P, 'thigh_l', 'thigh_tw_l', 'calf_l', 'foot_l'); q = b.solve([(P, 1)])[1]; h, a = q['thigh_l'], q['foot_l']; ya = -a.y; top = []
    for y in np.arange(.12, ya - .03, .05): x = lerp(h.x, a.x, y / ya); v = S[(abs(-S[:, 1] - y) < .024) & (abs(S[:, 0] - x) < .045)]; top.append((float(y), float(v[:, 2].max())))
    def main(y, dx=.006):
        z = lambda v: piste(v, top); m = (z(y + .06) - z(y - .06)) / .12; return Hand((lerp(h.x, a.x, y / ya) + dx, y, z(y) + .015), 'monde', dir=(-.05, 1, m), normal=(0, m, -1), elbow=(1, -.35, .05), curl=.08)
    return main

def table_portee(b, corps, main, k, n=10):
    """Pour chaque avancée du buste v de 0 à 1 : distance y où la main touche la jambe avec le bras tendu à la fraction k(v)."""
    def loin(v, y): g = main(y); p = b.solve([(corps(v).but(al=g, ar=g), 1)])[1]; return b.err['bras_l'] < 1e-4 and (p['upperarm_l'] - p['hand_l']).length < k(v) * b.arm
    return [(i / n, cherche(lambda y: loin(i / n, y), .16, 1.0, 12)) for i in range(n + 1)]

def clip(b):
    u = b.u; OUV = 60; droit = jambes_sol(b, ouvre=OUV, genou=4, pointe=4); ARR, DOS = -13, 13
    def corps(p, d, n=0): return droit.but(pitch=p, spine=(d, 0, 0), neck=(n, 0, 0))
    ep = lambda P: b.solve([(P, 1)])[1]['upperarm_l']
    # mains derrière, talon de la main un peu décollé : l'appui se fait sur les doigts
    e = ep(corps(ARR, -3)); L, zd = .975 * b.arm, b.wristz + .028 * u; rec = max(.11 * u, math.sqrt(max(0, L * L - (e.z - zd) ** 2 - (.05 * u) ** 2))); bx, by = b.shw + .05 * u, -e.y - rec; zw = max(zd, e.z - math.sqrt(L * L - rec * rec - (.05 * u) ** 2)); ta = math.asin(min(.7, (zw - b.wristz) / (.15 * u)))
    def derriere(): c, n = math.cos(ta), math.sin(ta); return Hand((bx + .45 * b.palm, by - .89 * b.palm, zw - .022 - n * b.palm), 'monde', dir=(.45 * c, -.89 * c, -n), normal=(-.45 * n, .89 * n, -c), elbow=(.5, -1, 0), curl=0)
    # P1 = première inclinaison où les mains atteignent le sol devant, PB = bassin basculé dans la tenue
    PB = 40; P1 = max(12, cherche(lambda p: ep(corps(p, 5)).z - b.wristz > .90 * b.arm, 5, 36)); e1, e2 = ep(corps(P1, 5)), ep(corps(PB, DOS)); loin = lambda e, k: -e.y + math.sqrt(max(.01, (k * b.arm) ** 2 - (e.z - b.wristz) ** 2)) + b.palm
    Y1, Y2 = loin(e1, .95), loin(e2, .955); X = .75 * b.shw
    devant = lambda y, z=0: Hand((X, y, .012 + z), 'monde', dir=(.10, 1, 0), normal=(0, 0, -1), elbow=(.9, -.45, -.1), curl=0)
    haut = Arm(75, 60, 0, 15, pron=-20, curl=.1)             # les mains passent par-dessus les cuisses
    ym = .55 * Y1 + .45 * Y2; A, D = 5.3, 14.0
    def bras(P, s, q):
        c = 0 if s == 'l' else .35                           # une main après l'autre
        if q < 2.2 + c: return passe(b, P, s, derriere(), haut, devant(Y1), piste(q, [(.40 + c, 0), (2.2 + c, 1)]))
        d = 0 if s == 'l' else .5; y = piste(q, [(3.0 + d, Y1), (3.5 + d, ym), (4.0 + d, ym), (4.5 + d, Y2)]); z = sum(.035 * math.sin(math.pi * (q - a)  / .5) ** 2 for a in (3.0 + d, 4.0 + d) if 0 < q - a < .5)
        return devant(y, z)
    def f(b, w):
        t = w * D; q = piste(t, [(0, 0), (A, A), (9.7, A), (13.7, 0), (D, 0)]); r = souffle(t, 5.3, 9.7, 2.2)
        p = piste(q, [(0, ARR), (.75, ARR), (2.2, P1), (2.6, P1 + 1.5), (4.8, PB)]); k = piste(q, [(2.5, 0), (4.8, 1)]); d = piste(q, [(0, -3), (.9, -3), (2.2, 5), (4.8, DOS)])
        P = fige(b, corps(p, d - 2.2 * r, lerp(piste(q, [(0, 5), (1.5, 0)]), -10, k) + 1.6 * r).but(shrug=r))
        P.al, P.ar = bras(P, 'l', q), bras(P, 'r', q); return P
    return Clip(fn=f, dur=D, view=32, elev=20, props=[Prop('tapis', at=(0, .30 * u, 0), size=(1.95 * u, 1.45 * u, .012))])
