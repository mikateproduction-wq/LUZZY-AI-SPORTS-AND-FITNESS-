from poses import *
# Mountain climbers croisés : planche haute, genou droit vers le coude gauche puis genou gauche vers le coude droit, à rythme rapide.

def pied_haut(b, heel=72):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

def pose_epaules(b, p, ep):
    """Glisse le bassin pour que le milieu des vraies épaules (omoplates comprises) soit en ep."""
    for _ in range(4):
        _, q = b.solve([(p, 1)]); s = (q['upperarm_l'] + q['upperarm_r']) / 2; p = p.but(hips=(p.hips[0] + ep[0] - s.x, p.hips[1] + ep[1] + s.y, p.hips[2] + ep[2] - s.z))
    return p, b.F['poitrine'][1], q

def tend(b, p, q):
    """Règle l'angle du pied posé pour que la jambe arrière reste tendue, orteils fixes."""
    for s in 'lr':
        X = getattr(p, s)
        if isinstance(X, Toes):
            lo, hi = 45, 110; h = q[f'thigh_{s}']
            for _ in range(16):
                m = (lo + hi) / 2; y, z = pied_haut(b, m); d = math.dist((h.x, -h.y, h.z), (X.x if s == 'l' else -X.x, X.y + y, z)); lo, hi = (m, hi) if d > b.leg * .999 else (lo, m)
            p = p.but(**{s: Toes(X.x, X.y, heel=lo)})
    return p

def suit(T, X, t):
    """Courbe lisse sans dépassement passant par les points (T, X)."""
    T, X = np.array(T, float), np.array(X, float); h = np.diff(T); d = np.diff(X) / h; m = np.zeros(len(T)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(T) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(h) - 1)); s = (t - T[i]) / h[i]
    return float((1 + 2 * s) * (1 - s) ** 2 * X[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * X[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])

# trajet d'une jambe : temps depuis le décollage du pied, flexion de hanche, écart, genou, pointe de pied
VOL, LEVE, H = .60, .13, .47                                        # durée en l'air, décollage (= pose de l'autre pied), intervalle entre deux genoux
TRAJET = [(.13, 40, 14, 64, -14), (.20, 88, 15, 114, 27), (.30, 118, -24, 133, 46), (.40, 88, 15, 116, 27), (.47, 42, 13, 66, -14)]

def clip(b):
    main = Palm(b.shw, 0, elbow=(.75, -.75, -.15)); py, pz = pied_haut(b); L = b.shh + b.leg * .999; zs = b.wristz + b.arm * .99; c = V((0, 0, zs))
    for _ in range(5):                                          # tête, bassin et talons sur une même droite
        a = math.asin((c.z - pz) / L); yo = -c.y - L * math.cos(a) - py; pied = Toes(b.hipw, yo, heel=72)
        base, c, _ = pose_epaules(b, Pose(hips=(0, -c.y - b.shh * math.cos(a), c.z - b.shh * math.sin(a)), pitch=86 - math.degrees(a), spine=(8, 0, 0), neck=(-9, 0, 0), l=pied, r=pied, al=main, ar=main), (0, 0, zs))
    N, t0 = 6, .5; fin = t0 + (N - 1) * H + VOL; haut = math.degrees(.038 * b.u / b.shh)       # le bassin monte de quelques cm : sans cela le genou racle le sol
    def pose(t):
        j = {}
        for i in range(N):
            u = t - t0 - i * H
            if LEVE - 1e-6 <= u <= VOL - LEVE + 1e-6: X = list(zip(*TRAJET)); j['r' if i % 2 == 0 else 'l'] = Leg(suit(X[0], X[1], u), suit(X[0], X[2], u), 0, suit(X[0], X[3], u), suit(X[0], X[4], u))
        k = _doux((t - t0 + .30) / .34) - _doux((t - fin + .04) / .32)
        w = sum((1 if i % 2 == 0 else -1) * _doux((t - t0 - i * H - .11) / .19) * _doux((t0 + i * H + VOL - .11 - t) / .19) for i in range(N))
        p, _, q = pose_epaules(b, tourne(base.but(pitch=base.pitch + haut * k, spine=(8 + 4 * k, 0, 0), neck=(-9 - 7 * k, 0, 0), **j), 17 * w, 2 * w), (0, .012 * k, zs)); return tend(b, p, q)
    temps = {0, .2, .28, .35, .42, fin, fin + .07, fin + .14, fin + .21, fin + .28, fin + .45}
    for i in range(N): temps |= {t0 + i * H + d for d in (0, .13, .165, .20, .25, .30, .35, .40, .435, .47)}
    g = sorted({round(t, 3) for t in temps}); ks = [K(t, pose(t), 'lin') for t in g]
    return Clip(ks, view=48, elev=10, props=[Prop('tapis', at=(0, -.62 * b.u, 0))])

def tourne(p, th, torse):
    """Tourne le bassin de th degrés autour de l'axe du corps (+ = hanche droite vers le bas), les épaules restent face au sol."""
    B = Rx(p.pitch) @ Rz(th); st = Rx(p.spine[0] / 3); C = Rx(p.pitch) @ st @ st @ st @ Rz(torse); e = B.to_euler('YXZ')
    r = (B.transposed() @ C).to_quaternion(); ax, an = r.to_axis_angle(); s = Matrix.Rotation(an / 3, 3, ax).to_euler('YXZ'); g = math.degrees
    return p.but(pitch=g(e.x), roll=g(e.y), yaw=g(e.z), spine=(3 * g(s.x), 3 * g(s.y), 3 * g(s.z)))

def _doux(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
