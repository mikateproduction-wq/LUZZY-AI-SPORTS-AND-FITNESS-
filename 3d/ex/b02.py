from poses import *
# 2 sauts classiques, puis la version sans saut : un pas sur le côté à gauche, un pas à droite.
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
    P, L = .075 * b.u, .36 * b.u                                  # pieds joints, pieds écartés
    K_ = []; dz = b.ankle - b.ballz
    ouvre = lambda x: 6 + 22 * (x - P)                             # ouverture des pieds, en degrés
    recul = lambda pli: -.0022 * (pli - 10)                        # le bassin recule un peu quand les genoux fléchissent
    def cle(t, genou, bras, l=(P, 0, 0), r=(P, 0, 0), cx=0, coude=14):
        """l, r = (écart, hauteur, talon) ; la hauteur du bassin vient de la jambe d'appui et de la flexion du genou."""
        z = []; hy = recul(genou)
        for (x, zz, he), c in ((l, -cx), (r, cx)):
            d = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(genou))); H = rad(he); Y = rad(ouvre(x)); e = b.foot * (1 - math.cos(H)) + dz * math.sin(H)     # e = avancée de la cheville quand le talon se lève
            if zz <= min(l[1], r[1]) + 1e-6: z.append(zz + b.ballz + b.foot * math.sin(H) + dz * math.cos(H) + math.sqrt(d * d - (x + e * math.sin(Y) + c - b.hipw) ** 2 - (.02 + e * math.cos(Y) - hy) ** 2))
        K_.append((t, dict(cx=cx, hz=min(z), xl=l[0], zl=l[1], hl=l[2], xr=r[0], zr=r[1], hr=r[2], bras=bras, coude=coude, tour=max(0, bras - 60) * .5, g=genou)))
    def saut(t):
        s = lambda x, z, h: dict(l=(x, z, h), r=(x, z, h))
        cle(t + .00, 14, 8); cle(t + .11, 32, 12, coude=20); cle(t + .23, 18, 55, **s(P + .01, 0, 27)); cle(t + .35, 32, 105, **s((P + L) / 2, .10, 26))
        cle(t + .47, 24, 146, **s(L, 0, 20)); cle(t + .56, 35, 165, **s(L, 0, 2)); cle(t + .64, 37, 170, **s(L, 0, 0), coude=18); cle(t + .76, 20, 146, **s(L - .01, 0, 27))
        cle(t + .88, 32, 98, **s((P + L) / 2, .10, 26)); cle(t + 1.00, 22, 48, **s(P, 0, 20)); cle(t + 1.10, 31, 14, **s(P, 0, 2))
    def pas(t, cote):
        W = L * 1.25; c = W * .46
        def k(tt, g, a, x, z, h, cx, co=14, h2=0):
            o, f = (x, z, h), (P, 0, h2); cle(t + tt, g, a, **(dict(l=o, r=f, cx=cx) if cote == 'l' else dict(l=f, r=o, cx=-cx)), coude=co)
        k(.00, 14, 8, P, 0, 0, 0); k(.18, 20, 22, P + .01, 0, 14, -.035); k(.40, 20, 92, P + (W - P) * .55, .055, 12, .05); k(.60, 17, 150, W, 0, 5, c * .85); k(.72, 20, 168, W, 0, 0, c, 18); k(.84, 20, 168, W, 0, 0, c, 18)
        k(.98, 17, 145, W - .01, 0, 14, c * .75); k(1.18, 20, 80, P + (W - P) * .45, .055, 12, .04); k(1.38, 18, 24, P, 0, 5, -.02)
    T = 0
    for _ in range(2): saut(T); T += 1.2
    for c in 'lr': pas(T, c); T += 1.55
    f = courbes(K_, T)
    def pose(b, u):
        v = f((u % 1) * T); B = Arm(3, v['bras'], v['tour'], v['coude'], curl=.1); pli = v['g']
        return Pose(hips=(v['cx'], recul(pli), v['hz']), pitch=2 + .22 * (pli - 10), neck=(-1 - .12 * (pli - 10), 0, 0),
                    l=Plant(v['xl'], .02, v['zl'], yaw=ouvre(v['xl']), heel=v['hl']), r=Plant(v['xr'], .02, v['zr'], yaw=ouvre(v['xr']), heel=v['hr']), al=B, ar=copy.copy(B))
    return Clip(fn=pose, dur=T, view=0)
