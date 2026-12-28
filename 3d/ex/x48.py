from poses import *
# Planche avant-bras : le bassin tourne et descend à droite jusqu'à frôler le sol, revient au centre, puis à gauche. Lent, sans élan.

def pied_haut(b, heel=72):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

def _doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def corps(b, p, tangage, th, buste, sway=0, yaw=0):
    """Bassin tourné de th autour de l'axe du corps (+ = hanche droite vers le bas), poitrine face au sol ; la hauteur et l'assiette
    de la poitrine sont calculées pour que chaque épaule reste à une longueur de bras de son coude posé."""
    thc = 0; z = b.elbowz + b.A1 * .98; g = math.degrees; B = Rx(tangage) @ Rz(th); e = B.to_euler('YXZ'); hips = p.hips
    for _ in range(12):
        C = Rz(yaw) @ Rx(buste) @ Rz(thc); ax, an = (B.transposed() @ C).to_quaternion().to_axis_angle(); s = Matrix.Rotation(an / 3, 3, ax).to_euler('YXZ')
        p = p.but(hips=hips, pitch=g(e.x), roll=g(e.y), yaw=g(e.z), spine=(3 * g(s.x), 3 * g(s.y), 3 * g(s.z))); _, q = b.solve([(p, 1)]); l, r = q['upperarm_l'], q['upperarm_r']; m = (l + r) / 2
        el, er = V((p.al.x, 0, b.elbowz)), V((-p.ar.x, 0, b.elbowz)); dl, dr = b.A1 - (l - el).length, b.A1 - (r - er).length
        hips = (hips[0] + sway - m.x, hips[1] + m.y, hips[2] + (dl + dr) / 2); thc += g((dl - dr) / (2 * b.shw)) * .9
    for s in 'lr':                                              # orteils fixes : le pied pivote pour garder la jambe tendue
        X = getattr(p, s); lo, hi = 45, 110; h = q[f'thigh_{s}']; k = 1 if s == 'l' else -1
        for _ in range(16):
            a = (lo + hi) / 2; d = math.dist(h, _cheville(b, X, s, a)); lo, hi = (a, hi) if d > b.leg * .998 else (lo, a)
        p = p.but(**{s: Toes(X.x, X.y, yaw=X.yaw, heel=lo)})
    return p

def _cheville(b, X, s, heel):
    k = 1 if s == 'l' else -1; ft = Rz(k * X.yaw) @ Rx(heel) @ Rz(-k * b.yaw0[s]); return V((k * X.x, -X.y, b.ballz)) - ft @ (b.h[f'ball_{s}'] - b.h[f'foot_{s}'])

def clip(b):
    bras = Forearm(b.shw * .97, 0, dir=(-.10, 1)); py, pz = pied_haut(b); L = b.shh + b.leg * .998; a = rad(8); yo = -L; p = Pose(hips=(0, -.45, .3), neck=(-10, 0, 0), al=bras, ar=bras)
    for _ in range(6):                                          # au centre : tête, bassin et talons sur une même droite
        p = p.but(l=Toes(b.hipw, yo, heel=72), r=Toes(b.hipw, yo, heel=72)); p = corps(b, p, 86 - math.degrees(a), 0, 94 - math.degrees(a)); b.solve([(p, 1)]); c = b.F['poitrine'][1]
        a = math.asin((c.z - pz) / L); yo = -c.y - L * math.cos(a) - py
    T0 = 86 - math.degrees(a); os_ = np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'thigh_tw_l', 'thigh_tw_r', 'thigh_l', 'thigh_r')]); TH = 46
    def pose(q, plonge):                                        # q de -1 (gauche) à 1 (droite)
        k = abs(q); Y = 26 * q
        P = p.but(l=Toes(b.hipw, yo, yaw=Y, heel=72), r=Toes(b.hipw, yo, yaw=-Y, heel=72), neck=(-10, 0, 0)); return corps(b, P, T0 - plonge * k, TH * q, 94 - math.degrees(a) - .35 * plonge * k, sway=.012 * q)
    lo, hi = 0, 40
    for _ in range(9):                                          # descente qui amène la hanche à 2 cm du sol
        m = (lo + hi) / 2; z = b.skin(*b.solve([(pose(1, m), 1)]), os_)[:, 2].min(); lo, hi = (m, hi) if z > .02 else (lo, m)
    D = 5.8; f = lambda t: _doux((t - .2) / 1.15) - _doux((t - 1.6) / 1.1)
    return Clip(fn=lambda b, u: pose(f(u * D) - f(u * D - D / 2), lo), dur=D, view=122, elev=16, props=[Prop('tapis', at=(0, -.55 * b.u, 0))])
