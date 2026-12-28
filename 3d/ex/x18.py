"""Marche du crabe : assis mains derrière, on lève les hanches, 8 pas vers l'avant (main droite et pied gauche, puis l'inverse), 8 pas en arrière, on se rassoit."""
from poses import *

def doux(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def crabe(b, zh, ye, ouv=.0, r1=.994, r0=.94, recul=.22):
    """Appui dos au sol sur les mains et les pieds, qui ne bougent pas. zh = hauteur des hanches bassin levé, ye = avance des épaules sur les poignets,
    r1 et r0 = tension des bras bassin levé et assis, recul = chemin des hanches vers l'avant pendant la montée.
    Renvoie (pose, y des pieds) ; pose(k, g, resp) : k = 0 assis, 1 bassin levé ; g = omoplates serrées ; resp = respiration."""
    X = b.shw * 1.04; e = b.hipw * 1.05; fes = np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'thigh_tw_l', 'thigh_tw_r')])
    def essai(hy, hz, pitch, k, yp, g=0, resp=0):
        el = (.25, -math.cos(rad(pitch)), -math.sin(rad(pitch))); m = Palm(X, 0, dir=(ouv, 1, 0), elbow=el); q = Plant(e, yp, yaw=3, knee=(.05, .3, 1))
        return Pose(hips=(0, hy, hz), pitch=pitch, spine=(lerp(10, 3, k) - 5 * g - resp, 0, 0), neck=(lerp(16, 6, k) + 2 * g + resp * .6, 0, 0), l=q, r=q, al=m, ar=m, shrug=-3 * g)
    def vise(hy, hz, r, *a):
        """Incline le buste jusqu'à ce que l'épaule soit à la distance r du poignet."""
        lo, hi = -100, -8                                                  # plus le buste est redressé, plus l'épaule est loin du poignet
        for _ in range(16):
            m = (lo + hi) / 2; q = b.solve([(essai(hy, hz, m, *a), 1)])[1]; s = q['upperarm_l']; d = math.dist((s.x, -s.y, s.z), (X, 0, b.wristz)); lo, hi = (m, hi) if d < r else (lo, m)
        return essai(hy, hz, lo, *a), q
    hy = b.shh * .95
    for _ in range(8): p, q = vise(hy, zh, b.arm * r1, 1, hy + .4); hy += ye + q['upperarm_l'].y
    zk = b.ankle + b.L2 * .9985; yp = hy + math.sqrt(max(0, b.L1 ** 2 - (zk - zh) ** 2)) + b.L2 * .03; z0 = .10
    for _ in range(4): z0 -= b.skin(*b.solve([(essai(hy - recul * b.u, z0, -30, 0, yp), 1)]), fes)[:, 2].min()
    memo = {}
    def pose(k, g=0, resp=0):
        c = (round(k, 4), round(g, 3), round(resp, 3))
        if c not in memo: memo[c] = vise(lerp(hy - recul * b.u, hy, k), lerp(z0, zh, k), b.arm * lerp(r0, r1, k), k, yp, g, resp)[0]
        return memo[c]
    return pose, yp
def suit(T, X, t):
    """Courbe lisse sans dépassement passant par les points (T, X), immobile aux deux bouts."""
    T, X = np.array(T, float), np.array(X, float); h = np.diff(T); d = np.diff(X) / h; m = np.zeros(len(T)); t = min(max(t, T[0]), T[-1])
    for i in range(1, len(T) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(h) - 1)); s = (t - T[i]) / h[i]
    return float((1 + 2 * s) * (1 - s) ** 2 * X[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * X[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])

def marche(t, N, T):
    """N pas de durée T, en longueurs de pas : avance du corps, puis (position, levée) de la main et du pied de chaque paire. La main part un instant avant le pied."""
    inc = lambda k: .5 if k in (0, N - 1) else 1
    def membre(i0, t, a, z):
        pos = lev = 0
        for k in range(i0, N, 2): u = (t / T - k - a) / (z - a); pos += inc(k) * doux(u); lev += math.sin(math.pi * u) ** 2 if 0 < u < 1 else 0
        return pos, lev
    n = range(N + 1); c = suit([k * T for k in n], [(membre(0, k * T, 0, 1)[0] + membre(1, k * T, 0, 1)[0]) / 2 for k in n], t)
    return c, membre(0, t, .02, .86), membre(0, t, .12, .97), membre(1, t, .02, .86), membre(1, t, .12, .97)

def clip(b):
    N, T, S = 8, .48, .26 * b.u; r1 = math.sqrt(.974 ** 2 - (S / 4 / b.arm) ** 2); pose, yp = crabe(b, .435 * b.u, -.030 * b.u, ouv=.35, r1=r1); haut = pose(1); L = S * (N - 1) / 2       # L = distance parcourue
    LV, D1 = (.25, 1.20), 1.40; D2 = D1 + N * T + .30; FI = D2 + N * T; PO = (FI + .15, FI + 1.25); D = PO[1] + .30
    def f(b, u):
        t = (u % 1) * D; k = doux((t - LV[0]) / (LV[1] - LV[0])) - doux((t - PO[0]) / (PO[1] - PO[0])); p = pose(k)
        c, md, pg, mg, pd = marche(t - D1, N, T) if t < D2 - .15 else marche(FI - t, N, T)
        y = lambda v: v * S - L / 2 - yp / 2; tw = 2 * (mg[0] - md[0])                             # les épaules accompagnent à peine la main qui avance
        main = lambda m: Palm(p.al.x, y(m[0]), .050 * b.u * m[1], dir=(.35, 1, -.30 * m[1]), elbow=p.al.elbow)
        pied = lambda m: Plant(p.l.x, yp + y(m[0]), .055 * b.u * m[1], yaw=3, heel=9 * m[1], knee=(.05, .3, 1))
        return p.but(hips=(0, p.hips[1] + y(c), p.hips[2]), spine=(p.spine[0], 0, -tw), neck=(p.neck[0] + 8 * k, 0, tw * .8), l=pied(pg), r=pied(pd), al=main(mg), ar=main(md))
    return Clip(fn=f, dur=D, view=66, elev=11, props=[Prop('tapis', size=(.85, (2.0 * b.u + L), .012))])
