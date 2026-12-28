"""Sit-through : de la position de l'ours, une main se lève, la jambe opposée passe sous le corps et s'étend de l'autre côté, talon au sol un instant ; retour par le même chemin, puis l'autre côté."""
from poses import *

def doux(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def suit(T, X, t):
    """Courbe lisse sans dépassement passant par les points (T, X), immobile aux deux bouts."""
    T, X = np.array(T, float), np.array(X, float); h = np.diff(T); d = np.diff(X) / h; m = np.zeros(len(T)); t = min(max(t, T[0]), T[-1]); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(T) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(h) - 1)); s = (t - T[i]) / h[i]
    return float((1 + 2 * s) * (1 - s) ** 2 * X[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * X[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])
def pied_haut(b, heel):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

TAL = 74
def ours(b, garde, ecart):
    """À quatre pattes sur mains et orteils : mains sous les épaules, genoux sous les hanches à garde mètres du sol, dos plat."""
    zs = b.wristz + b.arm * .985; m = Palm(b.shw, .02 * b.u, dir=(.04, 1, 0), elbow=(.5, -.5, -.7)); py, pz = pied_haut(b, TAL)
    zh, a, h = b.kneez + garde + b.L1, 2, (0, -b.shh, 0); jambes = np.isin(b.domb, [b.gi[g] for g in ('thigh_l', 'calf_l')])
    for _ in range(14):
        yo = h[1] - math.sqrt(b.L2 ** 2 - (pz - b.kneez - garde) ** 2) - py; o = Toes(ecart, yo, heel=TAL)
        p = Pose(hips=(0, h[1], zh), pitch=86 - a, spine=(8, 0, 0), neck=(-15, 0, 0), l=o, r=o, al=m, ar=m)
        R, q = b.solve([(p, 1)]); s = (q['upperarm_l'] + q['upperarm_r']) / 2; h = (0, h[1] + s.y, zh); a += math.degrees((zs - s.z) / b.shh); zh += garde - b.skin(R, q, jambes)[:, 2].min()
    return p, yo

def euler(M): e = M.to_euler('YXZ'); return dict(pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=math.degrees(e.z))

def traverse(b):
    """Jambe gauche qui passe sous le corps vers la droite, main droite levée. Renvoie pose(p) : p = 0 position de l'ours, 1 jambe étendue."""
    u = b.u; p0, yo = ours(b, .040, b.hipw * 1.12); R0, q0 = b.solve([(p0, 1)]); r0 = (q0['upperarm_l'] - q0['hand_l']).length; pel0 = R0['pelvis'].copy(); pel1 = Rz(-80) @ Rx(-14) @ Ry(30)
    sh = (q0['foot_l'] - q0['calf_l']).normalized(); fw = R0['foot_l'] @ b.foot0['l']
    c0 = math.degrees(fw.angle(-sh)) - 90; A = q0['foot_l']; a0 = (A.x, -A.y, A.z); HY = p0.hips[1]
    def pole(q, M): d = M.transposed() @ (q['calf_l'] - (q['thigh_l'] + q['foot_l']) / 2); return tuple(d.normalized())
    pl0 = pole(q0, pel0)
    h0, h1 = p0.hips, (.10 * u, p0.hips[1] - .15 * u, .215 * u)
    b.solve([(p0, 1)]); Qm, om = b.F['main_r']; md0 = Qm @ V((0, -1, 0)); mn0 = Qm @ V((0, 0, -1)); mc0 = om + mn0 * .022              # main droite posée : paume, doigts, normale
    semelle = np.isin(b.domb, [b.gi[g] for g in ('foot_l', 'ball_l')])
    tri = lambda v, s: (v.x * (1 if s == 'l' else -1), -v.y, v.z)
    def pose(p, fl=None):
        e = doux(p); M = pel0.to_quaternion().slerp(pel1.to_quaternion(), p).to_matrix()
        if fl is not None: L = Leg(fl, 0, 4, 5, -6)
        else:                                                                    # trajet de la cheville : genou ramené, pied qui file entre la main d'appui et l'autre jambe, puis extension
            a1 = pose.fin; X = (0, .09, .28, .42, .56, .78, 1)
            c = [suit(X, v, p) for v in ((a0[0], a0[0], .07 * u, -.09 * u, -.28 * u, -.55 * u, a1[0]), (a0[1], a0[1] + .06 * u, HY - .24 * u, HY - .16 * u, HY - .06 * u, HY + .05 * u, a1[1]), (a0[2], a0[2] + .085 * u, .200 * u, .140 * u, .130 * u, .120 * u, a1[2]))]
            w = M @ V([suit((0, .5, 1), v, p) for v in zip(pl0, (0, -.95, .35), pose.pl)]); L = Ankle(tuple(c), pole=(w.x, -w.y, w.z), foot=suit((0, .4, 1), (c0, 6, -6), p))
            if p <= .095: py, pz = pied_haut(b, TAL); L = Toes(c[0], c[1] - py, max(0, c[2] - pz), heel=TAL + 90 * p)         # les orteils quittent le sol encore fléchis
        kn = V((0, .67, -.74)).lerp(V((.80, .52, -.10)), min(1, p / .45)) if p < .45 else V((.80, .52, -.10)).lerp(V((.62, .10, .85)), (p - .45) / .55)
        r = Toes(p0.r.x, yo, yaw=suit((0, .15, .75, 1), (0, 4, 58, 64), p), heel=suit((0, .2, .8, 1), (TAL, 70, 20, 14), p), knee=tuple(kn))
        P = Pose(hips=tuple(lerp(x, y, p) for x, y in zip(h0, h1)), **euler(M), spine=(lerp(8, 12, p), 7 * p, -6 * math.sin(math.pi * p)), neck=(lerp(-15, 6, p), -10 * p, 0), l=L, r=r, al=p0.al, ar=p0.ar)
        w = V((b.shw, -.02 * u, b.wristz))
        for _ in range(5):                                                       # le bras gauche porte : l'épaule reste à une longueur de bras du poignet
            q = b.solve([(P, 1)])[1]; d = q['upperarm_l'] - w; c = d.normalized() * (r0 - d.length); P = P.but(hips=(P.hips[0] + c.x, P.hips[1] - c.y, P.hips[2] + c.z))
        if p > 0:                                                                # main droite : quitte le sol puis se place en garde devant la poitrine
            b.solve([(P, 1)]); Q, o = b.F['poitrine']; g = suit((0, .06, .58, 1), (0, .15, 1, 1), p); c1 = o + Q @ V((-.085 * u, -.235 * u, .02 * u)); d1 = Q @ V((.45, -.25, .86)).normalized(); n1 = Q @ V((.62, .75, -.10)).normalized()
            c = mc0.lerp(c1, g); A, B = anim_frame(md0, mn0), anim_frame(d1, n1); F = A.to_quaternion().slerp(B.to_quaternion(), g).to_matrix()
            P.ar = Hand(tri(c, 'r'), 'monde', dir=tri(F @ V((1, 0, 0)), 'r'), normal=tri(F @ V((0, 1, 0)), 'r'), elbow=(.5, lerp(-.5, -.35, g), -.7), curl=0)
        return P
    lo, hi = 40, 130                                                             # flexion de hanche finale : le talon effleure le sol
    for _ in range(14): m = (lo + hi) / 2; z = b.skin(*b.solve([(pose(1, m), 1)]), semelle)[:, 2].min(); lo, hi = (m, hi) if z < 0 else (lo, m)
    q = b.solve([(pose(1, hi), 1)])[1]; A = q['foot_l']; pose.fin = (A.x, -A.y, A.z); pose.pl = pole(q, pel1); return pose, p0
def anim_frame(d, n): d = d.normalized(); n = (n - d * n.dot(d)).normalized(); return Matrix((d, n, d.cross(n))).transposed()

def clip(b):
    pose, p0 = traverse(b); I = 1 / 30; T0, ALLER, TENUE, RETOUR, FIN = 9, 44, 10, 42, 5                  # en images à 30 par seconde
    def cote(i0, f):
        ks = []; saut = lambda p: .085 < p < .24                                # entre ces deux instants le moteur fond l'appui sur les orteils et la jambe libre
        for i in range(ALLER + 1):
            p = doux(i / ALLER)
            if not saut(p): ks.append(K((i0 + T0 + i) * I, f(pose(p) if i else p0), 'lin'))
        a = i0 + T0 + ALLER + TENUE
        for i in range(RETOUR + 1):
            p = doux(1 - i / RETOUR)
            if not saut(p): ks.append(K((a + i) * I, f(pose(p) if i < RETOUR else p0), 'lin'))
        return ks, a + RETOUR + FIN
    g, i1 = cote(0, lambda p: p); d, i2 = cote(i1, lambda p: p.mirror())
    ks = [K(0, p0)] + g + d + [K(i2 * I, p0)]
    y, r = None, None
    for k in ks:                                                                 # angles continus d'une image à l'autre
        q = k.pose
        if y is not None: k.pose = q.but(yaw=q.yaw + 360 * round((y - q.yaw) / 360), roll=q.roll + 360 * round((r - q.roll) / 360))
        y, r = k.pose.yaw, k.pose.roll
    return Clip(ks, view=-14, elev=18, props=[Prop('tapis', at=(0, -.52 * b.u, 0), size=(2.1 * b.u, 1.55 * b.u, .012))])
