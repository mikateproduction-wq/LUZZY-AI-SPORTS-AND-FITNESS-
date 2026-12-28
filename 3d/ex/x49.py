from poses import *
# Power jack : saut pieds écartés, réception directement en demi-squat bras en l'air, saut retour pieds joints et on se redresse.
def courbes(K, T):
    """Courbes lisses et périodiques passant par des repères (t, {canal: valeur}) ; un canal absent garde sa valeur précédente."""
    noms = list(K[0][1]); etat = {}; X = []
    for t, d in K: etat = {**etat, **d}; X.append([etat[n] for n in noms])
    t = np.array([k[0] for k in K]); X = np.array(X, float); t = np.concatenate(([t[-1] - T], t, [t[0] + T, t[1] + T])); X = np.vstack((X[-1:], X, X[:2]))
    h = np.diff(t)[:, None]; d = np.diff(X, axis=0) / h; m = np.zeros_like(X); a, c = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * c > 1e-12
    m[1:-1][ok] = (np.broadcast_to(w1 + w2, a.shape)[ok]) / (np.broadcast_to(w1, a.shape)[ok] / a[ok] + np.broadcast_to(w2, a.shape)[ok] / c[ok])
    def f(x):
        i = int(np.clip(np.searchsorted(t, x, 'right') - 1, 1, len(t) - 3)); H = t[i + 1] - t[i]; s = (x - t[i]) / H
        return dict(zip(noms, (1 + 2 * s) * (1 - s) ** 2 * X[i] + s * (1 - s) ** 2 * H * m[i] + s * s * (3 - 2 * s) * X[i + 1] + s * s * (s - 1) * H * m[i + 1]))
    return f

def clip(b):
    P, L = .075 * b.u, .40 * b.u; dz = b.ankle - b.ballz; K_ = []
    def cle(t, genou, buste, bras, x, z=0, talon=0, coude=14):
        """genou = flexion ; le bassin recule avec la flexion et sa hauteur vient de la longueur hanche-cheville."""
        d = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(genou))); H = rad(talon); y = -.0021 * b.leg / .9 * max(0, genou - 14)
        ay = .02 + b.foot * (1 - math.cos(H)) + dz * math.sin(H); az = z + b.ballz + b.foot * math.sin(H) + dz * math.cos(H)
        K_.append((t, dict(hy=y, hz=az + math.sqrt(d * d - (x - b.hipw) ** 2 - (y - ay) ** 2), x=x, z=z, talon=talon, buste=buste, bras=bras, coude=coude)))
    T = 1.7
    for o in (0, T):
        cle(o + .00, 8, 1, 8, P); cle(o + .10, 12, 3, 9, P); cle(o + .24, 40, 15, 14, P, coude=22); cle(o + .37, 10, 5, 58, P, 0, 27); cle(o + .49, 30, 9, 108, (P + L) / 2, .10, 24)
        cle(o + .61, 30, 13, 143, L, 0, 18); cle(o + .74, 66, 25, 163, L, 0, 1); cle(o + .88, 82, 31, 170, L); cle(o + .96, 82, 31, 170, L)
        cle(o + 1.10, 52, 20, 162, L, 0, 3); cle(o + 1.20, 19, 7, 140, L - .01, 0, 27); cle(o + 1.32, 34, 7, 92, (P + L) / 2, .11, 24); cle(o + 1.44, 16, 5, 44, P, 0, 18); cle(o + 1.55, 25, 8, 14, P, 0, 1)
    f = courbes(K_, 2 * T)
    def pose(b, u):
        v = f((u % 1) * 2 * T); e = (v['x'] - P) / (L - P); yaw = 6 + 19 * e; B = Arm(3 + .12 * v['buste'], v['bras'], max(0, v['bras'] - 60) * .5, v['coude'], curl=.1); q = v['buste']
        J = Plant(v['x'], .02, v['z'], yaw=yaw, heel=v['talon'], knee=(math.tan(rad(yaw + 4 * e)), 1, .1))
        return Pose(hips=(0, v['hy'], v['hz']), pitch=q, spine=(-.12 * q, 0, 0), neck=(-.62 * q, 0, 0), l=J, r=copy.copy(J), al=B, ar=copy.copy(B))
    return Clip(fn=pose, dur=2 * T, view=35)
