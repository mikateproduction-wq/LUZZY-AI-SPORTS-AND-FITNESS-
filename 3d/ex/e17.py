from poses import *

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

def change(b, bas, t, T=2.2):
    """Change de côté en passant assis, face à la caméra : hanche au sol, buste redressé sur la main, pieds devant, puis l'autre côté."""
    u = b.u; genou = Hand((.062 * u, .062 * u, -.39 * u), 'cuisse', dir=(0, .25, -1), normal=(-.65, -.75, 0), elbow=(.9, -.6, -.2))
    tourne = Pose(hips=(0, -.05, .11), pitch=-14, roll=26, yaw=-26, spine=(8, -10, 20), neck=(4, -8, 6), rest=('fesses',), al=Palm(.45 * u, -.04, .014, dir=(.6, .8, 0), elbow=(.5, -.8, -.2)), ar=Arm(48, 34, 0, 48),
                  l=Ankle((-.40 * u, .54 * u, .115), pole=(.3, 1, .45), foot=8), r=Ankle((.74 * u, .20 * u, .115), pole=(.1, .2, 1), foot=8))
    milieu = Pose(hips=(0, -.08, .11), pitch=-17, spine=(14, 0, 0), neck=(2, 0, 0), rest=('fesses',), al=genou, ar=genou, l=Plant(.13, b.leg * .60, yaw=5, knee=(.08, .3, 1)), r=Plant(.13, b.leg * .60, yaw=5, knee=(.08, .3, 1)))
    return [K(t + .32 * T, tourne, 'in'), K(t + .5 * T, milieu, 'lin'), K(t + .68 * T, tourne.mirror(), 'lin'), K(t + T, bas.mirror(), 'out')]

def deux_cotes(b, bas, serie, T=2.2):
    """serie = images clés d'un côté, de bas à bas. Joue le côté gauche, change, joue le droit, revient."""
    t = serie[-1].t; un = serie + change(b, bas, t, T); return un + [K(k.t + t + T, k.pose.mirror(), k.ease) for k in un[1:]]

def clip(b):
    f = laterale(b, main=True); bas = f.bas; dx = -bas.hips[0]; p = lambda d: decale(f(d), dx); bas, mi, haut = decale(bas, dx), p(f.sol / 2), p(0); a = 90 - haut.roll
    jambe = haut.but(r=Leg(0, 42, 0, 2, 6)); etoile = jambe.but(ar=Arm(0, 90 + a, 0, 3, curl=.03), neck=(0, -4, -8))
    leve = jambe.but(ar=Arm(14, 58, 0, 78, curl=.1), neck=(0, -3, -4))     # le bras passe devant l'épaule avant de se tendre vers le haut
    serie = [K(0, bas), K(.05, bas), K(.52, mi, 'in'), K(1.0, haut, 'out'), K(1.1, haut), K(1.9, jambe), K(2.35, leve, 'in'), K(2.8, etoile, 'out'), K(4.3, etoile), K(4.75, leve, 'in'), K(5.2, haut, 'out'), K(5.65, mi, 'in'), K(6.1, bas, 'out')]
    return Clip(deux_cotes(b, bas, serie, 2.0), view=0, breathe=1, props=[Prop('tapis', at=(0, .12 * b.u, 0), yaw=90, size=(1.05, 2.15, .012))])
