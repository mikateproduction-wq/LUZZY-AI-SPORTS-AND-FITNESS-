from poses import *
# Planche haute, pieds écartés : le poids passe sur une main, l'autre va toucher l'épaule opposée puis revient se poser. Bassin immobile.

def pied_haut(b, heel=72):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

def pose_epaules(b, p, ep):
    """Glisse le bassin pour que le milieu des vraies épaules (omoplates comprises) soit en ep."""
    for _ in range(5):
        _, q = b.solve([(p, 1)]); s = (q['upperarm_l'] + q['upperarm_r']) / 2; p = p.but(hips=(p.hips[0] + ep[0] - s.x, p.hips[1] + ep[1] + s.y, p.hips[2] + ep[2] - s.z))
    return p, b.F['poitrine'][1]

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

def clip(b):
    m = b.shw; e = .23 * b.u; main = Palm(m, 0, elbow=(.75, -.75, -.15)); py, pz = pied_haut(b); L = b.shh + math.sqrt((b.leg * .998) ** 2 - (e - b.hipw) ** 2); zs = b.wristz + b.arm * .988; c = V((0, 0, zs))
    for _ in range(5):                                          # tête, bassin et talons sur une même droite
        a = math.asin((c.z - pz) / L); yo = -c.y - L * math.cos(a) - py; pied = Toes(e, yo, heel=72)
        centre, c = pose_epaules(b, Pose(hips=(0, -c.y - b.shh * math.cos(a), c.z - b.shh * math.sin(a)), pitch=86 - math.degrees(a), spine=(8, 0, 0), neck=(-9, 0, 0), l=pied, r=pied, al=main, ar=main), (0, 0, zs))
    s = .034 * b.u; g, _ = pose_epaules(b, centre.but(yaw=3.2), (s, 0, zs - .001)); g = tend(b, g, b.solve([(g, 1)])[1])       # poids sur la main gauche
    touche = g.but(ar=Hand((-(b.shw - .03), .045 * b.u, .065 * b.u), 'poitrine', dir=(-.85, -.35, .35), normal=(-.1, -.65, -.75), elbow=(.1, 1, -.5), curl=0))
    d, touche_d = g.mirror(), touche.mirror()
    return Clip([K(0, centre), K(.2, centre), K(.65, g), K(1.4, touche), K(1.65, touche), K(2.4, g), K(3.05, d), K(3.8, touche_d), K(4.05, touche_d), K(4.8, d), K(5.25, centre), K(5.4, centre)],
                view=18, elev=11, props=[Prop('tapis', at=(0, -.62 * b.u, 0))])
