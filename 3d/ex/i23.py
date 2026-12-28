from poses import *
# Garde de droitier (pied gauche devant). Direct avant puis direct arrière lentement, les mêmes enchaînés, crochet, uppercut, puis la série complète.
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
    u = b.u; J = b.leg / .94; CAN = ('hx', 'hy', 'g', 'yaw', 'pitch', 'roll', 'tors', 'pen', 'lyaw', 'ltal', 'ryaw', 'rtal')
    PIED = dict(l=(.11 * u, .23 * J), r=(.17 * u, -.21 * J)); K_ = []
    #            bassin x, y, flexion, lacet, buste, roulis, torsion du buste, inclinaison, pied avant (angle, talon), pied arrière (angle, talon)
    GARDE = dict(zip(CAN, (0, 0, 30, -34, 6, 0, 0, 0, -14, 0, 40, 14)))
    JAB = dict(GARDE, hy=.05 * J, g=31, yaw=-40, tors=-14, pitch=8, rtal=20)
    CROSS = dict(GARDE, hy=.07 * J, g=30, yaw=-2, tors=20, pitch=9, ryaw=12, rtal=40, lyaw=-8)
    ARME_C = dict(GARDE, hy=.02 * J, hx=.02 * u, g=35, yaw=-18, tors=16, pitch=9, roll=3, rtal=18)                  # crochet : on arme en chargeant la jambe avant
    CROCHET = dict(GARDE, hy=.03 * J, hx=-.02 * u, g=30, yaw=-46, tors=-12, pitch=6, lyaw=-40, ltal=22, rtal=6)
    ARME_U = dict(GARDE, hy=-.01, hx=-.03 * u, g=44, yaw=-42, tors=-12, pitch=12, roll=-6, pen=-6, rtal=10)          # uppercut : genoux fléchis, épaule arrière basse
    UPPER = dict(GARDE, hy=.05 * J, g=24, yaw=-6, tors=20, pitch=3, roll=2, ryaw=16, rtal=38)
    def cheville(H): return b.foot * (1 - math.cos(rad(H))) + (b.ankle - b.ballz) * math.sin(rad(H)), b.ballz + b.foot * math.sin(rad(H)) + (b.ankle - b.ballz) * math.cos(rad(H))
    def hauteur(c):
        """Hauteur du bassin pour que la jambe la plus étendue ait la flexion c['g'] - 8."""
        z = []
        for s, sg in (('l', 1), ('r', -1)):
            x, y = PIED[s]; H, Y = c[s + 'tal'], rad(c[s + 'yaw']); dy, az = cheville(H); d2 = b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(c['g'] - 8)); a = rad(c['yaw'])
            jx, jy = c['hx'] + sg * b.hipw * math.cos(a), c['hy'] + sg * b.hipw * math.sin(-a) * -1 * -1; ax, ay = sg * (x + dy * math.sin(Y)), y + dy * math.cos(Y); z.append(az + math.sqrt(max(.1, d2 - (jx - ax) ** 2 - (jy - ay) ** 2)))
        return min(z)
    def corps(c, hz, al=None, ar=None):
        reg = -(c['yaw'] + c['tors'])                                # le regard reste sur la cible
        return Pose(hips=(c['hx'], c['hy'], hz), yaw=c['yaw'], pitch=c['pitch'], roll=c['roll'], spine=(7, c['pen'], c['tors']), neck=(-c['pitch'] * .4 - 1, -c['roll'] * .6, reg * .92), al=al, ar=ar,
                    l=Plant(*PIED['l'], yaw=c['lyaw'], heel=c['ltal'], knee=(math.tan(rad(c['lyaw'] + 6)), 1, .1)), r=Plant(*PIED['r'], yaw=c['ryaw'], heel=c['rtal'], knee=(math.tan(rad(min(c['ryaw'], 40) - 4)), 1, .1)))
    # mains : poignet par rapport à la base du crâne (dehors, avant, haut), pôle du coude dans le repère de la poitrine, rotation de l'avant-bras
    MAIN = dict(l=dict(garde=((.095, .25, -.085), (.25, -.15, -1), 25), joue=((.135, .15, -.12), (.4, -.2, -1), 15), arme=((.20, .20, -.11), (.95, -.3, -.42), -35), crochet=((-.02, .53, -.075), (.56, -.83, .06), -70)),
                r=dict(garde=((.085, .14, -.085), (.40, -.25, -1), 15), joue=((.125, .17, -.11), (.6, -.05, -1), 15), bas=((.14, .17, -.31), (.35, -.6, -1), -40), upper=((.01, .40, -.055), (.25, -.35, -1), -75)))
    def cle(t, c, l='garde', r='garde'):
        hz = hauteur(c); R, p = b.solve([(corps(c, hz, Arm(90, 0), Arm(90, 0)), 1)]); T = p['head']; d = dict(c, hz=hz)
        for s, m, sg in (('l', l, 1), ('r', r, -1)):
            if m == 'direct':                                        # bras presque tendu, poing à hauteur du menton sur l'axe
                e = p[f'upperarm_{s}']; z = T.z - .085 * u; x = sg * .02; q = (x - e.x, -e.y + math.sqrt((.99 * b.arm) ** 2 - (x - e.x) ** 2 - (z - e.z) ** 2), z); w, po, pr = (.02, q[1], z), (.45, -.1, -1), 80
            else: (x, y, z), po, pr = MAIN[s][m]; w = (sg * T.x + x * u, -T.y + y * u, T.z + z * u)
            for n, v in zip('xyzabcp', (*w, *po, pr)): d[s + n] = v
        K_.append((t, d))
    cle(0, GARDE); cle(.35, GARDE)
    cle(.80, JAB, l='direct'); cle(.92, JAB, l='direct'); cle(1.35, GARDE); cle(1.55, GARDE)
    cle(2.08, CROSS, l='joue', r='direct'); cle(2.20, CROSS, l='joue', r='direct'); cle(2.70, GARDE); cle(2.95, GARDE)
    cle(3.20, JAB, l='direct'); cle(3.25, JAB, l='direct'); cle(3.62, CROSS, l='joue', r='direct'); cle(3.68, CROSS, l='joue', r='direct'); cle(4.08, GARDE); cle(4.30, GARDE)
    cle(4.62, ARME_C, l='arme'); cle(4.92, CROCHET, l='crochet', r='joue'); cle(4.98, CROCHET, l='crochet', r='joue'); cle(5.42, GARDE); cle(5.60, GARDE)
    cle(5.95, ARME_U, r='bas'); cle(6.25, UPPER, l='joue', r='upper'); cle(6.31, UPPER, l='joue', r='upper'); cle(6.75, GARDE); cle(7.00, GARDE)
    cle(7.25, JAB, l='direct'); cle(7.29, JAB, l='direct'); cle(7.62, CROSS, l='joue', r='direct'); cle(7.67, CROSS, l='joue', r='direct'); cle(7.90, ARME_C, l='arme'); cle(8.18, CROCHET, l='crochet', r='joue'); cle(8.23, CROCHET, l='crochet', r='joue')
    cle(8.52, ARME_U, r='bas'); cle(8.80, UPPER, l='joue', r='upper'); cle(8.86, UPPER, l='joue', r='upper'); cle(9.30, GARDE); T = 9.6
    f = courbes(K_, T)
    def pose(b, ph):
        t = (ph % 1) * T; v = f(t); reb = .5 - .5 * math.cos(2 * math.pi * 15 * t / T)                                 # petit rebond souple sur les appuis
        H = {s: Hand((v[s + 'x'], v[s + 'y'], v[s + 'z'] - .010 * u * reb), 'monde', elbow=(v[s + 'a'], v[s + 'b'], v[s + 'c']), curl=1, pron=v[s + 'p']) for s in 'lr'}
        return corps(v, v['hz'] - .012 * u * reb, H['l'], H['r'])
    return Clip(fn=pose, dur=T, view=50)
