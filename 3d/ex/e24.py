from poses import *
from anim import _slerp, _v

def racine(f, x, h=.2, tours=12):
    """Newton à deux inconnues : trouve x tel que f(x) = (0, 0)."""
    for _ in range(tours):
        a = f(x); c, d = f((x[0] + h, x[1])), f((x[0], x[1] + h)); m = [[(c[i] - a[i]) / h, (d[i] - a[i]) / h] for i in (0, 1)]; k = m[0][0] * m[1][1] - m[0][1] * m[1][0]
        x = (x[0] - (a[0] * m[1][1] - a[1] * m[0][1]) / k, x[1] - (a[1] * m[0][0] - a[0] * m[1][0]) / k)
        if max(map(abs, a)) < 2e-4: break
    return x

def laterale(b, main=False, biais=0):
    """Planche latérale gauche, avant du corps vers l'avant, appui du bras à l'origine. Renvoie pose(d) : d = descente des hanches en mètres. biais = avant-bras tourné vers la tête.
    L'épaule reste à l'aplomb du coude (ou du poignet), le pied du bas ne bouge pas, la jambe reste tendue ; le buste s'incline sans tourner."""
    W, L, e = b.hipw, b.leg * .996, .043; z0 = b.wristz if main else b.elbowz - .012; zs = z0 + (b.arm * .994 if main else b.A1)
    bas = Palm(0, 0, dir=(.35, 1, 0), elbow=(.1, -1, -.2)) if main else Forearm(0, 0, -.012, dir=(biais, 1), curl=0); pied = np.isin(b.domb, [b.gi[g] for g in ('foot_l', 'ball_l')])
    haut = Hand((W + .055 * b.u, .035, .115 * b.u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    def corps(j, r, s, al, dy=0):                                       # j = articulation de la hanche du bas (gauche, haut)
        c, n = math.cos(rad(r)), math.sin(rad(r)); h = (j[0] - W * c, j[1] + W * n); u = (h[0] - W * c, h[1] + W * n)
        z = al[1] + 2 * e * n; x = u[0] - math.sqrt(max(0, L * L - (u[1] - z) ** 2 - .0004))
        return Pose(hips=(h[0], dy, h[1]), roll=r, spine=(0, s, 0), neck=(0, -s * .55 - 2, 0), l=Ankle((al[0], .012, al[1]), pole=(0, 1, 0), foot=4), r=Ankle((-x, -.012, z), pole=(0, 1, 0), foot=4), al=bas, ar=haut)
    ep = lambda p: b.solve([(p, 1)])[1]['upperarm_l']
    za = .05
    for _ in range(3):                                                  # corps droit : chevilles, bassin et épaules sur une ligne d'angle a
        def droit(a, x=0, dy=0):
            r = 90 - a; c, n = math.cos(rad(r)), math.sin(rad(r)); m = (x, za + e * n); k = math.sqrt(L * L - (W - e) ** 2); h = (m[0] + k * n, m[1] + k * c)
            return corps((h[0] + W * c, h[1] - W * n), r, 0, (m[0] + e * c, za), dy)
        lo, hi = 2, 60
        for _ in range(16): a = (lo + hi) / 2; lo, hi = (a, hi) if ep(droit(a)).z < zs else (lo, a)
        q = ep(droit(a)); x0, dy = -q.x, q.y; p0 = droit(a, x0, dy); za -= b.skin(*b.solve([(p0, 1)]), pied)[:, 2].min() - .001
    al = (p0.l.pos[0], p0.l.pos[2]); j0 = p0.hips[2] - W * math.cos(rad(a)); t0 = math.asin((j0 - al[1]) / L); R0 = zs - z0
    def pose(d=0):
        if not d: return p0
        t = math.asin(math.sin(t0) - d / L); j = (al[0] + L * math.cos(t), al[1] + L * math.sin(t)); r = 90 - a - (40 * d + 20 * d * d if main else 15 * d)      # le bassin reste presque dans l'axe, la taille s'incline
        R = R0 * (1 - max(0, d - .1)) if main else R0                   # sur la main : passé 10 cm, le coude plie pour déposer la hanche
        ch = (al[0], al[1] - .09 * d)                                   # la chaussure roule sur son bord : elle reste au contact du sol
        def ecart(v): q = ep(corps(j, r, v[0], ch, dy)); return q.x + R * math.sin(rad(v[1])), q.z - z0 - R * math.cos(rad(v[1]))
        v = racine(ecart, (-100 * d, 3)); p = corps(j, r, v[0], ch, dy); p.incl = v[1]; return p
    pose.contact = lambda d: b.skin(*b.solve([(pose(d), 1)]), np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'thigh_l', 'thigh_tw_l')]))[:, 2].min()
    lo, hi = 0, .45
    for _ in range(12): m = (lo + hi) / 2; lo, hi = (m, hi) if pose.contact(m) > -.004 else (lo, m)
    fesse = np.isin(b.domb, [b.gi[g] for g in PARTS['fesses']]); p = pose(lo); pose.sol = lo          # pose.sol = descente qui pose la hanche au sol
    pose.bas = p.but(rest=('fesses',), lift=float(b.skin(*b.solve([(p, 1)]), fesse)[:, 2].min())); return pose

def decale(p, dx=0, dy=0):
    """Déplace une pose entière dans le repère monde (gauche, avant)."""
    p = copy.deepcopy(p); p.hips = (p.hips[0] + dx, p.hips[1] + dy, p.hips[2])
    for s, m in (('l', p.l), ('r', p.r), ('l', p.al), ('r', p.ar)):
        g = dx if s == 'l' else -dx
        if isinstance(m, (Plant, Toes, Kneel, Palm, Forearm)): m.x += g; m.y += dy
        elif isinstance(m, (Ankle, Hand)) and m.frame == 'monde': m.pos = (m.pos[0] + g, m.pos[1] + dy, m.pos[2])
    return p

def tourne_monde(p, ang, dx=0, dy=0):
    """Fait pivoter une pose entière autour de l'origine (ang degrés vers la gauche, vu de dessus), puis la déplace. Membres en repère monde seulement."""
    p = copy.deepcopy(p); c, n = math.cos(rad(ang)), math.sin(rad(ang)); rot = lambda g, a: (g * c + a * n, a * c - g * n); x, y = rot(*p.hips[:2]); p.hips = (x, y, p.hips[2]); p.yaw += ang
    for s, m in ((1, p.l), (-1, p.r), (1, p.al), (-1, p.ar)):
        def v(q): g, a = rot(s * q[0], q[1]); return (s * g, a, *q[2:])
        if isinstance(m, Ankle): m.pos, m.pole = v(m.pos), v(m.pole)
        elif isinstance(m, Forearm): (m.x, m.y), m.dir = v((m.x, m.y)), v(m.dir)
    return decale(p, dx, dy)

def clip(b):
    """Le corps reste dans l'axe du tapis : planche coudes, roulé sur l'avant-bras droit, puis gauche, puis dos pour la barque, repos, retour en planche."""
    xc = b.shw * .95; z0 = b.elbowz - .012; av = lambda: Forearm(xc, 0, -.012, dir=(-.40, 1), curl=0); ft = Rx(72) @ (b.h['ball_l'] - b.h['foot_l']); za = b.ballz - ft.z
    L = math.sqrt((b.leg * .998) ** 2 - (.10 - b.hipw) ** 2); yt, zs = -1.4 * b.u, z0 + b.A1               # planche : coudes sous les épaules, tête-bassin-talons sur une droite
    for _ in range(6):
        a = math.asin((zs - za) / (L + b.shh)); o = Toes(.10, yt, knee=(0, math.sin(a), -math.cos(a)), heel=72)
        plk = Pose(hips=(0, yt + ft.y + L * math.cos(a), za + L * math.sin(a)), pitch=90 - math.degrees(a), neck=(-6, 0, 0), l=o, r=o, al=av(), ar=av())
        q = b.solve([(plk, 1)])[1]['upperarm_l']; yt += q.y; zs += z0 + math.sqrt(b.A1 ** 2 - (q.x - xc) ** 2) - q.z
    f = laterale(b, biais=.40); g0, bas0 = f(0), f.bas; dl = math.degrees(math.asin(xc / abs(g0.l.pos[0]))) * .85
    gauche, mig, basg = (tourne_monde(p, dl - 90, xc) for p in (g0, f(f.sol / 2), bas0)); droite = gauche.mirror()
    xb = basg.hips[0] + .17 * b.u; yb = basg.hips[1]
    PEAU = {k: np.isin(b.domb, [b.gi[f'{g}_{k}'] for g in ('foot', 'ball')]) for k in 'lr'}
    def lire(p):
        """Pose résolue : bassin, chevilles, pointe des pieds, mains et coudes, pour pouvoir passer d'une pose à l'autre."""
        R, q = b.solve([(p, 1)]); o = dict(Q=R['pelvis'].copy(), h=q['pelvis'] - R['pelvis'] @ (b.h['pelvis'] - b.hip0))
        for n in 'lr':
            up = (q[f'calf_{n}'] - q[f'foot_{n}']).normalized(); o['p' + n] = q[f'foot_{n}'].copy(); o['f' + n] = math.degrees((R[f'foot_{n}'] @ b.foot0[n]).angle(up)) - 90
            w, fd, nm = q[f'hand_{n}'], (R[f'hand_{n}'] @ (b.h[f'middle_01_{n}'] - b.h[f'hand_{n}'])).normalized(), R[f'hand_{n}'] @ b.m0[n]; o['m' + n] = w + fd * b.palm + nm * .022; o['H' + n] = Matrix((fd, nm, fd.cross(nm))).transposed(); o['K' + n] = R[f'lowerarm_{n}'].transposed() @ o['H' + n]; o['e' + n], o['w' + n] = q[f'lowerarm_{n}'].copy(), w.copy(); o['c' + n] = (R['spine_03'].transposed() @ (q[f'lowerarm_{n}'] - (q[f'upperarm_{n}'] + w) / 2)).normalized()
        return o
    def roule(A, B, T, n=8, appui=None, bosse={}, leve=0, pas=0, debut=True, fin=True, **k):
        """Images clés d'un roulé de A (exclu) à B : le bassin suit l'arc, les chaussures restent au ras du sol, l'épaule d'appui reste au-dessus de son coude,
        les mains libres suivent une courbe (bosse = détour maximal, repère monde : gauche, avant, haut). debut / fin = départ / arrivée freinés."""
        a, c = lire(A), lire(B); m = lambda n_, u: tuple(lerp(x, y, u) for x, y in zip(getattr(A, n_), getattr(B, n_))); L = []
        pl = lambda x: x if A is plk or A is basg and B is not plk else 1 - x; X = [i / n for i in range(1, n)]; X = [1 / 8 if debut else 1 / 16] + X[1:] if appui and A is plk else X[:-1] + [7 / 8 if fin else 15 / 16] if appui else X      # pl = avancement depuis la planche
        for x in X:
            u = x * x * (3 - 2 * x) if debut and fin else (2 * x * x - x ** 3 if debut else x + x * x - x ** 3) if debut or fin else x
            Q = _slerp(a['Q'], c['Q'], u); e = Q.to_euler('YXZ'); h = a['h'].lerp(c['h'], u); P = {s: a['p' + s].lerp(c['p' + s], u) for s in 'lr'}; P['r'].z += pas * math.sin(math.pi * u) ** .6; av_ = Q @ V((0, -1, 0)); yaw = math.degrees(e.z); yaw -= 360 * round((yaw - (L[-1].yaw if L else A.yaw)) / 360)
            coude = {s: a['e' + s].lerp(c['e' + s], u) + V((0, 0, leve * math.sin(math.pi * u) ** .6)) for s in 'lr'}; pole = {s: a['c' + s].lerp(c['c' + s], u) for s in 'lr'}; W = {s: _slerp(a['H' + s], c['H' + s], u) for s in 'lr'}; H = dict(W); poids = min(1, pl(u) / .35)
            def bras(s, sg):
                if s == appui: d0, d1 = (math.atan2(z.dir[0], z.dir[1]) for z in (getattr(A, 'a' + s), getattr(B, 'a' + s))); w = lerp(d0, d1, u); return Forearm(xc, 0, -.012, dir=(math.sin(w), math.cos(w)), curl=0)
                f = lambda v: (sg * v.x, -v.y, v.z); g = a['w' + s].lerp(c['w' + s], u) + _v(bosse.get(s, (0, 0, 0))) * math.sin(math.pi * u) ** .6
                if appui: y0, y1 = ((a, c) if A is plk else (c, a))[0]['w' + s].y, ((a, c) if A is plk else (c, a))[1]['w' + s].y; g.y = lerp(y0, y1, pl(u) ** 1.8)
                g += H[s].col[0] * b.palm + H[s].col[1] * .022
                return Hand(f(g), 'monde', dir=f(H[s].col[0]), normal=f(H[s].col[1]), elbow=f(pole[s]), curl=0 if g.z < .30 else .06)
            for _ in range(6):
                j = {s: Ankle((sg * P[s].x, -P[s].y, P[s].z), pole=(sg * av_.x, -av_.y, av_.z), foot=lerp(a['f' + s], c['f' + s], u)) for s, sg in (('l', 1), ('r', -1))}
                if appui and pl(u) < .1: j = {s: getattr(plk, s) for s in 'lr'}                      # tout près de la planche : encore sur les orteils
                p = Pose(hips=(h.x, -h.y, h.z), pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=yaw, spine=m('spine', u), neck=m('neck', u), l=j['l'], r=j['r'], al=bras('l', 1), ar=bras('r', -1)).but(**k); R, q = b.solve([(p, 1)]); v = b.skin(R, q)
                for s in 'lr': P[s].z += max(0, (.008 if appui and pl(u) < .4 else .001) - v[PEAU[s]][:, 2].min())
                for s in 'lr': H[s] = _slerp(W[s], R[f'lowerarm_{s}'] @ _slerp(a['K' + s], c['K' + s], u), poids)            # loin du sol, la main suit l'avant-bras : poignet souple
                for s in ('l' if leve else ''): pole[s] = R['spine_03'].transposed() @ (coude[s] - (q[f'upperarm_{s}'] + q[f'hand_{s}']) / 2)
                if appui: g = q[f'upperarm_{appui}']; h += V(((xc if appui == 'l' else -xc) - g.x, -g.y, z0 + b.A1 - g.z)) * .9
            L.append(p)
        return [(T * (x1 - x0), p, 'lin') for x0, x1, p in zip([0] + X, X + [1], L + [B])]
    def sur_dos(a, c, nk, j, bras):                                                                  # comme le hollow hold : bas du dos collé, a + c = enroulement
        g = Leg(flex=j[0] - a, abd=j[3], rot=2, knee=j[1], foot=j[2])
        return Pose(hips=(xb, yb, .11), pitch=-90 - a, yaw=-180, spine=(a + c, 0, 0), neck=(nk, 0, 0), rest=('dos', 'fesses'), lift=-.008, l=g, r=g, al=bras, ar=bras)
    barque = sur_dos(17, 16, 4, (17, 2, 55, -2), Arm(176, 0, -28, 4, pron=-28, curl=.05)); pret = sur_dos(12, 6, 0, (14, 14, 35, 0), Arm(72, 16, 0, 22, curl=.1)).but(al=Arm(60, 24, 0, 45, pron=70, curl=.05))
    pied = lambda s: Plant(s * xb - .12, yb - b.leg * .56, yaw=180, knee=(0, -.3, 1)); repos = sur_dos(3, 0, -3, (48, 88, 8, 3), Arm(3, 26, 0, 16, curl=.15)).but(l=pied(1), r=pied(-1))
    dos = dict(rest=('dos', 'fesses'), lift=-.006); gd = {'l': (.24, 0, .02)}; dg = {'r': (-.24, 0, .02)}
    cles = [(0, plk, 'doux'), (1.7, plk, 'doux')] + roule(plk, droite, 1.0, appui='r', bosse=gd) + [(1.7, droite, 'doux')] + roule(droite, plk, .85, appui='r', bosse=gd, fin=False) + roule(plk, gauche, .85, appui='l', bosse=dg, debut=False) + [(1.7, gauche, 'doux'), (.35, mig, 'in'), (.35, basg, 'out')]
    cles += roule(basg, pret, .9, fin=False, bosse={'l': (-.10, -.05, .10), 'r': (-.10, .02, .10)}, leve=.13, pas=.05, **dos) + [(.7, barque, 'out'), (1.8, barque, 'doux'), (1.0, repos, 'doux'), (1.5, repos, 'doux')]
    cles += roule(repos, basg, 1.1, bosse={'l': (-.09, -.02, .11), 'r': (-.10, .02, .10)}, leve=.13, pas=.05, **dos) + roule(basg, plk, 1.0, appui='l', bosse={'r': (-.26, 0, .12)}, pas=.12) + [(.05, plk, 'doux')]
    t = 0; L = []
    for d, p, e in cles: t += d; L.append(K(round(t, 3), p, e))
    return Clip(L, view=70, elev=12, breathe=1, props=[Prop('tapis', at=(.12, -.56 * b.u, 0), size=(1.15, 2.15, .012))])
