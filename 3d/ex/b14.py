"""Posture de l'enfant : à genoux, gros orteils joints, fesses vers les talons, buste entre les cuisses, bras longs, respiration dans le dos."""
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

def clip(b):
    u = b.u; xk = .24 * u; bas = ('foot_l', 'ball_l')
    # genoux écartés, gros orteils joints
    base = lambda sh: Pose(hips=(0, 0, b.kneez + b.L1), l=Kneel(xk, 0, shin=sh), r=Kneel(xk, 0, shin=sh))
    sh = -cherche(lambda a: peau(b, base(-a), *bas)[:, 0].min() > .003, 0, 35); jam = Kneel(xk, 0, shin=sh); L = math.sqrt(b.L1 ** 2 - (xk - b.hipw) ** 2)
    def corps(a, pitch=0, dos=0, nuque=0):                   # a = angle des cuisses avec la verticale : 0 = à genoux droit
        return Pose(hips=(0, -L * math.sin(rad(a)), b.kneez + L * math.cos(rad(a))), pitch=pitch, spine=(dos, 0, 0), neck=(nuque, 0, 0), l=jam, r=jam)
    def ecrase(a, p=6, d=0):                                 # de combien les fesses entrent dans les talons ; genou plié à 155° au plus
        P = corps(a, p, d); q = b.solve([(P, 1)])[1]
        if math.degrees((q['calf_l'] - q['thigh_l']).angle(q['foot_l'] - q['calf_l'])) > 155: return 1
        F, S = peau(b, P, 'foot_l'), peau(b, P, 'pelvis', 'thigh_tw_l'); m = -1
        for x in np.arange(.02, .16, .02):
            for y in np.arange(.25, .60, .02):
                f, g = (V_[(abs(V_[:, 0] - x) < .015) & (abs(V_[:, 1] - y) < .015)] for V_ in (F, S))
                if len(f) and len(g): m = max(m, f[:, 2].max() - g[:, 2].min())
        return m
    AS = cherche(lambda a: ecrase(a) < .022, 35, 72, 10)     # fesses posées sur les talons
    DOS, NQ = 30, -6
    AF = AS
    for _ in range(3):                                       # le buste descend jusqu'à poser le front sur le tapis, les fesses reculent encore vers les talons
        PB = cherche(lambda p: peau(b, corps(AF, p, DOS, NQ), 'head')[:, 2].min() > .001, 30, 100, 14); AF = cherche(lambda a: ecrase(a, PB, DOS) < .03, AS - 4, 72, 10)
    PI = PB - cherche(lambda d: peau(b, corps(AF, PB - d, DOS + 4, NQ - 3), 'head')[:, 2].min() < .001, 0, 8, 10)      # poumons pleins : le dos se bombe, le front reste posé
    fond = corps(AF, PB, DOS, NQ); e = b.solve([(fond, 1)])[1]['upperarm_l']; mx = b.shw * .92
    sol = Hand((mx, -e.y + math.sqrt((.975 * b.arm) ** 2 - (e.z - b.wristz) ** 2) + b.palm, .012), 'monde', dir=(-.04, 1, 0), normal=(0, 0, -1), elbow=(.75, -.8, .1), curl=0)
    pend = Arm(2, 7, 0, 12); ass = corps(AS, 4); zc = -(.30 if b.name == 'homme' else .25) * u; m = (surface(b, ass, zc - .06) - surface(b, ass, zc + .07)) / .13
    cuisse = Hand((0, surface(b, ass, zc) + .016, zc), 'cuisse', dir=(-.12, m, -1), normal=(0, -1, -m), elbow=(1, -.5, -.1), curl=.10)
    vers = Arm(118, 4, 0, 6, curl=0); A, D = 4.7, 12.4
    def f(b, w):
        t = w * D; q = piste(t, [(0, 0), (A, A), (8.9, A), (12.1, 0), (D, 0)]); r = souffle(t, 4.7, 9.1, 2.2)       # aller, tenue en respirant, retour par le même chemin
        a = piste(q, [(0, 2), (.25, 2), (1.75, AS), (2.1, AS), (4.4, AF), (A, AF)]); k = piste(q, [(2.0, 0), (4.5, 1)])
        p = piste(q, [(0, 0), (.25, 0), (1.0, 17), (1.8, 4), (2.05, 4), (4.5, PB)]); d = piste(q, [(0, 0), (1.9, 0), (4.1, DOS)])
        P = fige(b, corps(a, p + (PI - PB) * r * k, d + 4 * r * k, lerp(-p * .35, NQ, k) - 3 * r * k)); P.shrug = 1.2 * r * k
        km, ks = piste(q, [(.55, 0), (1.75, 1)]), piste(q, [(2.0, 0), (4.35, 1)])
        for s in 'lr': setattr(P, 'a' + s, passe(b, P, s, pend, Arm(52, 12, 0, 22, curl=.1), cuisse, km) if ks <= 0 else passe(b, P, s, cuisse, vers, sol, ks))
        return P
    return Clip(fn=f, dur=D, view=68, elev=14, props=[Prop('tapis', at=(0, .02, 0), size=(.90, 2.05 * u, .012))])
