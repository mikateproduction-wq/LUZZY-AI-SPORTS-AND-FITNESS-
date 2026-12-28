"""Corbeau (préparation) : accroupi, mains au sol à largeur d'épaules, genoux sur les triceps, le poids passe dans les mains,
un pied décolle puis l'autre, courte tenue le regard légèrement devant, puis les pieds redescendent l'un après l'autre."""
from poses import *

def masse(b, R, p):
    """Centre de masse (gauche, avant, haut) d'après les masses habituelles des segments."""
    m = lambda x, y, k: p[x].lerp(p[y], k); ep = (p['upperarm_l'] + p['upperarm_r']) / 2; ha = (p['thigh_l'] + p['thigh_r']) / 2
    L = [(.497, ha.lerp(ep, .52)), (.081, p['head'] + R['head'] @ V((0, 0, .09)))]
    for s in 'lr': L += [(.028, m(f'upperarm_{s}', f'lowerarm_{s}', .44)), (.022, m(f'lowerarm_{s}', f'hand_{s}', .60)), (.100, m(f'thigh_{s}', f'calf_{s}', .43)), (.061, m(f'calf_{s}', f'foot_{s}', .55))]
    c = sum((v * k for k, v in L), V((0, 0, 0))) / sum(k for k, _ in L); return c.x, -c.y, c.z

def ajuste(f, x, pas=.01, tours=40):
    """Moindres carrés amortis : réglages x qui respectent au mieux les contraintes f."""
    x = np.array(x, float); r = np.array(f(x)); lam = 1e-3
    for _ in range(tours):
        J = np.array([(np.array(f(x + pas * e)) - r) / pas for e in np.eye(len(x))]).T; dx = np.linalg.solve(J.T @ J + lam * np.eye(len(x)), -J.T @ r); q = np.array(f(x + dx))
        if q @ q < r @ r: fini = r @ r - q @ q < 1e-9; x, r, lam = x + dx, q, lam * .3
        else: fini = lam > 1e4; lam *= 8
        if fini: break
    return x

def clip(b):
    u, L1, L2 = b.u, b.L1, b.L2; T = lambda v: V((v[0], -v[1], v[2])); xm = b.shw * 1.02; yo, YAW = -.80 * L2, 32; RC = .052 * u + .045 * u            # yo = avant des pieds ; RC = rayon du bras + rayon du genou
    def mains(P, ext=.30):
        """Mains à plat, coudes vers l'arrière et un peu vers l'extérieur (repère monde)."""
        ch = b.solve([(P, 1)])[0]['spine_03'].transposed(); m = []
        for g in (1, -1): v = ch @ V((g * ext, 1, .05)); m.append(Palm(xm, 0, dir=(.06, 1, 0), elbow=(g * v.x, -v.y, v.z)))
        P.al, P.ar = m; return P
    def corps(x, dos, nuque=0): return mains(Pose(hips=(0, x[0], x[1]), pitch=x[2] * 100, spine=(dos, 0, 0), neck=(nuque, 0, 0)))
    pied = .195 * u
    def orteils(x, heel): X = Toes(x, yo, heel=heel, yaw=YAW, knee=(0, 1, 0)); return X, b._leg_goal(X, 'l', None, None, None, None)['a']
    def appui(cm, coude, dos, sol, x0, tete=74):
        """Genoux posés sur l'arrière des bras. cm = avancée du centre de masse par rapport aux poignets ; sol = nombre de pieds encore au sol (1 = le droit).
        Inconnues : bassin (avant, haut), inclinaison, genou gauche (dehors, avant, haut), talon."""
        def f(x, tout=False):
            P = corps(x, dos); K_ = T(x[3:6]); heel = x[6] * 100; R, p = b.solve([(P, 1)]); H, S, E, W = p['thigh_l'], p['upperarm_l'], p['lowerarm_l'], p['hand_l']
            X, A = orteils(pied, heel); po = lambda A: (lambda m: (m.x, -m.y, m.z))(K_ - (H + A) / 2); X.knee = po(A)
            d = (H - K_).normalized(); ar = V((-.36, .93, 0)); ar = (ar - d * ar.dot(d)).normalized(); C = K_ + (d * math.cos(rad(50)) + ar * math.sin(rad(50))) * L2      # cheville ramenée vers les fesses
            Y = Ankle((C.x, -C.y, C.z), pole=po(C), foot=38); P.l, P.r = X if sol == 2 else Y, X if sol else Y
            if tout: return P
            R, p = b.solve([(P, 1)]); e = S - E; q = K_ - E; k = q.dot(e) / e.dot(e); prox = q - e * k; fl = math.degrees(e.angle(E - W)); c = masse(b, R, p)
            return [30 * ((K_ - H).length - L1), 30 * (prox.length - RC), 1.5 * (k - .50), 5 * (prox.x - .060 * u), .06 * (fl - coude), 14 * (c[1] - cm), .010 * (P.pitch - 128), (30 * ((K_ - A).length - L2) if sol else 0), .02 * (heel - 84), 1.5 * max(0, -E.y - .0), 25 * max(0, .008 * u - E.y), b.err['bras_l'] * 50]
        x = ajuste(f, x0); P = f(x, True); P.neck = (max(-62, tete - P.pitch - dos), 0, 0); return x, P
    xh, haut = appui(.072 * u, 62, 30, 0, (-.20 * u, .72 * u, 1.25, .30 * u, .02 * u, .42 * u, .84))      # corbeau : centre de masse au-dessus du milieu des mains
    xp, deux = appui(-.02 * u, 42, 30, 2, xh)                            # orteils au sol, genoux sur les triceps
    xm_, un = appui(.030 * u, 52, 30, 1, xp)                             # poids dans les mains, pied gauche déjà levé
    xs, souffle = appui(.070 * u, 58, 34, 0, xh)                         # inspiration : le dos se gonfle, les bras repoussent un peu plus
    # accroupi : talons au sol, bras devant ; puis mains posées, talons qui se lèvent
    ge = (.66, 1, .15); ya = yo - b.foot * math.cos(rad(YAW)); hb = (0, ya + L2 * math.sin(rad(36)) - L1 * math.sin(rad(112)), b.ankle + L2 * math.cos(rad(36)) + L1 * math.cos(rad(112)))
    def pieds(P, heel): P.l = Toes(pied, yo, heel=heel, yaw=YAW, knee=ge); P.r = Toes(pied, yo, heel=heel, yaw=YAW, knee=ge); return P
    bas = pieds(Pose(hips=hb, pitch=38, spine=(8, 0, 0), neck=(-28, 0, 0), al=Arm(124, 2, 0, 18, pron=85), ar=Arm(124, 2, 0, 18, pron=85)), 0)
    h1 = (0, hb[1] + .10 * u, hb[2] + .09 * u); lo, hi = 30, 110
    def pose1(p): return pieds(mains(Pose(hips=h1, pitch=p, spine=(16, 0, 0), neck=(-40, 0, 0))), 26)
    for _ in range(14):
        m = (lo + hi) / 2; e = b.solve([(pose1(m), 1)])[1]['upperarm_l'] - V((xm, 0, b.wristz)); lo, hi = (m, hi) if e.length > .97 * b.arm else (lo, m)
    pose = pose1(hi)
    pres = copy.deepcopy(pose); pres.hips = tuple(lerp(x, y, .75) for x, y in zip(hb, h1)); pres.pitch = lerp(38, pose.pitch, .75); pres.al.z = pres.ar.z = .06 * u; pieds(pres, 19)      # mains à plat juste au-dessus du sol
    ks = [K(0, bas), K(.25, bas), K(.95, pres, 'in'), K(1.2, pose, 'out'), K(1.3, pose), K(2.5, deux), K(2.65, deux), K(3.45, un), K(4.3, haut), K(5.3, souffle), K(6.4, haut), K(7.2, un), K(7.95, deux), K(9.0, pose), K(9.25, pres, 'in'), K(10.0, bas, 'out'), K(10.4, bas)]
    c = Clip(ks, view=60, elev=9); c.masse = masse; return c
