"""Étirement PNF des ischio-jambiers, sur le dos : la cuisse pousse contre les mains, on relâche, on va plus loin ; deux cycles par jambe."""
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
    u = b.u; plat = dos(b); NQ = cherche(lambda n: peau(b, plat.but(neck=(n, 0, 0)), 'head')[:, 2].min() > .002, 25, -30); plat = plat.but(neck=(NQ, 0, 0)); repos = plat.al; repos.curl = 0
    psi, r, dm = 50, b.thighr + .016, .235 * u; c, n = math.cos(rad(psi)), math.sin(rad(psi))
    # deux mains croisées derrière la cuisse : la gauche par l'extérieur, la droite par l'intérieur
    ext = Hand((r * n, -r * c, -dm - .018), 'cuisse_l', dir=(-c, -n, -.15), normal=(-n, c, 0), elbow=(1, -.2, -.45), curl=.42)
    inte = Hand((-r * n, -r * c - .006, -dm + .026), 'cuisse_l', dir=(c, -n, -.15), normal=(n, c, 0), elbow=(1, -.2, -.45), curl=.42)
    fb = cherche(lambda a: peau(b, plat.but(r=Leg(a, 4, 5, 2, 25)), 'foot_r', 'ball_r')[:, 2].min() < .001, -8, 12); bas = Leg(fb, 4, 5, 2, 25); T = 8.0
    levee = lambda fl, ge, po=15: plat.but(l=Leg(fl, 1, 0, ge, po), r=bas)
    def loin(fl): b.solve([(levee(fl, 33).but(al=ext, ar=inte), 1)]); return max(b.err['bras_l'], b.err['bras_r']) > 1e-4
    C = max(101, cherche(loin, 90, 130) + 1)                 # cuisse la plus loin des mains, bras tendus : position de la contraction
    def cote(t):                                             # jambe gauche levée. Deux cycles : pousser 1 s contre les mains, relâcher, descendre plus loin
        fl = piste(t, [(.15, fb), (1.5, C + 5), (1.65, C + 5), (2.0, C), (2.6, C), (3.6, C + 10), (4.15, C + 10), (4.5, C + 5), (5.05, C + 5), (6.05, C + 15), (6.65, C + 15), (7.9, fb)])
        ge = piste(t, [(.15, 2), (.85, 62), (1.5, 30), (1.65, 30), (2.0, 33), (2.6, 33), (3.6, 22), (4.15, 22), (4.5, 25), (5.05, 25), (6.05, 14), (6.65, 14), (7.2, 40), (7.9, 2)])
        po = piste(t, [(.15, 25), (1.5, 15), (1.65, 15), (2.0, -8), (2.6, -8), (3.2, 15), (4.15, 15), (4.5, -8), (5.05, -8), (5.65, 15), (6.65, 15), (7.9, 25)])
        P = plat.but(l=Leg(fl, lerp(4, 1, min(1, fl / 100)), lerp(5, 0, min(1, fl / 100)), ge, po), r=bas); k = piste(t, [(.25, 0), (1.55, 1), (6.65, 1), (7.8, 0)]); P = fige(b, P)
        P.al, P.ar = passe(b, P, 'l', repos, Arm(55, 26, 0, 25, curl=.1), ext, k), passe(b, P, 'r', repos, Arm(75, 14, 0, 45, curl=.1), inte, k); return P
    def f(b, w): t = (w % 1) * 2 * T; return cote(t) if t < T else cote(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=74, elev=14, props=[Prop('tapis', at=(0, .08 * u, 0), size=(.80, 1.95 * u, .012))])
