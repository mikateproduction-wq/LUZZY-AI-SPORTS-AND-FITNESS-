"""Crunch oblique debout : mains derrière la tête, un genou monte et le coude opposé vient à sa rencontre, on serre, on revient, puis l'autre côté. Bassin de face, pied d'appui fixe."""
from poses import *
import bisect

def piste(t, *pts):
    """Courbe lisse passant par pts = (t, valeur ou triplet) : aucun dépassement, paliers immobiles."""
    if isinstance(pts[0][1], tuple): return tuple(piste(t, *[(p[0], p[1][i]) for p in pts]) for i in range(len(pts[0][1])))
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def fondu(b, P, s, A, B, k):
    """Jambe s de la pose P entre deux intentions A et B (k de 0 à 1) : cheville, direction du genou et pointe du pied se mélangent."""
    if k <= 0 or k >= 1: return B if k >= 1 else A
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []
    for g in (A, B):
        R, p = b.solve([(P.but(**{s: g}), 1)]); h, c, a = p[f'thigh_{s}'], p[f'calf_{s}'], p[f'foot_{s}']; x = (a - h).normalized(); m = c - h; m -= x * m.dot(x)
        q.append((a, m.normalized(), math.degrees((R[f'foot_{s}'] @ b.foot0[s]).angle(c - a)) - 90))
    return Ankle(tri(q[0][0].lerp(q[1][0], k)), 'monde', pole=tri(q[0][1].lerp(q[1][1], k)), foot=lerp(q[0][2], q[1][2], k))

def main(e): return Hand((.070, -.066, .055), 'tete', dir=(-.55, -.45, .55), normal=(-.7, .7, .05), elbow=e, curl=.12)

def rencontre(b, pose, x, sigma, ecart):
    """Règle x (inclinaisons et angles) pour que le coude droit arrive juste devant et au-dessus du genou gauche, en restant près des valeurs de départ."""
    x0, x, sigma = np.array(x, float), np.array(x, float), np.array(sigma, float)
    def res(x):
        p = b.solve([(pose(x), 1)])[1]; g, h, a = p['calf_l'], p['thigh_l'], p['foot_l']; n = ((g - h).normalized() + (g - a).normalized()).normalized()
        d = p['lowerarm_r'] - g
        return np.concatenate([[(d.length - ecart) / .006], np.array(d.normalized() - n) / .5, (x - x0) / sigma])      # distance précise, direction souple : le dos ne s'enroule pas trop
    for _ in range(20):
        r = res(x); J = np.array([(res(x + np.eye(len(x))[i] * .5) - r) / .5 for i in range(len(x))]).T; x = x - np.linalg.lstsq(J, r, rcond=None)[0]
    return x

def clip(b):
    u, H = b.u, 2.8; X = b.hipw * .80; zb = b.hip_h(7) - .004; large = (1, -.05, .1)
    appui = Plant(X, 0, yaw=5, knee=(.09, 1, .05))
    def serre(x, dx=-X * .72):
        pitch, flex, rot, cuisse, ab, cx, cz, cote_, cy = x
        return Pose(hips=(dx, .01, zb), pitch=pitch, spine=(flex, cote_, rot), neck=(4, 0, rot * .08), l=Leg(cuisse + pitch, ab, 0, 108, 14), r=appui, al=main((.95, .1, .15)), ar=main((cx / 100, cy / 100, cz / 100)))
    essais = [rencontre(b, serre, (5, 42, 34, 104, -4, cx, cz, -5, cy), (2.5, 4, 4, 5, 2.5, 40, 40, 3, 40), .10 * u) for cx, cz, cy in ((20, -50, 100), (0, -100, 60), (30, -100, 20)) if b.name == 'homme']
    def note(x):
        p = b.solve([(serre(x), 1)])[1]; return abs((p['lowerarm_r'] - p['calf_l']).length - .10 * u) * 100 + abs(x[1] - 42) * .3 + max(0, x[3] - 108)
    S = serre(min(essais, key=note) if b.name == 'homme' else (7, 50, 30, 108, -2, -60, -50, -8, 70))      # femme : buste long, bras courts, réglage trouvé par recherche large
    def cote(t):
        """Appui à droite : genou gauche vers coude droit."""
        dx = piste(t, (.0, 0), (.62, -X * .72), (2.1, -X * .72), (2.8, 0)); k = piste(t, (.22, 0), (1.15, 1), (1.5, 1), (2.5, 0)); v = lambda i, j: tuple(lerp(p, q, k) for p, q in zip(i, j))
        P = Pose(hips=(dx, .01, zb), pitch=S.pitch * k, spine=v((0, 0, 0), S.spine), neck=v((0, 0, 0), S.neck), r=appui, al=main(v(large, S.al.elbow)), ar=main(v(large, S.ar.elbow)))
        m = piste(t, (.10, 0), (.50, 1), (2.22, 1), (2.66, 0)); sol = Plant(X, .02 * u * m, .05 * u * m, yaw=5, heel=24 * m, knee=(.09, 1, .05)); j = S.l
        air = Leg(*piste(t, (.25, (22, 1, 2, 50, -6)), (1.15, (j.flex, j.abd, j.rot, j.knee, j.foot)), (1.5, (j.flex, j.abd, j.rot, j.knee, j.foot)), (2.48, (22, 1, 2, 50, -6))))
        P.l = fondu(b, P, 'l', sol, air, piste(t, (.22, 0), (.58, 1), (2.12, 1), (2.52, 0))); return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=28)
